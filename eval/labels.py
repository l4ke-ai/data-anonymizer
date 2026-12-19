"""Единственная таблица соответствия меток эталона и меток кандидатов."""

_PER = frozenset({"PER", "NAME"})
_LOC = frozenset({"LOC", "ADDRESS"})
_ADDRESS = frozenset({"ADDRESS", "LOC"})
# Регулярки называют номер документа ID или DOCUMENT в зависимости от формы записи.
_DOC_NUMBER = frozenset({"DOCUMENT", "ID"})

# Метка эталона -> метки кандидата, которые считаются верным типом.
# Совпадение метки с меткой эталона буквально (кандидаты-LLM, rubert) верно всегда.
LABEL_MAP: dict[str, frozenset[str]] = {
    "FIRST_NAME": _PER,
    "MIDDLE_NAME": _PER,
    "LAST_NAME": _PER,
    "PERSON": _PER,
    "CITY": _LOC,
    "REGION": _LOC,
    "COUNTRY": _LOC,
    "STATE_OR_PROVINCE": _LOC,
    "DISTRICT": _LOC,
    "LOCATION": _LOC,
    "STREET": _ADDRESS,
    "HOUSE": _ADDRESS,
    "APARTMENT": _ADDRESS,
    "ADDRESS": _ADDRESS,
    "ORGANIZATION": frozenset({"ORG"}),
    "PHONE": frozenset({"PHONE"}),
    "EMAIL": frozenset({"EMAIL"}),
    "URL": frozenset({"URL"}),
    "IP_ADDRESS": frozenset({"IP"}),
    "PASSPORT": _DOC_NUMBER,
    "INN": _DOC_NUMBER,
    "SNILS": _DOC_NUMBER,
    "OMS": _DOC_NUMBER,
    "DOC_NUMBER": _DOC_NUMBER,
    "DRIVER_LICENSE": _DOC_NUMBER,
    "MILITARY_ID": _DOC_NUMBER,
    "BIRTH_CERTIFICATE": _DOC_NUMBER,
    "CREDIT_CARD": frozenset({"ID", "IBAN"}),
    "DATE_OF_BIRTH": frozenset({"DOB", "DATE"}),
    "TELEGRAM": frozenset({"TELEGRAM", "URL"}),
}


def label_matches(gold: str, predicted: str) -> bool:
    """KeyError на неизвестной метке эталона: таблицу надо дополнить, а не молча занизить."""
    return predicted == gold or predicted in LABEL_MAP[gold]
