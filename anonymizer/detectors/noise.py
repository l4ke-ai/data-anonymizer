"""Нормализация регистра и отсев заведомо не персональных находок NER."""

import re

from anonymizer.labels import LOCATION, ORGANIZATION
from anonymizer.spans import Span

_WORD = re.compile(r"[^\W\d_]{2,}")

# Слова заголовков («ЗАЯВЛЕНИЕ», «АНКЕТА ЧЛЕНА ОБЩЕСТВА»): Natasha видит в них организации.
_TITLE_WORDS = frozenset(
    (
        "заявление", "доверенность", "договор", "анкета", "справка", "расписка", "заявка",
        "протокол", "акт", "письмо", "жалоба", "ходатайство", "обращение", "согласие",
        "соглашение", "приказ", "уведомление", "члена", "общества",
    )
)  # fmt: skip
_MIN_LOC_LENGTH = 3


def is_noise(text: str, span: Span) -> bool:
    """Заведомо не персональные находки: «Эл.» как место, заголовок капсом как организация."""
    value = text[span.start : span.end]
    if span.label == LOCATION:
        return len(value.strip(". ")) < _MIN_LOC_LENGTH
    if span.label == ORGANIZATION:
        words = value.lower().split()
        return value.isupper() and all(word in _TITLE_WORDS for word in words)
    return False


def title_odd_case(text: str) -> str:
    """«ИВАНОВ», «КАлАШНИКоВ» → «Иванов»: NER опирается на заглавную букву. Длина не меняется."""

    def fix(match: re.Match[str]) -> str:
        word = match.group()
        fixed = word.title()
        # «ß» → «Ss»: смена длины сдвинула бы спаны, такие слова не трогаем.
        return word if word in (word.lower(), fixed) or len(fixed) != len(word) else fixed

    return _WORD.sub(fix, text)


def title_all(text: str) -> str:
    """«пишет иван петров» → «Пишет Иван Петров»: имя строчными тоже находится; длина та же."""

    def fix(match: re.Match[str]) -> str:
        word = match.group()
        fixed = word.title()
        # «ß» → «Ss»: смена длины сдвинула бы спаны (Variant без правок), слово не трогаем.
        return fixed if len(fixed) == len(word) else word

    return _WORD.sub(fix, text)
