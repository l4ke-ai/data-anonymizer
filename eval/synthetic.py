"""Синтетический эталон: шаблоны документов + Faker ru_RU, разметка известна при сборке."""

import datetime
import random
from collections.abc import Callable
from dataclasses import dataclass

from anonymizer.spans import Span
from eval.metrics import Document

Item = str | tuple[str, str]
Case = str  # nomn, gent, datv, accs, ablt

_HARD_CONSONANTS = set("гкхжшчщ")
_HISSING = set("жшчщц")
_FEMALE_SHARE = 0.5
_REGION_SHARE = 0.3
_APARTMENT_SHARE = 0.7


class Builder:
    """Склеивает текст из литералов и размеченных значений."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self._gold: list[Span] = []
        self._length = 0

    def add(self, *items: Item) -> None:
        for item in items:
            label, value = ("", item) if isinstance(item, str) else item
            if label:
                self._gold.append(Span(self._length, self._length + len(value), label))
            self._parts.append(value)
            self._length += len(value)

    def build(self, doc_id: str) -> Document:
        return Document(doc_id, "".join(self._parts), tuple(self._gold))


def _first_name_a(word: str, case: Case) -> str:
    """Имена на -а/-я: Анна, Никита, Мария, Илья."""
    stem, last = word[:-1], word[-1]
    if last == "я":
        soft_i = stem.endswith("и")
        endings = {"gent": "и", "datv": "и" if soft_i else "е", "accs": "ю", "ablt": "ей"}
    else:
        gent = "и" if stem[-1] in _HARD_CONSONANTS else "ы"
        ablt = "ей" if stem[-1] in _HISSING else "ой"
        endings = {"gent": gent, "datv": "е", "accs": "у", "ablt": ablt}
    return stem + endings[case]


def _last(word: str, case: Case, female: bool) -> str:
    if female and word.endswith(("ова", "ева", "ёва", "ина", "ына")):
        return word[:-1] + ("у" if case == "accs" else "ой")
    if female and word.endswith("ая"):
        return word[:-2] + ("ую" if case == "accs" else "ой")
    if not female and word.endswith(("ов", "ев", "ёв", "ин", "ын")):
        return word + {"gent": "а", "datv": "у", "ablt": "ым"}[case]
    if not female and word.endswith("ий"):
        return word[:-2] + {"gent": "ого", "datv": "ому", "ablt": "им"}[case]
    return word


def _middle(word: str, case: Case, female: bool) -> str:
    if female:
        return word[:-1] + {"gent": "ы", "datv": "е", "accs": "у", "ablt": "ой"}[case]
    return word + {"gent": "а", "datv": "у", "ablt": "ем"}[case]


def _first(word: str, case: Case, female: bool) -> str:
    if word.endswith(("а", "я")):
        return _first_name_a(word, case)
    if female:
        return word
    if word.endswith(("й", "ь")):
        return word[:-1] + {"gent": "я", "datv": "ю", "ablt": "ем"}[case]
    ablt = "ем" if word[-1] in _HISSING else "ом"
    return word + {"gent": "а", "datv": "у", "ablt": ablt}[case]


_PARTS = {"last": _last, "middle": _middle, "first": _first}


def inflect(word: str, case: Case, part: str, female: bool) -> str:
    """Падежная форма части ФИО. Неизвестный тип склонения остаётся в именительном.

    shortcut: правила покрывают типичные фамилии Faker (-ов/-ев/-ин/-ский), не все
    русские фамилии; для полноты нужен морфологический словарь.
    """
    if case == "nomn":
        return word
    # Винительный у одушевлённых мужского рода совпадает с родительным.
    if case == "accs" and not (female or word.endswith(("а", "я"))):
        case = "gent"
    return _PARTS[part](word, case, female)


@dataclass(frozen=True)
class Person:
    last: str
    first: str
    middle: str
    female: bool

    def form(self, part: str, case: Case) -> str:
        word = {"last": self.last, "first": self.first, "middle": self.middle}[part]
        return inflect(word, case, part, self.female)

    def full(self, case: Case = "nomn", order: str = "lfm") -> list[Item]:
        labels = {"l": ("last", "LAST_NAME"), "f": ("first", "FIRST_NAME")}
        labels["m"] = ("middle", "MIDDLE_NAME")
        items: list[Item] = []
        for key in order:
            part, label = labels[key]
            items += [" "] if items else []
            items.append((label, self.form(part, case)))
        return items

    def initials(self, case: Case = "nomn", surname_first: bool = True) -> list[Item]:
        first: Item = ("FIRST_NAME", self.first[0] + ".")
        middle: Item = ("MIDDLE_NAME", self.middle[0] + ".")
        last: Item = ("LAST_NAME", self.form("last", case))
        return [last, " ", first, middle] if surname_first else [first, middle, " ", last]


# Опорная дата вместо «сегодня»: один seed даёт одни и те же документы в любой день.
REFERENCE_DATE = datetime.date(2026, 12, 1)
BIRTH_FROM, BIRTH_TO = datetime.date(1940, 1, 1), datetime.date(2008, 12, 1)


class Generator:
    """Детерминированный генератор: один seed — один и тот же набор документов."""

    def __init__(self, seed: int) -> None:
        from faker import Faker  # noqa: PLC0415  (зависимость только для оценки)

        self.rng = random.Random(seed)
        self.fake = Faker("ru_RU")
        self.fake.seed_instance(seed)

    def person(self) -> Person:
        f = self.fake
        if self.rng.random() < _FEMALE_SHARE:
            names = (f.last_name_female(), f.first_name_female(), f.middle_name_female())
            female = True
        else:
            names = (f.last_name_male(), f.first_name_male(), f.middle_name_male())
            female = False
        last, first, middle = map(str, names)
        return Person(last, first, middle, female)

    def date(self) -> str:
        start = REFERENCE_DATE - datetime.timedelta(days=5 * 365)
        return str(self.fake.date_between_dates(start, REFERENCE_DATE).strftime("%d.%m.%Y"))

    def dob(self) -> Item:
        born = self.fake.date_between_dates(BIRTH_FROM, BIRTH_TO)
        return ("DATE_OF_BIRTH", str(born.strftime("%d.%m.%Y")))

    def phone(self) -> Item:
        return ("PHONE", str(self.fake.phone_number()))

    def email(self) -> Item:
        return ("EMAIL", str(self.fake.free_email()))

    def passport(self) -> Item:
        value = str(self.fake.passport_number())
        variants = [value, value.replace(" ", "", 1), value.replace(" ", "")]
        return ("PASSPORT", self.rng.choice(variants))

    def inn(self) -> Item:
        return ("INN", str(self.fake.individuals_inn()))

    def snils(self) -> Item:
        d = str(self.fake.snils())
        return ("SNILS", self.rng.choice([d, f"{d[:3]}-{d[3:6]}-{d[6:9]} {d[9:]}"]))

    def oms(self) -> Item:
        return ("OMS", str(self.fake.numerify("################")))

    def card(self) -> Item:
        d = str(self.fake.credit_card_number(card_type=self.rng.choice(["visa", "mir"])))
        grouped = " ".join(d[i : i + 4] for i in range(0, 16, 4))
        return ("CREDIT_CARD", self.rng.choice([d, grouped]))

    def address(self) -> list[Item]:
        f = self.fake
        items: list[Item] = []
        if self.rng.random() < _REGION_SHARE:
            items += [("REGION", str(f.region())), ", "]
        items += ["г. ", ("CITY", str(f.city_name())), ", ", ("STREET", str(f.street_name()))]
        items += [", д. ", ("HOUSE", str(f.building_number()))]
        if self.rng.random() < _APARTMENT_SHARE:
            items += [", кв. ", ("APARTMENT", str(self.rng.randint(1, 300)))]
        return items

    def company(self) -> str:
        # Название организации не ПДн: нужно для оценки лишней маскировки.
        return self.rng.choice(["Ромашка", "Вектор", "Северный путь", "Альфа-Сервис", "Гранит"])


def _statement(g: Generator, b: Builder) -> None:
    p, other = g.person(), g.person()
    b.add(f"Директору ООО «{g.company()}»\nот ", *p.full("gent"), "\n")
    b.add("проживающего по адресу: ", *g.address(), "\nтел. ", g.phone(), "\n\n")
    b.add("ЗАЯВЛЕНИЕ\n\nПрошу выдать мне справку о членстве. Паспорт ", g.passport())
    b.add(f", выдан {g.date()}. Ответ прошу направить на почту ", g.email(), ".\n")
    b.add("Документы передаю через ", *other.full("accs", "fm"), " (тел. ", g.phone(), ").\n\n")
    b.add(f"{g.date()}    ________ / ", *p.initials(surname_first=False), "\n")


def _contract(g: Generator, b: Builder) -> None:
    p = g.person()
    series = str(g.fake.numerify("## ##"))
    number = str(g.fake.numerify("######"))
    b.add(f"ДОГОВОР № {g.rng.randint(10, 999)}/{g.rng.randint(20, 26)}\n")
    b.add("г. ", ("CITY", str(g.fake.city_name())), f"    {g.date()}\n\n")
    b.add(f"ООО «{g.company()}», в лице генерального директора, с одной стороны, и ")
    b.add(*p.full(), ", паспорт серии ", ("PASSPORT", series), " № ", ("PASSPORT", number))
    b.add(", именуемый в дальнейшем «Заказчик», с другой стороны, заключили договор.\n")
    b.add("1. Оплата производится на карту ", g.card(), " в течение 5 дней.\n")
    b.add("2. Уведомления направляются по адресу: ", *g.address(), ".\n\n")
    b.add("Реквизиты Заказчика: ИНН ", g.inn(), ", e-mail ", g.email(), ", тел. ", g.phone())
    b.add("\n\nЗаказчик ________ ", *p.initials(), "\n")


def _power_of_attorney(g: Generator, b: Builder) -> None:
    p, agent = g.person(), g.person()
    b.add("ДОВЕРЕННОСТЬ\n\n", ("CITY", str(g.fake.city_name())), f", {g.date()}\n\n")
    b.add("Я, ", *p.full(), ", ", g.dob(), " года рождения, паспорт ", g.passport())
    b.add(", зарегистрированный по адресу: ", *g.address(), ", настоящей доверенностью ")
    b.add("уполномочиваю ", *agent.full("accs"), ", СНИЛС ", g.snils(), ", представлять мои ")
    b.add("интересы. Связь с представителем: ", g.phone(), ".\n\n")
    b.add("Доверенность выдана ", *agent.initials("datv"), " сроком на один год.\n")


def _telegram(g: Generator, b: Builder) -> None:
    a, c = g.person(), g.person()
    nick = str(g.fake.user_name())
    lines: list[list[Item]] = [
        ["Привет! Это ", ("FIRST_NAME", a.first), ", мой номер ", g.phone()],
        ["Привет, ", ("FIRST_NAME", a.form("first", "nomn")), ". Скинь паспорт для пропуска"],
        ["Паспорт ", g.passport(), ", прописка ", *g.address()],
        ["Деньги переведу на ", g.card(), ", карта на ", *c.full("accs", "fm")],
        ["Пиши лучше в телегу ", ("TELEGRAM", f"@{nick}"), " или на ", g.email()],
        ["Передай ", *a.full("datv", "fl"), ", что встреча завтра"],
    ]
    for i, line in enumerate(g.rng.sample(lines, g.rng.randint(3, len(lines)))):
        author = a if i % 2 == 0 else c
        b.add(f"[{g.date()} {g.rng.randint(8, 22):02d}:{g.rng.randint(0, 59):02d}] ")
        b.add(*author.full("nomn", "fl"), ": ", *line, "\n")


def _form(g: Generator, b: Builder) -> None:
    p = g.person()
    b.add("АНКЕТА ЧЛЕНА ОБЩЕСТВА\n\n")
    b.add("Фамилия: ", ("LAST_NAME", p.last), "\nИмя: ", ("FIRST_NAME", p.first))
    b.add("\nОтчество: ", ("MIDDLE_NAME", p.middle), "\nДата рождения: ", g.dob())
    b.add("\nМесто жительства: ", *g.address(), "\nТелефон: ", g.phone())
    b.add("\nЭл. почта: ", g.email(), "\nСНИЛС: ", g.snils(), "\nИНН: ", g.inn())
    b.add("\nПолис ОМС: ", g.oms(), "\n")


TEMPLATES: dict[str, Callable[[Generator, Builder], None]] = {
    "statement": _statement,
    "contract": _contract,
    "power_of_attorney": _power_of_attorney,
    "telegram": _telegram,
    "form": _form,
}


def generate(count: int, seed: int) -> list[Document]:
    generator = Generator(seed)
    kinds = list(TEMPLATES)
    docs = []
    for i in range(count):
        kind = kinds[i % len(kinds)]
        builder = Builder()
        TEMPLATES[kind](generator, builder)
        docs.append(builder.build(f"synthetic-{kind}-{i:04d}"))
    return docs
