"""Сложные случаи: примеры из doc/limitations.md и известные слабые места NER."""

import zipfile
from pathlib import Path

from anonymizer.readers.docx_reader import DocxReader
from eval.metrics import Document
from eval.synthetic import Builder, Item

_CASES: dict[str, list[Item]] = {
    "passport-lowercase": ["Паспорт ", ("PASSPORT", "ab1234567"), " выдан в 2019 году."],
    "phone-slashes": ["Звоните: ", ("PHONE", "8/900/123/45/67"), " после обеда."],
    "email-at-obfuscated": ["Пишите на ", ("EMAIL", "petrov.test (at) example.com"), "."],
    "email-at-brackets": ["Почта ", ("EMAIL", "petrov.test[at]example[dot]com")],
    "phone-zero-width": ["Тел. ", ("PHONE", "+7\u200b900\u200b123\u200b45\u200b67")],
    "inn-zero-width": ["ИНН ", ("INN", "7712\u200b345\u200b678\u200b90")],
    "address-pr-number": [
        "Адрес: ",
        ("STREET", "пр. 50 лет Октября"),
        ", д. ",
        ("HOUSE", "5"),
    ],
    "address-pr-short": ["Живу на ", ("STREET", "пр. 5"), ", рядом с парком."],
    "name-line-break": ["Заявитель Иван", "\n", "Петров просит..."],
    "name-hyphen-break": ["Ответственный: ", ("LAST_NAME", "Петро-\nвский"), " А. В."],
    "name-genitive": ["От ", ("LAST_NAME", "Смирновой"), " ", ("FIRST_NAME", "Анны")],
    "name-dative": ["Выдать ", ("LAST_NAME", "Кузнецову"), " ", ("FIRST_NAME", "Петру")],
    "name-instrumental": ["Договор с ", ("LAST_NAME", "Морозовым"), " расторгнут."],
    "initials-after": [
        "Подписал ",
        ("LAST_NAME", "Соколов"),
        " ",
        ("FIRST_NAME", "И."),
        ("MIDDLE_NAME", "П."),
    ],
    "initials-before": [
        ("FIRST_NAME", "И."),
        " ",
        ("MIDDLE_NAME", "П."),
        " ",
        ("LAST_NAME", "Соколов"),
        " против.",
    ],
    "name-lowercase": ["пишет ", ("FIRST_NAME", "иван"), " ", ("LAST_NAME", "петров"), " из чата"],
    "name-caps": ["ФИО ПОЛУЧАТЕЛЯ ", ("LAST_NAME", "ВОЛКОВА"), " ", ("FIRST_NAME", "ЕЛЕНА")],
    "name-latin": [("LAST_NAME", "Ivanov"), " ", ("FIRST_NAME", "Ivan"), " wrote to support."],
    "name-translit-patronymic": [
        "Applicant: ",
        ("LAST_NAME", "Petrov"),
        " ",
        ("FIRST_NAME", "Sergey"),
        " ",
        ("MIDDLE_NAME", "Ivanovich"),
    ],
    "name-lowercase-chat": ["привет, я ", ("FIRST_NAME", "анна"), ", позвоните позже"],
    "snils-no-separators": ["снилс ", ("SNILS", "12345678901")],
    "card-dashes": ["Карта ", ("CREDIT_CARD", "2200-1234-5678-9012")],
    "passport-separate": ["Паспорт ", ("PASSPORT", "88 15"), ", номер ", ("PASSPORT", "451234")],
    "email-at-parens": ["Пишите ", ("EMAIL", "petrov.test (at) example.com"), " днём."],
    "address-shosse": [("STREET", "Дмитровское шоссе"), ", дом ", ("HOUSE", "10")],
    "address-ul-no-dot": ["Живу на ", ("STREET", "ул Жукова"), ", ", ("HOUSE", "5")],
    "address-translit": [("STREET", "ul. Abaya"), " D. ", ("HOUSE", "10")],
    "address-house-only": ["В д. ", ("HOUSE", "200"), ", оф. ", ("APARTMENT", "18")],
    "url-no-scheme": ["Сайт ", ("URL", "example.com/path?x=1"), " работает."],
    "article-not-pii": ["Артикул AB1234567 на складе, ", ("FIRST_NAME", "Олег"), " проверил."],
}
# Перенос строки между именем и фамилией: значения задаются после сборки.
_SPLIT_NAME = {"name-line-break": [("FIRST_NAME", "Иван"), ("LAST_NAME", "Петров")]}


