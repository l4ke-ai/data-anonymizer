"""CSV с автоопределением разделителя."""

import csv
from pathlib import Path

from anonymizer.privacy import HIDDEN, is_private_key
from anonymizer.readers.plain import ENCODING
from anonymizer.redactor import Redact

SNIFF_BYTES = 8192


class CsvReader:
    suffixes: tuple[str, ...] = (".csv",)

    def read(self, path: Path, redact: Redact) -> str:
        raw = path.read_text(encoding=ENCODING)
        dialect: type[csv.Dialect]
        try:
            dialect = csv.Sniffer().sniff(raw[:SNIFF_BYTES], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(raw.splitlines(keepends=True), dialect))
        if not rows:
            return ""
        private = {i for i, name in enumerate(rows[0]) if is_private_key(name.strip())}
        return "\n".join(
            " | ".join(
                HIDDEN if i in private and number else redact(cell) for i, cell in enumerate(row)
            )
            for number, row in enumerate(rows)
        )
