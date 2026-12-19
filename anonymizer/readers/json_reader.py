"""JSON и JSONL, включая экспорт Telegram."""

import json
from pathlib import Path

from anonymizer.privacy import HIDDEN, is_private_key
from anonymizer.readers import telegram
from anonymizer.readers.plain import ENCODING
from anonymizer.redactor import Redact


def scrub(value: object, redact: Redact) -> object:
    """Обходит произвольный JSON: известные личные поля скрывает, остальное распознаёт."""
    if isinstance(value, dict):
        result: dict[str, object] = {}
        for key, item in value.items():
            name = redact(str(key))
            base, suffix = name, len(result)
            while name in result:  # «[EMAIL]_2» мог уже занять и сам суффикс
                name = f"{base}_{suffix}"
                suffix += 1
            result[name] = HIDDEN if is_private_key(str(key)) else scrub(item, redact)
        return result
    if isinstance(value, list):
        return [scrub(item, redact) for item in value]
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return redact(str(value))
    return value


def json_text(data: object, redact: Redact) -> str:
    if telegram.is_export(data):
        text = telegram.render(data, redact)
        extra = telegram.extra_fields(data)
        if not extra:
            return text
        return f"{text}\n\n{json.dumps(scrub(extra, redact), ensure_ascii=False, indent=2)}"
    return json.dumps(scrub(data, redact), ensure_ascii=False, indent=2)


class JsonReader:
    suffixes: tuple[str, ...] = (".json",)

    def read(self, path: Path, redact: Redact) -> str:
        return json_text(json.loads(path.read_text(encoding=ENCODING)), redact)


class JsonLinesReader:
    suffixes: tuple[str, ...] = (".jsonl",)

    def read(self, path: Path, redact: Redact) -> str:
        lines = path.read_text(encoding=ENCODING).splitlines()
        return "\n\n".join(json_text(json.loads(line), redact) for line in lines if line.strip())
