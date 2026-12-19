"""Проверка перед запуском: детектор обязан скрыть заведомо известные данные."""

from anonymizer.audit import Audit
from anonymizer.redactor import Redact

PROBE = "Иван Иванович Иванов, телефон +7 900 123-45-67, test@example.com"
SECRETS = ("Иванов", "900 123", "test@example.com")


def verify_detector(redact: Redact) -> None:
    result = redact(PROBE)
    if any(secret in result for secret in SECRETS):
        raise RuntimeError("Проверка детектора не прошла")


def verify_audit(audit: Audit) -> None:
    """Аудит обязан заметить заведомо нескрытые данные, иначе «чисто» ничего не значит."""
    if not audit(PROBE):
        raise RuntimeError("Проверка аудита не прошла")
