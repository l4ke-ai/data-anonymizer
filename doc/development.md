# Разработка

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
| `make test` | pytest с покрытием ветвей, порог 90% |
| `make audit` | `pip-audit` по рабочим зависимостям |
| `make check` | lint, types, test |

`REQUIRE_NER=1 make test` делает отсутствие Natasha ошибкой, а не пропуском теста.

`make audit` требует сети и в `check` не входит.

## CI

`.github/workflows/tests.yml` запускается при push в `main` и вручную на self-hosted runner'ах ARM64 и X64. Шаги: установка, `pip check`, ruff, mypy, pytest, pip-audit.

Не добавляйте триггер `pull_request` без изоляции: репозиторий публичный, а чужой код исполнялся бы на ваших машинах.

## Новый формат

1. Создайте в `anonymizer/readers/` класс с `suffixes` и `read(path, redact)`.
2. Добавьте его в `default_registry`.
3. Пропустите через `redact` всё извлечённое содержимое и напишите тест, что секрет не попал в результат.

## Новое правило

Добавьте пару `(метка, выражение)` в `anonymizer/detectors/patterns.py` и два теста: значение скрывается, нейтральный текст не меняется.

## Новый детектор

Реализуйте `detect(text) -> Iterable[Span]` и подключите в `build_redactor`. Пересечения объединятся автоматически.
