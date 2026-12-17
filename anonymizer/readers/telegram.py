"""Экспорт чата Telegram Desktop: только тексты и условные номера авторов."""

from typing import Any, TypeGuard

from anonymizer.redactor import Redact


def is_export(data: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(data, dict) and isinstance(data.get("messages"), list)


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
