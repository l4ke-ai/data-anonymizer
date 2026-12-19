"""Экспорт чата Telegram Desktop: только тексты и условные номера авторов."""

from typing import Any, TypeGuard

from anonymizer.redactor import Redact

_MESSAGE_TYPES = ("message", "service")
# Метаданные чата, которые render() сознательно отбрасывает; любое другое поле верхнего
# уровня сохраняется отдельно (см. extra_fields), а не теряется.
METADATA_KEYS = frozenset(("name", "type", "id", "messages"))


def _is_message(item: object) -> bool:
    return (
        isinstance(item, dict)
        and item.get("type") in _MESSAGE_TYPES
        and isinstance(item.get("id"), int)
        and isinstance(item.get("date"), str)
    )


def is_export(data: object) -> TypeGuard[dict[str, Any]]:
    """Структура сообщений как в Telegram; поля верхнего уровня на это решение не влияют."""
    if not isinstance(data, dict):
        return False
    messages = data.get("messages")
    return isinstance(messages, list) and bool(messages) and all(map(_is_message, messages))


def extra_fields(export: dict[str, Any]) -> dict[str, Any]:
    """Поля верхнего уровня, которых нет в обычном экспорте: их нельзя молча отбросить."""
    return {key: value for key, value in export.items() if key not in METADATA_KEYS}


def message_text(value: object) -> str:
    """Склеивает строковое и форматированное (список, словарь) поле text."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(message_text(item) for item in value)
    if isinstance(value, dict):
        return message_text(value.get("text", ""))
    return ""


def render(export: dict[str, Any], redact: Redact) -> str:
    authors: dict[str, int] = {}
    lines: list[str] = []
    for message in export["messages"]:
        if not isinstance(message, dict) or message.get("type", "message") != "message":
            continue
        content = message_text(message.get("text", ""))
        if not content.strip():
            continue
        author = str(message.get("from_id") or message.get("from") or "unknown")
        number = authors.setdefault(author, len(authors) + 1)
        lines.append(f"Участник {number}: {redact(content)}")
    return "\n\n".join(lines)
