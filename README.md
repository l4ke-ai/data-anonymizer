<div align="center">

# 🕶️ Обезличивание данных

**Убирает персональные данные из документов и переписок перед тем, как их кому-то передать.**
Работает на вашем компьютере, документы никуда не отправляются.

[![Tests](https://github.com/l4ke-ai/data-anonymizer/actions/workflows/tests.yml/badge.svg)](https://github.com/l4ke-ai/data-anonymizer/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-3776AB?logo=python&logoColor=white) ![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black) ![mypy](https://img.shields.io/badge/types-mypy%20strict-2A6DB2) ![Offline](https://img.shields.io/badge/%D1%80%D0%B0%D0%B1%D0%BE%D1%82%D0%B0%D0%B5%D1%82-%D0%BE%D1%84%D0%BB%D0%B0%D0%B9%D0%BD-16A34A)

</div>

| Исходный текст | Результат |
| --- | --- |
| Иван Иванович Иванов обратился за помощью. | `[PER]` обратился за помощью. |
| Моя почта: test@example.invalid | Моя почта: `[EMAIL]` |
| Живу на ул. Ленина, д. 5, кв. 12 | Живу на `[ADDRESS]` |
| Паспорт серии 12 34 № 567890 | Паспорт `[DOCUMENT]` № `[ID]` |

## 🚀 Быстрый старт

### 1. Установите

Нужен [Python](https://www.python.org/downloads/) 3.10–3.12. Скачайте репозиторий (**Code → Download ZIP**), распакуйте и откройте терминал в этой папке.

<table>
<tr><th>Windows (PowerShell)</th><th>Linux / macOS</th></tr>
<tr><td>

```powershell
py -m pip install -r requirements.txt
```

</td><td>

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

</td></tr>
</table>

> [!NOTE]
> Интернет нужен только для установки. Документы обрабатываются без сети.

### 2. Положите файлы в `input`

| Формат | Что читается |
| --- | --- |
| 📄 TXT, MD | весь текст |
| 📝 DOCX | абзацы, таблицы, колонтитулы и сноски |
| 📊 CSV | все ячейки; столбцы вроде «ФИО», «телефон» скрываются целиком |
| 🧾 JSON, JSONL | все значения; поля вроде `name`, `phone`, `id` скрываются целиком |
| 💬 Telegram | экспорт одного чата в JSON |

PDF, картинки, аудио и вложения не обрабатываются.

> [!TIP]
> **Telegram:** в настольном приложении откройте чат → «Экспорт истории чата» → формат JSON, без вложений. Положите `result.json` в `input`.

### 3. Запустите

```bash
python anonymize.py input output     # Windows: py anonymize.py input output
```

В `output` появятся файлы `document_00001.txt`, `document_00002.txt` и так далее. Исходные файлы не меняются. Папка `output` должна не существовать: для повторного запуска укажите новую, например `output_2`.

> [!TIP]
> **Меньше пропусков ценой скорости:** флаг `--rubert` добавляет нейросеть [rubert-base-pii-ner](https://huggingface.co/redmadrobot-rnd/rubert-base-pii-ner). Она находит имена строчными и латиницей, адреса и номера документов, которые пропускают правила. Работает в 10–20 раз медленнее и требует около 1 ГБ на torch:
>
> ```bash
> uv pip install -r requirements-rubert.txt
> python anonymize.py --rubert input output
> ```
>
> На видеокарте NVIDIA: `uv pip install --reinstall-package torch torch --index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://pypi.org/simple`, затем `ANONYMIZER_RUBERT_DEVICE=cuda python anonymize.py --rubert input output`. По умолчанию модель работает на процессоре.
>
> Модель скачивается с Hugging Face при первом запуске, дальше работает без сети. Тексты никуда не отправляются.

### 4. Проверьте и передайте

> [!WARNING]
> **Перед передачей прочитайте каждый файл в `output` сами.** Программа пропускает часть форматов (см. [ограничения](doc/limitations.md)) и не видит косвенных признаков: редких событий, должностей, сочетаний деталей. Не передавайте папку `input` и не загружайте исходные документы в GitHub.

## 🔍 Как это работает

![Схема обработки](doc/diagrams/pipeline.svg)

- **ФИО, места, организации** находит модель [Natasha](https://github.com/natasha/natasha).
- **Телефоны, почту, документы, адреса, ИНН, СНИЛС, карты, даты рождения** находят регулярные выражения ([`patterns.py`](anonymizer/detectors/patterns.py)).
- Перед работой программа проверяет себя на тестовой строке. Если что-то не скрылось, она останавливается и ничего не записывает.

<details>
<summary><b>Какие бывают метки</b></summary>

| Метка | Что скрыто | Кто нашёл |
| --- | --- | --- |
| `[PER]` `[LOC]` `[ORG]` | человек, место, организация | Natasha |
| `[PHONE]` `[EMAIL]` `[URL]` `[TELEGRAM]` | контакты | регулярные выражения |
| `[ADDRESS]` | адрес от «ул.», «пр.», «по адресу:» до конца строки или «;» | регулярные выражения |
| `[DOCUMENT]` | серия и номер документа | регулярные выражения |
| `[ID]` | длинный номер: ИНН, СНИЛС, карта, номер паспорта; номер словами от шести числительных подряд | регулярные выражения |
| `[DATE]` `[DOB]` | дата, дата рождения | регулярные выражения |
| `[NAME]` | значение после «ФИО:», «Фамилия:» | регулярные выражения |
| `[CASE]` | номер дела или договора | регулярные выражения |
| `[IP]` `[IBAN]` `[USER_ID]` | IP-адрес, счёт, ID пользователя | регулярные выражения |
| `[PII]` | разные детекторы нашли одно место, или поле скрыто целиком | — |

</details>

## 💬 Переписка Telegram

Имена участников заменяются на «Участник 1», «Участник 2». Название чата, даты и ID в результат не попадают, порядок сообщений сохраняется.

<details>
<summary><b>Пример: экспорт чата и результат</b></summary>

**Вход — `input/result.json`:**

```json
{
  "name": "Анна Петрова",
  "type": "personal_chat",
  "id": 999999999,
  "messages": [
    {"id": 1, "type": "message", "date": "2026-12-01T10:00:00",
     "from": "Анна Петрова", "from_id": "user123456789",
     "text": "Здравствуйте! Меня зовут Анна Петрова, почта test@example.invalid"},
    {"id": 2, "type": "message", "date": "2026-12-01T10:05:00",
     "from": "Консультант", "from_id": "user987654321",
     "text": "Здравствуйте! Уточните обстоятельства."}
  ]
}
```

**Результат — `output/document_00001.txt`:**

```text
Участник 1: Здравствуйте! Меня зовут [PER], почта [EMAIL]

Участник 2: Здравствуйте! Уточните обстоятельства.
```

</details>

Ещё 10 примеров: [doc/telegram-examples.md](doc/telegram-examples.md). Все имена и переписки в примерах вымышлены.

## 📊 Качество

Замер на 3,7 тыс. русских текстов: синтетика, сложные случаи и два открытых набора. Подробности в [reports/conclusions.md](reports/conclusions.md).

| Набор | Пропущено значений |
| --- | --- |
| синтетические документы (800) | 🟢 2,2 % |
| открытый набор pii_benchmark (2841) | 🟡 14,8 % |

## 🛠️ Для разработчиков

```bash
make venv    # .venv с рабочими и dev-зависимостями
make check   # ruff, mypy --strict, тесты с покрытием
make eval    # замер качества (нужен requirements-eval.txt)
```

| Документ | О чём |
| --- | --- |
| 🏗️ [Архитектура](doc/architecture.md) | модули, контракты, поток данных |
| 🧑‍💻 [Разработка](doc/development.md) | проверки, CI, как добавить формат или правило |
| ⚠️ [Ограничения](doc/limitations.md) | что программа пропускает |
| 📏 [Оценка качества](eval/README.md) | наборы, метрики, запуск замера |

Тесты используют только синтетические данные. [CI](https://github.com/l4ke-ai/data-anonymizer/actions) работает на собственных runner'ах ARM64 и X64.
