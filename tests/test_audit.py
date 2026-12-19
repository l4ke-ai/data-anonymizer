import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from anonymizer.audit import audit_text
from anonymizer.cli import main
from anonymizer.pipeline import Processing, process_files
from anonymizer.readers import default_registry
from anonymizer.redactor import Redactor
from anonymizer.selfcheck import verify_audit
from tests.fakes import FakeNerDetector, offline_redactor


class AuditTextTests(unittest.TestCase):
    def test_clean_text_with_labels_is_not_suspicious(self):
        self.assertEqual(audit_text("Звоните [PHONE], пишите [EMAIL], я [PER] из [LOC]."), [])

    def test_leftovers_are_named_by_kind_only(self):
        cases = {
            "email": "почта ivan@mail.ru осталась",
            "url": "см. сайт example.com тут",
            "digits": "номер 1234 567 890 здесь",
            "ip": "адрес 10.0.0.1 тут",
            "initials": "подпись Иванов И. И. внизу",
            "name": "передайте, Иван Петров завтра",
        }
        for kind, text in cases.items():
            with self.subTest(kind=kind):
                self.assertIn(kind, audit_text(text))

    def test_result_never_contains_the_value(self):
        self.assertTrue(all("ivan" not in reason for reason in audit_text("ivan@mail.ru")))


class RedactorAuditTests(unittest.TestCase):
    def test_second_opinion_flags_what_the_first_pass_missed(self):
        blind = Redactor([], reviewers=[FakeNerDetector()])
        self.assertIn("ner", blind.audit("пишите Анна Петрова"))

    def test_audit_rules_are_injectable(self):
        redactor = Redactor([], audit_rules=lambda text: ["custom"])
        self.assertEqual(redactor.audit("любой текст"), ["custom"])

    def test_shared_list_from_audit_rules_is_not_mutated(self):
        shared: list[str] = []
        redactor = Redactor([], reviewers=[FakeNerDetector()], audit_rules=lambda _text: shared)
        self.assertEqual(redactor.audit("пишите Анна Петрова"), ["ner"])
        self.assertEqual(redactor.audit("чисто"), [])
        self.assertEqual(shared, [])

    def test_second_opinion_skips_labels(self):
        redactor = Redactor([], reviewers=[FakeNerDetector()])
        self.assertEqual(redactor.audit("пишите [PER]"), [])


class PipelineAuditTests(unittest.TestCase):
    def run_pipeline(self, text, audit):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "a.txt"
            source.write_text(text, encoding="utf-8")
            processing = Processing(default_registry(), lambda t: t, lambda *_: None, audit)
            return process_files([source], root / "out", processing)

    def test_leak_is_marked_for_manual_review(self):
        report = self.run_pipeline("Пишите ivan@mailbox", offline_redactor().audit)
        self.assertEqual(report.suspicious, ((1, ("email",)),))

    def test_audit_crash_is_not_silent(self):
        def broken(_text):
            raise RuntimeError("secret ivan@mail.ru")

        report = self.run_pipeline("текст", broken)
        self.assertEqual(report.suspicious, ((1, ("audit-failed",)),))

    def test_without_audit_nothing_is_marked(self):
        self.assertEqual(self.run_pipeline("ivan@mail.ru", None).suspicious, ())


class SelfcheckTests(unittest.TestCase):
    def test_blind_audit_is_rejected(self):
        with self.assertRaises(RuntimeError):
            verify_audit(lambda _text: [])

    def test_working_audit_is_accepted(self):
        verify_audit(offline_redactor().audit)


class CliAuditTests(unittest.TestCase):
    def invoke(self, text, factory):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "in").mkdir()
            (root / "in" / "a.txt").write_text(text, encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = main([str(root / "in"), str(root / "out")], factory)
            return code, err.getvalue()

    def test_missed_value_gives_exit_code_2_without_value_in_log(self):
        class Leaky(Redactor):
            def clean(self, text):  # пропускает всё, кроме пробы
                return super().clean(text) if "Иванов" in text else text

        code, err = self.invoke("Пишите ivan@mailbox", lambda: Leaky(offline_redactor()._detectors))
        self.assertEqual(code, 2)
        self.assertIn("Документ #1: проверьте вручную (email)", err)
        self.assertNotIn("ivan", err)

    def test_blind_audit_blocks_run(self):
        class BlindAudit(Redactor):
            def audit(self, text):
                return []

        code, _err = self.invoke("текст", lambda: BlindAudit(offline_redactor()._detectors))
        self.assertEqual(code, 1)
