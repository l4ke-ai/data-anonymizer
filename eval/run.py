"""Прогон кандидатов по наборам данных: CSV и markdown-отчёт в каталог --out."""

import argparse
import importlib.metadata
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

from anonymizer.detectors import RubertDetector
from eval.candidates import (
    EXTERNAL_ALLOWED,
    cached_llm_candidate,
    check_allowed,
    pipeline_candidates,
    rubert_candidate,
)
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
    "runne",
    "collection3",
    "factrueval",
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
    parser.add_argument("--synthetic-count", type=int, default=800)
    parser.add_argument("--seed", type=int, default=2026)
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
    return {name: load for name, load in sources.items() if name in args.datasets}


def _counted(name: str, docs: list[Document], skipped: int) -> list[Document]:
    if skipped:
        _note(f"{name}: пропущено {skipped} сущностей без смещений или с неподходящей меткой")
    return docs


def _pii_benchmark(path: Path) -> list[Document]:
    docs, skipped = load_pii_benchmark(path)
    if skipped:
        _note(f"pii_benchmark: пропущено {skipped} строк с несовпавшей разметкой")
    return docs


def _candidates(names: Sequence[str]) -> list[Candidate]:
    chosen = []
    rubert = RubertDetector() if {"rubert-pii", "pipeline+rubert"} & set(names) else None
    if {"pipeline", "natasha", "regex", "pipeline+rubert"} & set(names):
        chosen = [c for c in pipeline_candidates(rubert) if c.name in names]
    if rubert and "rubert-pii" in names:
        chosen.append(rubert_candidate(rubert))
    if OPUS in names:
        chosen.append(cached_llm_candidate(OPUS, OPUS_CACHE))
    return chosen


def _docx_rows() -> list[Row]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "hard.docx"
        build_docx(path)
        lost = docx_lost_values(path)
    return [{"part": part, "lost_values": len(values)} for part, values in lost.items()]


def _provenance(args: argparse.Namespace) -> str:
    try:
        faker_version = importlib.metadata.version("faker")
    except importlib.metadata.PackageNotFoundError:
        faker_version = "не установлен"
    return (
        f"Синтетика: seed {args.seed}, документов {args.synthetic_count}, "
        f"опорная дата {REFERENCE_DATE}, Faker {faker_version}.\n"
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


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    candidates = _candidates(args.candidates)
    summary: list[Row] = []
    by_gold: list[Row] = []
    by_pred: list[Row] = []
    leaks: list[Row] = []
    gaps: list[str] = []
    for dataset, load in _datasets(args).items():
        docs = load()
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
            leaks += leak_rows(candidate.name, dataset, tally)[:CSV_LEAKS]
    docx = _docx_rows()
    write_csv(args.out / "summary.csv", summary)
    write_csv(args.out / "by_gold.csv", by_gold)
    write_csv(args.out / "by_pred.csv", by_pred)
    write_csv(args.out / "leaks.csv", leaks)
    write_csv(args.out / "docx.csv", docx)
    (args.out / "report.md").write_text(
        _report(summary, by_gold, leaks, docx, _provenance(args) + _coverage_note(gaps)),
        encoding="utf-8",
    )
    if args.write_baseline:
        write_baseline(args.write_baseline, summary, by_gold)
    if args.check:
        problems = check_baseline(args.check, summary, by_gold)
        for problem in problems:
            _note(f"РЕГРЕССИЯ {problem}")
        return 1 if problems else 0
    return 0
