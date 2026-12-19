"""Независимая проверка результата: ищет остатки персональных данных без NER и таблицы правил.

Правила здесь нарочно грубее и шире, чем в detectors/patterns.py: пропущенное правилами
значение должно попасть хотя бы под общий признак. Возвращаются только названия признаков,
сами найденные фрагменты не выводятся: они могут быть персональными данными.
"""

import re
from collections.abc import Callable

Audit = Callable[[str], list[str]]

# Метки замены «[PHONE]» не считаются остатком.
_LABEL = re.compile(r"\[[A-Z_]+\]")
_CHECKS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"[\w.+-]\s?(?:@|\(at\)|\[at\])\s?[\w-]")),
    ("url", re.compile(r"(?i)://|\bwww\.|\bt\.me\b|\b[\w-]+\.(?:ru|com|org|net|su|рф|kz|ua|by)\b")),
    # Семь цифр и больше, даже если между ними до двух разделителей.
    ("digits", re.compile(r"\d(?:[^\w\n]{0,2}\d){6,}")),
    ("ip", re.compile(r"(?<!\d)\d{1,3}(?:\.\d{1,3}){3}(?!\d)")),
    (
        "initials",
        re.compile(r"\b[А-ЯЁ]\.\s?[А-ЯЁ]\.\s?[А-ЯЁ][а-яё]+|\b[А-ЯЁ][а-яё]+\s[А-ЯЁ]\.\s?[А-ЯЁ]\."),
    ),
    # Два слова с заглавной буквы подряд внутри предложения: вероятное ФИО.
    ("name", re.compile(r"[а-яё,:]\s+[А-ЯЁ][а-яё]{2,}\s+[А-ЯЁ][а-яё]{2,}\b")),
)


def strip_labels(text: str) -> str:
    return _LABEL.sub(" ", text)


def audit_text(text: str) -> list[str]:
    """Признаки остаточных персональных данных; пустой список — подозрений нет."""
    clean = strip_labels(text)
    return [name for name, check in _CHECKS if check.search(clean)]
