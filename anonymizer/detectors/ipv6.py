"""IPv6: кандидатов находит выражение, проверяет модуль ipaddress."""

import ipaddress
import re
from collections.abc import Iterator

from anonymizer.spans import Span

_MIN_LETTER_GROUP = 3
_CANDIDATE = re.compile(r"(?<![0-9A-Fa-f.])[0-9A-Fa-f.]*(?::[0-9A-Fa-f.]*){2,}")


class Ipv6Detector:
    """Проверка через ipaddress не даёт принять время 10:00:00 за адрес."""

    def detect(self, text: str) -> Iterator[Span]:
        for match in _CANDIDATE.finditer(text):
            value, start = match.group(), match.start()
            # Знаки препинания вокруг адреса: "IP:2001:db8::1."
            value = value.rstrip(".")
            if value.startswith(":") and not value.startswith("::"):
                value, start = value[1:], start + 1
            if value.endswith(":") and not value.endswith("::"):
                value = value[:-1]
            if _looks_like_address(value) and _is_ipv6(value):
                yield Span(start, start + len(value), "IP")


def _looks_like_address(value: str) -> bool:
    """Отсекает записи вроде a::b: нужна цифра или группа из трёх и более знаков."""
    return any(char.isdigit() for char in value) or any(
        len(g) >= _MIN_LETTER_GROUP for g in value.split(":")
    )


def _is_ipv6(value: str) -> bool:
    try:
        ipaddress.IPv6Address(value)
    except ValueError:
        return False
    return True
