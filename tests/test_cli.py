import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from anonymizer.cli import main
from anonymizer.redactor import Redactor
from tests.fakes import offline_redactor


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "input"
        self.source.mkdir()
        self.output = self.root / "output"

    def invoke(self, factory=offline_redactor):
        argv = [str(self.source), str(self.output)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(argv, factory)

    def test_recursive_processing_preserves_originals_and_sanitizes_filenames(self):
        nested = self.source / "nested"
        nested.mkdir()
        one = self.source / "SECRET_NAME.txt"
        two = nested / "another.md"
        one.write_text("Анна Петрова", encoding="utf-8")
        two.write_text("Как подать заявление?", encoding="utf-8")
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(one.read_text(encoding="utf-8"), "Анна Петрова")
        self.assertEqual(two.read_text(encoding="utf-8"), "Как подать заявление?")
        paths = sorted(self.output.iterdir())
        self.assertEqual([p.name for p in paths], ["document_00001.txt", "document_00002.txt"])
        self.assertNotIn("Анна Петрова", "".join(p.read_text(encoding="utf-8") for p in paths))

    def test_unsupported_files_not_copied(self):
        (self.source / "good.txt").write_text("Допустимый текст", encoding="utf-8")
        (self.source / "private.pdf").write_bytes(b"SECRET_FILE")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(list(self.output.iterdir())), 1)

    def test_malformed_json_not_copied(self):
        (self.source / "broken.json").write_text('{"secret": "SECRET"', encoding="utf-8")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_existing_output_rejected(self):
        self.output.mkdir()
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_output_inside_source_rejected(self):
        self.output = self.source / "output"
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_missing_source_rejected(self):
        self.source = self.root / "absent"
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_no_supported_files_rejected(self):
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_rubert_flag_builds_redactor_with_rubert(self):
        (self.source / "good.txt").write_text("Звоните Ивану", encoding="utf-8")
        argv = ["--rubert", str(self.source), str(self.output)]
        with (
            mock.patch("anonymizer.cli.build_redactor", return_value=offline_redactor()) as build,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(argv), 0)
        build.assert_called_once_with(optional=("rubert",))

    def test_injected_factory_wins_over_rubert_flag(self):
        (self.source / "good.txt").write_text("Звоните Ивану", encoding="utf-8")
        argv = ["--rubert", str(self.source), str(self.output)]
        with (
            mock.patch("anonymizer.cli.build_redactor") as build,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(argv, offline_redactor), 0)
        build.assert_not_called()

    def test_blind_detector_creates_nothing(self):
        (self.source / "good.txt").write_text("Допустимый текст", encoding="utf-8")
        self.assertEqual(self.invoke(lambda: Redactor([])), 1)
        self.assertFalse(self.output.exists())


class AtomicWriteTests(unittest.TestCase):
    def test_failed_replace_leaves_no_partial_file(self):
        from anonymizer.pipeline import _write_atomic  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "document_00001.txt"
            with (
                mock.patch.object(Path, "replace", side_effect=OSError("boom")),
                self.assertRaises(OSError),
            ):
                _write_atomic(target, "text")
            self.assertEqual(list(Path(temp).iterdir()), [])
