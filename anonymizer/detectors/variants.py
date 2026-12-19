"""Копии текста для второго мнения NER с обратным переводом смещений в исходный текст."""

import re
from collections.abc import Callable
from dataclasses import dataclass

Replace = Callable[[str], str]
# Имя латиницей — это минимум два слова с заглавной буквы подряд; одиночные слова не трогаем.
_LATIN_RUN = re.compile(r"\b[A-Z][a-z]{1,}(?:[ \t]+[A-Z][a-z]{1,})+\b")
_HYPHEN_BREAK = re.compile(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)")
# Порядок важен: сначала длинные сочетания.
_TRANSLIT = (
    ("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"), ("ch", "ч"), ("sh", "ш"),
    ("yu", "ю"), ("ya", "я"), ("yo", "ё"), ("ye", "е"), ("iy", "ий"), ("ey", "ей"), ("yy", "ый"),
    ("a", "а"), ("b", "б"), ("c", "к"), ("d", "д"), ("e", "е"), ("f", "ф"), ("g", "г"),
    ("h", "х"), ("i", "и"), ("j", "й"), ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"),
    ("o", "о"), ("p", "п"), ("q", "к"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"),
    ("v", "в"), ("w", "в"), ("x", "кс"), ("y", "ы"), ("z", "з"),
)  # fmt: skip


@dataclass(frozen=True)
class Variant:
    """Текст-копия и список замен (начало, конец в копии; начало, конец в исходнике)."""

    text: str
    edits: tuple[tuple[int, int, int, int], ...]

    def to_original(self, position: int, *, end: bool) -> int:
        """Смещение копии → смещение исходного текста; внутри замены прилипает к её краю."""
        shift = 0
        for new_start, new_end, old_start, old_end in self.edits:
            if new_start < position < new_end:
                return old_end if end else old_start
            counted = (
                new_end <= position if (new_end > new_start or not end) else new_end < position
            )
            if counted:
                shift += (old_end - old_start) - (new_end - new_start)
        return position + shift


def transliterate(word: str) -> str:
    lowered, result, i = word.lower(), [], 0
    while i < len(lowered):
        for latin, cyrillic in _TRANSLIT:
            if lowered.startswith(latin, i):
                result.append(cyrillic)
                i += len(latin)
                break
        else:  # пробелы и всё, чего нет в таблице, остаются как есть
            result.append(lowered[i])
            i += 1
    return "".join(result)


def latin_variant(text: str) -> Variant | None:
    """Латинские слова → кириллица с заглавной буквы: «Ivanov Ivan» → «Иванов Иван»."""
    return _replaced(text, _LATIN_RUN, lambda run: transliterate(run).title())


def hyphen_variant(text: str) -> Variant | None:
    """Склеивает слово, разорванное переносом «Петро-⏎вский»."""
    return _replaced(text, _HYPHEN_BREAK, lambda _gap: "")


def _replaced(text: str, pattern: re.Pattern[str], replace: Replace) -> Variant | None:
    parts: list[str] = []
    edits: list[tuple[int, int, int, int]] = []
    last = 0
    new_length = 0
    for match in pattern.finditer(text):
        kept = text[last : match.start()]
        parts.append(kept)
        new_length += len(kept)
        new = replace(match.group())
        parts.append(new)
        edits.append((new_length, new_length + len(new), match.start(), match.end()))
        new_length += len(new)
        last = match.end()
    if not edits:
        return None
    parts.append(text[last:])
    return Variant("".join(parts), tuple(edits))
