"""Прогон кандидатов по наборам данных: CSV и markdown-отчёт в каталог --out."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from anonymizer.detectors import RubertDetector
from eval.candidates import (
    EXTERNAL_ALLOWED,
    cached_builder,
    cached_llm_candidate,
    check_allowed,
    pipeline_candidates,
    rubert_candidate,
)
from eval.clean_context import clean_context
from eval.courts import load_courts
from eval.gate import check_baseline, write_baseline
from eval.hard_cases import build_docx, docx_lost_values, hard_cases
from eval.loaders import (
    load_collection3,
    load_factrueval,
    load_nerel,
    load_pii_benchmark,
    load_pii_synthetic_ru,
    load_ru_pii_synthetic,
    load_runne,
)
from eval.metrics import Candidate, Document, Tally, evaluate
from eval.military import file_sha256, load_military
from eval.report import (
    Row,
    gold_rows,
    leak_rows,
    markdown_table,
    predicted_rows,
    summary_row,
    write_csv,
)
from eval.synthetic import REFERENCE_DATE, generate

OPUS = "claude-opus-5-5"
OPUS_CACHE = Path(__file__).parent / "cache" / f"{OPUS}.jsonl"
CANDIDATES = ("pipeline", "natasha", "regex", "rubert-pii", "pipeline+rubert", OPUS)
DATASETS = (
    "synthetic",
    "hard",
    "pii_benchmark",
    "nerel",
    "ru_pii_synthetic",
    "pii_synthetic_ru",
    "military",
    "courts",
    "runne",
    "collection3",
    "factrueval",
    "clean_context",
)
# Примеры утечек в отчёте: внешние наборы не перепубликуем целиком.
CSV_LEAKS, MD_LEAKS = 20, 5


def _note(message: str) -> None:
    sys.stderr.write(message + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m eval", description=__doc__)
    parser.add_argument(
        "--pii-benchmark", type=Path, help="test.csv из redmadrobot-rnd/pii_benchmark"
    )
    parser.add_argument("--nerel", type=Path, help="каталог NEREL-v1.1/test (brat .txt + .ann)")
    parser.add_argument(
        "--runne",
        type=Path,
        help="каталог RuNNE/public_data (test.jsonl + test_with_answers.jsonl)",
    )
    parser.add_argument("--collection3", type=Path, help="каталог Collection3 (brat .txt + .ann)")
    parser.add_argument(
        "--factrueval",
        type=Path,
        help="каталог testset FactRuEval-2016 (book_N.txt, .spans, .objects)",
    )
    parser.add_argument(
        "--ru-pii-synthetic", type=Path, help="каталог с файлами Sanorian/ru-pii-synthetic"
    )
    parser.add_argument(
        "--pii-synthetic-ru", type=Path, help="synthetic_pii.jsonl из alrosait/pii-synthetic-ru"
    )
    parser.add_argument(
        "--military", type=Path, help="9111_questions_qa.parquet из ai-forever/solyanka"
    )
    parser.add_argument(
        "--courts", type=Path, help="data/train.parquet из kamjke/federal-general-courts-ru"
    )
    parser.add_argument("--synthetic-count", type=int, default=800)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--source-ref", help="SHA исходного кода, если запуск вне git checkout")
    parser.add_argument(
        "--reuse-detectors",
        action="store_true",
        help="переиспользовать находки детекторов между кандидатами",
    )
    parser.add_argument("--candidates", nargs="+", choices=CANDIDATES, default=list(CANDIDATES))
    parser.add_argument("--datasets", nargs="+", choices=DATASETS, default=list(DATASETS))
    parser.add_argument("--out", type=Path, default=Path("reports"))
    parser.add_argument("--check", type=Path, help="baseline.json: код 1 при регрессии метрик")
    parser.add_argument("--write-baseline", type=Path, help="записать текущие метрики как baseline")
    return parser


def _datasets(args: argparse.Namespace) -> dict[str, Callable[[], list[Document]]]:
    sources: dict[str, Callable[[], list[Document]]] = {
        "synthetic": lambda: generate(args.synthetic_count, args.seed),
        "hard": hard_cases,
        "clean_context": clean_context,
    }
    if args.pii_benchmark:
        sources["pii_benchmark"] = lambda: _pii_benchmark(args.pii_benchmark)
    if args.nerel:
        sources["nerel"] = lambda: load_nerel(args.nerel)
    if args.runne:
        sources["runne"] = lambda: load_runne(args.runne)
    if args.collection3:
        sources["collection3"] = lambda: load_collection3(args.collection3)
    if args.factrueval:
        sources["factrueval"] = lambda: load_factrueval(args.factrueval)
    if args.ru_pii_synthetic:
        sources["ru_pii_synthetic"] = lambda: _counted(
            "ru_pii_synthetic", *load_ru_pii_synthetic(args.ru_pii_synthetic)
        )
    if args.pii_synthetic_ru:
        sources["pii_synthetic_ru"] = lambda: _counted(
            "pii_synthetic_ru", *load_pii_synthetic_ru(args.pii_synthetic_ru)
        )
    if args.military:
        sources["military"] = lambda: _military(args.military, args.seed)
    if args.courts:
        sources["courts"] = lambda: _courts(args.courts, args.seed)
    return {name: load for name, load in sources.items() if name in args.datasets}


def _counted(name: str, docs: list[Document], skipped: int) -> list[Document]:
    if skipped:
        _note(f"{name}: пропущено {skipped} сущностей без смещений или с неподходящей меткой")
    return docs


SELECTIONS: dict[str, dict[str, object]] = {}


def _military(path: Path, seed: int) -> list[Document]:
    docs, picked = load_military(path, seed)
    SELECTIONS["military"] = {**asdict(picked), "file_sha256": file_sha256(path), "seed": seed}
    _note(
        f"military: пар {picked.total}, тематических {picked.matched}, "
        f"повторов {picked.duplicates}, неподходящей длины {picked.out_of_length}, "
        f"взято {picked.taken}"
    )
    return docs


def _courts(path: Path, seed: int) -> list[Document]:
    docs, picked = load_courts(path, seed)
    SELECTIONS["courts"] = {**asdict(picked), "file_sha256": file_sha256(path), "seed": seed}
    _note(
        f"courts: решений {picked.total}, тематических {picked.matched}, "
        f"повторов {picked.duplicates}, короче порога {picked.out_of_length}, "
        f"взято {picked.taken}"
    )
    return docs


def _pii_benchmark(path: Path) -> list[Document]:
    docs, skipped = load_pii_benchmark(path)
    if skipped:
        _note(f"pii_benchmark: пропущено {skipped} строк с несовпавшей разметкой")
    return docs


def _candidates(
    names: Sequence[str], reuse: bool = False
) -> tuple[list[Candidate], dict[str, str]]:
    chosen = []
    builder = cached_builder() if reuse else None
    rubert = RubertDetector() if {"rubert-pii", "pipeline+rubert"} & set(names) else None
    if {"pipeline", "natasha", "regex", "pipeline+rubert"} & set(names):
        pipeline = pipeline_candidates(rubert, builder) if builder else pipeline_candidates(rubert)
        chosen = [c for c in pipeline if c.name in names]
    if rubert and "rubert-pii" in names:
        chosen.append(rubert_candidate(rubert, builder) if builder else rubert_candidate(rubert))
    if OPUS in names:
        chosen.append(cached_llm_candidate(OPUS, OPUS_CACHE))
    model_info = (
        {"name": rubert.model_name, "revision": rubert.revision, "device": rubert.device}
        if rubert
        else {}
    )
    return chosen, model_info


def _docx_rows() -> list[Row]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "hard.docx"
        build_docx(path)
        lost = docx_lost_values(path)
    return [{"part": part, "lost_values": len(values)} for part, values in lost.items()]


def _source_ref(override: str | None) -> str:
    if override:
        return override
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _fingerprint(docs: list[Document]) -> str:
    digest = hashlib.sha256()
    for doc in docs:
        digest.update(
            json.dumps(
                [doc.doc_id, doc.text, [(s.start, s.end, s.label) for s in doc.gold]],
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode()
        )
        digest.update(b"\n")
    return digest.hexdigest()


def _provenance(args: argparse.Namespace, model_info: dict[str, str]) -> dict[str, object]:
    versions = {}
    for name in ("faker", "natasha", "torch", "transformers"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return {
        "source_ref": _source_ref(args.source_ref),
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed,
        "synthetic_count": args.synthetic_count,
        "reference_date": str(REFERENCE_DATE),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "processor": platform.processor(),
        "omp_num_threads": os.environ.get("OMP_NUM_THREADS"),
        "mkl_num_threads": os.environ.get("MKL_NUM_THREADS"),
        "versions": versions,
        "rubert": model_info,
        "reuse_detectors": args.reuse_detectors,
        "requested_datasets": args.datasets,
        "requested_candidates": args.candidates,
    }


def _manifest_note(manifest: dict[str, object], gaps: list[str]) -> str:
    return (
        f"SHA проверяемого кода: `{manifest['source_ref']}`. "
        f"Начало (UTC): {manifest['started_utc']}.\n"
        f"Синтетика: seed {manifest['seed']}, документов {manifest['synthetic_count']}, "
        f"опорная дата {manifest['reference_date']}.\n"
        "Полные параметры, версии и отпечатки загруженных наборов: `manifest.json`.\n"
        f"Пропущенные наборы: {manifest['missing_datasets']}.\n"
        f"Незавершённые наборы: {manifest['pending_datasets']}.\n"
        + (
            "Скорость — сумма измеренного времени детекторов и маскирования, "
            "без выигрыша от повторного использования находок.\n"
            if manifest["reuse_detectors"]
            else ""
        )
        + _coverage_note(gaps)
    )


def _coverage_note(gaps: list[str]) -> str:
    """Пропущенные документы (кэш LLM) видны в отчёте, а не только в stderr."""
    if not gaps:
        return ""
    return "\nПокрытие кэша неполное (документов оценено): " + "; ".join(gaps) + ".\n"


def _report(
    summary: list[Row], by_gold: list[Row], leaks: list[Row], docx: list[Row], note: str
) -> str:
    parts = [
        "# Оценка обезличивания\n",
        "Сгенерировано `python -m eval`. Выводы: `reports/conclusions.md`.\n",
        note,
    ]
    parts += ["## Сводка\n", markdown_table(summary)]
    parts += ["## Доля утечек по типу эталона\n", markdown_table(_leak_pivot(by_gold))]
    parts += ["## DOCX: значения ПДн, которых нет в тексте после чтения\n", markdown_table(docx)]
    parts.append("## Примеры утечек\n")
    for row in summary:
        key = (row["candidate"], row["dataset"])
        pair = [r for r in leaks if (r["candidate"], r["dataset"]) == key]
        if pair:
            parts.append(f"### {row['candidate']} / {row['dataset']}\n")
            parts.append(markdown_table(pair[:MD_LEAKS]))
    return "\n".join(parts)


def _leak_pivot(by_gold: list[Row]) -> list[Row]:
    columns = sorted({str(r["candidate"]) for r in by_gold}, key=CANDIDATES.index)
    keys = sorted({(str(r["dataset"]), str(r["gold_label"])) for r in by_gold})
    pivot: list[Row] = []
    for dataset, label in keys:
        row: Row = {"dataset": dataset, "gold_label": label}
        for name in columns:
            hit = [
                r["leak_rate"]
                for r in by_gold
                if r["candidate"] == name and (r["dataset"], r["gold_label"]) == (dataset, label)
            ]
            row[name] = hit[0] if hit else "—"
        pivot.append(row)
    return pivot


def main(argv: Sequence[str] | None = None) -> int:  # noqa: C901, PLR0912, PLR0915
    args = build_parser().parse_args(argv)
    candidates, model_info = _candidates(args.candidates, args.reuse_detectors)
    manifest = _provenance(args, model_info)
    loaded: dict[str, object] = {}
    missing = []
    summary: list[Row] = []
    by_gold: list[Row] = []
    by_pred: list[Row] = []
    leaks: list[Row] = []
    gaps: list[str] = []
    sources = _datasets(args)
    for dataset in args.datasets:
        if dataset not in sources:
            missing.append(dataset)
            continue
        try:
            docs = sources[dataset]()
        except FileNotFoundError:
            missing.append(dataset)
            _note(f"{dataset}: файлы не найдены")
            continue
        if not docs:
            missing.append(dataset)
            _note(f"{dataset}: нет документов")
            continue
        loaded[dataset] = {
            "docs": len(docs),
            "gold": sum(len(d.gold) for d in docs),
            "sha256": _fingerprint(docs),
        }
        _note(f"{dataset}: {len(docs)} документов")
        for candidate in candidates:
            if candidate.external and dataset not in EXTERNAL_ALLOWED:
                continue
            check_allowed(candidate, dataset)
            tally: Tally = evaluate(candidate, docs)
            if tally.docs < len(docs):
                gaps.append(f"{candidate.name}/{dataset}: {tally.docs} из {len(docs)}")
                _note(f"{candidate.name}/{dataset}: покрытие кэша {tally.docs}/{len(docs)}")
            if not tally.docs:
                continue
            row = summary_row(candidate.name, dataset, tally)
            row["coverage"] = round(tally.docs / len(docs), 4)
            if candidate.external:
                row["docs_per_sec"] = "n/a"  # ответы из кэша, время не измеряется
            _note(f"{candidate.name}/{dataset}: leak_rate {row['leak_rate']}")
            summary.append(row)
            by_gold += gold_rows(candidate.name, dataset, tally)
            by_pred += predicted_rows(candidate.name, dataset, tally)
            # Внешние наборы: только агрегаты; исходные фрагменты не публикуем.
            if dataset in EXTERNAL_ALLOWED:
                leaks += leak_rows(candidate.name, dataset, tally)[:CSV_LEAKS]
        manifest["loaded_datasets"] = loaded
        manifest["selections"] = SELECTIONS
        manifest["missing_datasets"] = missing
        manifest["cache_gaps"] = gaps
        manifest["pending_datasets"] = [
            d for d in args.datasets if d not in loaded and d not in missing
        ]
        _write_reports(args.out, summary, by_gold, by_pred, leaks, manifest, gaps)
    manifest["loaded_datasets"] = loaded
    manifest["missing_datasets"] = missing
    manifest["cache_gaps"] = gaps
    manifest["pending_datasets"] = []
    _write_reports(args.out, summary, by_gold, by_pred, leaks, manifest, gaps)
    if args.write_baseline:
        write_baseline(args.write_baseline, summary, by_gold)
    if args.check:
        problems = check_baseline(args.check, summary, by_gold)
        for problem in problems:
            _note(f"РЕГРЕССИЯ {problem}")
        return 1 if problems else 0
    return 0


def _write_reports(  # noqa: PLR0913, PLR0917
    out: Path,
    summary: list[Row],
    by_gold: list[Row],
    by_pred: list[Row],
    leaks: list[Row],
    manifest: dict[str, object],
    gaps: list[str],
) -> None:
    docx = _docx_rows()
    write_csv(out / "summary.csv", summary)
    write_csv(out / "by_gold.csv", by_gold)
    write_csv(out / "by_pred.csv", by_pred)
    write_csv(out / "leaks.csv", leaks)
    write_csv(out / "docx.csv", docx)
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out / "report.md").write_text(
        _report(summary, by_gold, leaks, docx, _manifest_note(manifest, gaps)),
        encoding="utf-8",
    )