def hard_cases() -> list[Document]:
    docs = []
    for case, items in _CASES.items():
        builder = Builder()
        builder.add(*items)
        doc = builder.build(f"hard-{case}")
        if case in _SPLIT_NAME:
            doc = _label_values(doc, _SPLIT_NAME[case])
        docs.append(doc)
    return docs


def _label_values(doc: Document, values: list[tuple[str, str]]) -> Document:
    from anonymizer.spans import Span  # noqa: PLC0415

    gold = list(doc.gold)
    for label, value in values:
        start = doc.text.index(value)
        gold.append(Span(start, start + len(value), label))
    return Document(doc.doc_id, doc.text, tuple(sorted(gold)))


# DOCX собирается вручную: python-docx не умеет создавать сноски.
_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml"

DOCX_PARTS = {
    "body": "Заявление о вступлении. Прошу принять меня в члены общества.",
    "header": "Исполнитель: Кузнецов Пётр, тел. +7 900 555-12-34",
    "footer": "Контакт: kuznetsov.test@example.com",
    "footnote": "Паспорт 4512 345678 предъявлен лично.",
}
DOCX_VALUES = {
    "header": [("LAST_NAME", "Кузнецов"), ("FIRST_NAME", "Пётр"), ("PHONE", "+7 900 555-12-34")],
    "footer": [("EMAIL", "kuznetsov.test@example.com")],
    "footnote": [("PASSPORT", "4512 345678")],
}


def _paragraph(text: str, extra: str = "") -> str:
    return f"<w:p>{extra}<w:r><w:t>{text}</w:t></w:r></w:p>"


def build_docx(path: Path) -> None:
    """Колонтитулы и сноска с ПДн, в теле документа ПДн нет."""
    p = DOCX_PARTS
    ref = '<w:r><w:footnoteReference w:id="1"/></w:r>'
    body = f"<w:p><w:r><w:t>{p['body']}</w:t></w:r>{ref}</w:p>"
    sect = '<w:sectPr><w:headerReference w:type="default" r:id="rIdH"/>'
    sect += '<w:footerReference w:type="default" r:id="rIdF"/></w:sectPr>'
    files = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{_CT}.document.main+xml"/>'
            f'<Override PartName="/word/header1.xml" ContentType="{_CT}.header+xml"/>'
            f'<Override PartName="/word/footer1.xml" ContentType="{_CT}.footer+xml"/>'
            f'<Override PartName="/word/footnotes.xml" ContentType="{_CT}.footnotes+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{_REL}/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        ),
        "word/_rels/document.xml.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rIdH" Type="{_REL}/header" Target="header1.xml"/>'
            f'<Relationship Id="rIdF" Type="{_REL}/footer" Target="footer1.xml"/>'
            f'<Relationship Id="rIdN" Type="{_REL}/footnotes" Target="footnotes.xml"/>'
            "</Relationships>"
        ),
        "word/document.xml": f"<w:document {_W} {_R}><w:body>{body}{sect}</w:body></w:document>",
        "word/header1.xml": f"<w:hdr {_W}>{_paragraph(p['header'])}</w:hdr>",
        "word/footer1.xml": f"<w:ftr {_W}>{_paragraph(p['footer'])}</w:ftr>",
        "word/footnotes.xml": (
            f'<w:footnotes {_W}><w:footnote w:id="1">{_paragraph(p["footnote"])}</w:footnote></w:footnotes>'
        ),
    }
    with zipfile.ZipFile(path, "w") as archive:
        for name, xml in files.items():
            archive.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + xml)


def docx_lost_values(path: Path) -> dict[str, list[str]]:
    """Значения ПДн из колонтитулов и сносок, которых нет в тексте, отданном на обезличивание.

    Такие значения не утекают (в выходной файл не попадают), но и текст вокруг них теряется.
    """
    seen = DocxReader().read(path, lambda text: text)
    return {
        part: [value for _label, value in values if value not in seen]
        for part, values in DOCX_VALUES.items()
    }
