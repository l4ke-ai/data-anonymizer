# 🧑‍💻 Разработка

## Окружение

Python 3.10–3.12.

```bash
make venv
source .venv/bin/activate
pre-commit install
```

## Проверки

| Команда | Что делает |
| --- | --- |
| `make lint` | `ruff check` (включая правила безопасности `S`) и проверка формата |
| `make format` | автоисправление и форматирование |
| `make types` | `mypy --strict` (для тестов аннотации не обязательны) |
| `make test` | pytest с покрытием ветвей, порог 90 % |
| `make audit` | `pip-audit` по рабочим зависимостям, нужна сеть |
| `make check` | lint, types, test |
| `make eval` | замер качества, см. [eval/README.md](../eval/README.md) |

`REQUIRE_NER=1 make test` превращает отсутствие Natasha из пропуска теста в ошибку.

> [!IMPORTANT]
> В тестах только выдуманные данные. Реальные документы не коммитятся, даже в виде фрагментов.

## CI

`.github/workflows/tests.yml` запускается при push в `main` и вручную, на self-hosted runner'ах ARM64 и X64. Шаги: установка, `pip check`, ruff, mypy, pytest, pip-audit.

> [!CAUTION]
> Не добавляйте триггер `pull_request` без изоляции: репозиторий публичный, и чужой код исполнялся бы на этих машинах.

## Как расширить

**Новый формат**

1. Создайте в `anonymizer/readers/` класс с `suffixes` и `read(path, redact)`.
2. Добавьте его в `default_registry`.
3. Пропустите через `redact` всё извлечённое содержимое и напишите тест, что секрет не попал в результат.

**Новое правило**

Добавьте пару `(метка, выражение)` в `anonymizer/detectors/patterns.py` и два теста в `tests/test_leaks.py`: значение скрывается, нейтральный текст не меняется. Чтобы убедиться, что тест ловит ошибку, временно сломайте правило и проверьте, что тест падает. Затем запустите `make eval` и посмотрите, как изменились утечки и лишняя маскировка.

**Новый детектор**

Реализуйте `detect(text) -> Iterable[Span]` и подключите в `factory.build_redactor` (необязательный — записью в `OPTIONAL_DETECTORS`). Пересечения объединятся сами.

## Диаграммы

Исходники лежат в `doc/diagrams/*.puml`, общий стиль в `style.iuml`. После правки перерисуйте SVG и закоммитьте оба файла:

```bash
plantuml -tsvg doc/diagrams/*.puml
```
