"""Проверка перед запуском: детектор обязан скрыть заведомо известные данные."""

from anonymizer.redactor import Redact

PROBE = "Иван Иванович Иванов, телефон +7 900 123-45-67, test@example.com"
SECRETS = ("Иванов", "900 123", "test@example.com")


def verify_detector(redact: Redact) -> None:
    result = redact(PROBE)
    if any(secret in result for secret in SECRETS):
        raise RuntimeError("Проверка детектора не прошла")
