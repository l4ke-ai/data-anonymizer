# 📏 Оценка качества обезличивания

Воспроизводимый локальный замер того, насколько хорошо из русского текста удаляются персональные данные.
Код лежит рядом с `anonymizer/` и его не меняет: кандидаты вызывают существующие детекторы и
`anonymizer.spans.Span` напрямую.

![Схема замера](../doc/diagrams/eval.svg)

📊 Результаты: [`reports/report.md`](../reports/report.md) (сгенерированные таблицы и примеры утечек)
и [`reports/conclusions.md`](../reports/conclusions.md) (наблюдения и решения).
[`manifest.json`](../reports/manifest.json) содержит SHA кода, версии, параметры,
отпечатки загруженных наборов и состояние прогона, включая отсутствующие наборы и неполный кэш.

## 🚀 Запуск

```sh
uv pip install --python .venv/bin/python --index-strategy unsafe-best-match -r requirements-eval.txt
make eval
```

`requirements-eval.txt` добавляет Faker и `requirements-rubert.txt` (torch для CPU и transformers). Для `make check` и CI он
не нужен. Модель rubert (около 700 МБ) скачивается с Hugging Face при первом запуске.

`make eval` запускает `python -m eval` с путями к данным по умолчанию (см. ниже). Другие пути:
`make eval PII_BENCHMARK=/путь/test.csv NEREL=/путь/NEREL-v1.1/test`. Полный прогон на CPU
занимает около 20 минут, почти всё время уходит на rubert по pii_benchmark. Быстрый прогон на
части наборов и кандидатов:

```sh
.venv/bin/python -m eval --datasets synthetic hard --candidates pipeline regex --out /tmp/eval
```

## 🚦 Контроль регрессий

`eval/baseline.json` хранит метрики `pipeline` и `regex` на синтетике (200 документов, seed 2026)
и hard cases: `leak_rate`, `over_masking`, `recall_any`, `precision_any` и `leak_rate` по типу
эталона. Допуски: 0.005 для сводных метрик, 0.02 для типов. `tests/test_eval_gate.py` запускает
быстрый прогон (около 5 с) и падает при выходе за допуск, поэтому гейт работает в `make test` и
в CI без отдельного шага. Скорость в baseline не входит.

```sh
.venv/bin/python -m eval --datasets synthetic hard --candidates pipeline regex \
  --synthetic-count 200 --out /tmp/eval --check eval/baseline.json
```

После осознанного изменения качества baseline обновляют тем же запуском с
`--write-baseline eval/baseline.json` и коммитят вместе с причиной. Полный прогон
(800 документов) на self-hosted runner: workflow `Full quality eval`, только вручную.
Целевые ориентиры (leak rate < 1%, recall > 99%, precision > 95%) пока недостижимы: текущий
`pipeline` даёт leak rate 0.0 на synthetic и hard, но 0.0994 на pii_benchmark и 0.1289 на NEREL
(актуальные числа: `reports/summary.csv`). Baseline фиксирует
текущее состояние, а не цель, и не гарантирует анонимность.

## 🗂️ Данные

Наборы данных в репозиторий не коммитятся. В репозитории лежат только сгенерированные отчёты и
кэш ответов LLM на синтетике.

| Набор | Откуда | Путь по умолчанию |
| --- | --- | --- |
| `pii_benchmark` | `curl -LO https://huggingface.co/datasets/redmadrobot-rnd/pii_benchmark/resolve/main/test.csv` (MIT): 2841 текст, 21 тип ПДн | `~/data/pii_benchmark/test.csv` |
| `nerel` | `git clone --depth 1 https://github.com/nerel-ds/NEREL ~/data/nerel`, split test; берутся только PERSON, ORGANIZATION и типы мест | `~/data/nerel/NEREL-v1.1/test` |
| `runne` | `curl -LO` файлов `test.jsonl` и `test_with_answers.jsonl` из `public_data` репозитория [dialogue-evaluation/RuNNE](https://github.com/dialogue-evaluation/RuNNE) в `~/data/runne`; те же 93 текста, что и тест NEREL, конец спана включительный | `~/data/runne` |
| `collection3` | `curl -LO http://labinform.ru/pub/named_entities/collection3.zip`, распаковать в `~/data/collection3`; 1000 новостных документов, PER/ORG/LOC | `~/data/collection3/Collection3` |
| `factrueval` | `https://github.com/dialogue-evaluation/factRuEval-2016/archive/refs/heads/master.zip` (MIT), split `testset`: 132 текста; берутся имена людей, организаций и мест, без описаний и должностей | `~/data/factrueval/factRuEval-2016-master/testset` |
| `ru_pii_synthetic` | [Sanorian/ru-pii-synthetic](https://huggingface.co/datasets/Sanorian/ru-pii-synthetic) (MIT, без доступа по запросу): `synth_domain.json` и `synth_weak_v2.json`, 2223 документа. Скачать файлы `curl -L -o ~/data/hf/sanorian/<файл> https://huggingface.co/datasets/Sanorian/ru-pii-synthetic/resolve/main/<файл>`; флаг `--ru-pii-synthetic ~/data/hf/sanorian` | `~/data/hf/sanorian` |
| `pii_synthetic_ru` | [alrosait/pii-synthetic-ru](https://huggingface.co/datasets/alrosait/pii-synthetic-ru) (MIT): `synthetic_pii.jsonl`, 4500 текстов, из них 1026 без ПДн; флаг `--pii-synthetic-ru ~/data/hf/alrosait/synthetic_pii.jsonl` | `~/data/hf/alrosait/synthetic_pii.jsonl` |
| `synthetic` | `eval/synthetic.py`: Faker `ru_RU`, фиксированный seed 2026; 800 документов по 5 шаблонам (заявления, договоры, доверенности, переписка Telegram, анкеты) | генерируется |
| `military` | [ai-forever/solyanka](https://huggingface.co/datasets/ai-forever/solyanka), конфиг `9111_questions_qa` (MIT, ревизия `deeac621d4142d2754fa28f0eb58502b966383c3`): `curl -L -o ~/data/hf/solyanka/9111_questions_qa.parquet https://huggingface.co/datasets/ai-forever/solyanka/resolve/deeac621d4142d2754fa28f0eb58502b966383c3/9111_questions_qa/train-00000-of-00001.parquet` (~205 МБ); нужен `pyarrow` (`requirements-eval.txt`); флаг `--military ~/data/hf/solyanka/9111_questions_qa.parquet` | `~/data/hf/solyanka/9111_questions_qa.parquet` |
| `courts` | [kamjke/federal-general-courts-ru](https://huggingface.co/datasets/kamjke/federal-general-courts-ru) (MIT, ревизия `c15986385b65eb6c1dcf31fd3bafb02ded29888c`, доступ по принятию условий на HF, нужен `hf auth login`): `hf download kamjke/federal-general-courts-ru data/train.parquet --repo-type dataset --revision c15986385b65eb6c1dcf31fd3bafb02ded29888c --local-dir ~/data/hf/courts` (~665 МБ); флаг `--courts ~/data/hf/courts/data/train.parquet` | `~/data/hf/courts/data/train.parquet` |
| `clean_context` | 24 вручную составленных отрицательных фразы без ПДн; отдельная оценка ложной маскировки | встроен |
| `hard` | `eval/hard_cases.py`: 20 случаев из `doc/limitations.md`, а также ФИО, разорванное переносом строки, падежи ФИО и инициалы | генерируется |

DOCX с ПДн в колонтитулах и сноске собирается во временном файле. В отчёте считается, сколько
таких значений `DocxReader` теряет ещё до обезличивания: сейчас ни одного.

> [!IMPORTANT]
> Реальные документы клиентов в оценке не используются нигде. Для открытых наборов публикуются
только агрегированные метрики, без исходных фрагментов и примеров утечек.

## 🤖 Кандидаты

| Имя | Что это |
| --- | --- |
| `pipeline` | `NatashaDetector` + `RegexDetector` + `Ipv6Detector`, тот же набор, что в `build_redactor()` |
| `natasha` | только Natasha (абляция) |
| `regex` | только регулярные выражения (абляция) |
| `rubert-pii` | только `RubertDetector`: [`redmadrobot-rnd/rubert-base-pii-ner`](https://huggingface.co/redmadrobot-rnd/rubert-base-pii-ner), построчно на CPU |
| `pipeline+rubert` | `pipeline` + `RubertDetector`, тот же набор, что в `build_redactor(optional=("rubert",))` (флаг `--rubert`) |
| `claude-opus-5-5` | верхняя планка: ответы на промпт из `eval/candidates.py`, читаются из `eval/cache/claude-opus-5-5.jsonl` |

Метки кандидатов сопоставлены с метками эталона в одной таблице: `eval/labels.py`.

`rubert-pii` обучена на `pii_train` тех же авторов, поэтому `pii_benchmark` для неё in-domain.

Ответы Opus получены от Claude Opus 5.5 в интерактивной сессии, без API и без доступа к эталонной
разметке. Они покрывают 70 документов: первые 10 документов каждого
синтетического шаблона (seed 2026) и все 20 сложных случаев. Ключ кэша —
`sha256(модель + промпт + текст)`. Если поменять промпт, шаблоны или seed, у этих документов не
будет ответа, и они пропускаются, а не засчитываются. Планка оптимистична: синтетические шаблоны
писала та же модель. `check_allowed()` не даёт запустить внешнюю модель ни на чём, кроме
`synthetic` и `hard`.

## 🧮 Метрики

![Как считаются метрики](../doc/diagrams/metrics.svg)


- **leak_rate**: доля эталонных значений, оставшихся в обезличенном тексте. Проверяется наличие
  строки, а не смещения; регистр, пробелы и символы нулевой ширины нормализуются. Значение
  считается утёкшим, только если в выходе оно встречается чаще, чем в исходном тексте с
  вырезанной разметкой. Поэтому за номер дома «5» не штрафует посторонняя «5» в документе.
- **docs_with_leak**: доля документов хотя бы с одной утечкой.
- **recall / precision**: пересечение предсказанных и эталонных спанов. `_any` не смотрит на
  метки, `_label` требует совместимой метки по `eval/labels.py`.
- **over_masking**: доля замаскированных символов вне эталонных спанов.
- **docs_per_sec**: скорость обнаружения и замены на CPU в одном процессе. Для ответов из кэша не
  измеряется.

В `nerel` эталон размечает только имена, организации и места. Поэтому срабатывания регулярных
выражений на даты и номера там снижают precision и повышают over_masking, даже если для
обезличивания они верны.

Файлы в `reports/`:

- `summary.csv`: строка на пару кандидат × набор;
- `by_gold.csv`: утечки и полнота по типу эталона;
- `by_pred.csv`: точность по метке кандидата;
- `leaks.csv`: до 20 примеров утечек на пару;
- `docx.csv`: значения, потерянные из частей DOCX;
- `report.md`: те же таблицы в markdown.

## RuBERT в ансамбле

Полный прогон на SHA `cea7855` (RuBERT на RTX 3060, seed 2026; подробности в `reports/manifest.json`):

| Кандидат | Набор | leak_rate | over_masking | docs/s |
| --- | --- | --- | --- | --- |
| `pipeline` | synthetic | 0.0 | 0.3265 | 32.3 |
| `pipeline+rubert` | synthetic | 0.0 | 0.3293 | 12.5 |
| `pipeline` | pii_benchmark | 0.0994 | 0.3816 | 85.5 |
| `pipeline+rubert` | pii_benchmark | 0.0110 | 0.3584 | 46.6 |
| `pipeline` | collection3 | 0.0127 | 0.1332 | 11.6 |
| `pipeline+rubert` | collection3 | 0.0052 | 0.1372 | 7.0 |

Вывод: ансамбль снижает утечки на всех наборах почти без роста лишней маскировки, но замедляет
обработку (~2,6 раза на GPU, около 16 раз на CPU) и требует torch и модель около 700 МБ. Поэтому RuBERT
остаётся включаемым флагом `--rubert`, по умолчанию выключен; для конфиденциальных данных его рекомендуется
включать. Полные таблицы и выводы: `reports/report.md`, `reports/conclusions.md`.

Видеокарта: `ANONYMIZER_RUBERT_DEVICE=cuda` (нужен torch с CUDA, см. README). Замер на RTX 3060, строка из 1 тыс. символов:
0.027 с против 0.181 с на CPU, то же число найденных фрагментов.
Окружение везде через `uv`: `uv pip install --python .venv/bin/python ...`.


## Наборы Sanorian и alrosait

Запуск (RuBERT на видеокарте: `ANONYMIZER_RUBERT_DEVICE=cuda`):

```bash
python -m eval --datasets ru_pii_synthetic pii_synthetic_ru \
  --ru-pii-synthetic ~/data/hf/sanorian --pii-synthetic-ru ~/data/hf/alrosait/synthetic_pii.jsonl \
  --candidates pipeline natasha regex rubert-pii pipeline+rubert
```

Кандидат `claude-opus-5-5` на этих наборах не запускается: внешние данные в LLM не отправляются.

| Кандидат | Набор | leak | over_masking | precision_any | docs/s |
| --- | --- | --- | --- | --- | --- |
| pipeline | ru_pii_synthetic | 0.031 | 0.155 | 0.866 | 183 |
| pipeline+rubert | ru_pii_synthetic | 0.0033 | 0.148 | 0.910 | 66 |
| rubert-pii | ru_pii_synthetic | 0.054 | 0.015 | 0.980 | 141 |
| natasha | ru_pii_synthetic | 0.817 | 0.594 | 0.484 | 166 |
| regex | ru_pii_synthetic | 0.137 | 0.020 | 0.988 | 7001 |
| pipeline | pii_synthetic_ru | 0.037 | 0.596 | 0.722 | 116 |
| pipeline+rubert | pii_synthetic_ru | 0.0011 | 0.584 | 0.804 | 49 |
| rubert-pii | pii_synthetic_ru | 0.0013 | 0.123 | 0.890 | 114 |
| natasha | pii_synthetic_ru | 0.186 | 0.351 | 0.627 | 120 |
| regex | pii_synthetic_ru | 0.593 | 0.721 | 0.852 | 3130 |

Утечки `pipeline` по типам. Sanorian: DOC_NUMBER 0.073 (971 сущность), PASSPORT 0.028 (934),
ORGANIZATION 0.050 (121); остальные типы 0. С RuBERT: DOC_NUMBER 0.001, PASSPORT 0.004,
ORGANIZATION 0.050. alrosait: ADDRESS 0.053 (2551), PERSON 0.022 (2746); с RuBERT 0.002 и 0.0004.

**Как читать.** Разметка в обоих наборах частичная, поэтому:
- `leak` и recall относятся только к размеченным сущностям;
- `over_masking` и precision показывают лишь долю масок вне разметки. В alrosait размечены
  только NAME и ADDRESS, поэтому телефоны, e-mail и прочее считаются «лишней» маскировкой
  (over_masking 0.58–0.72 отражает это, а не ошибки);
- в Sanorian исходного текста нет: текст собирается из токенов эвристикой (`join_tokens`),
  пробелы вокруг знаков могут отличаться от оригинала;
- слабая разметка `synth_weak_v2` иногда включает в «номер документа» соседние слова;
- «group code» (номер учебной группы) не считается ПДн и пропущен: 192 сущности;
- в alrosait смещения не заданы, ищутся подстрокой после предыдущей сущности; не найдены
  20 сущностей, они пропущены.


## Независимые диалоги ДСО

```sh
.venv/bin/python -m eval.dialogues --out reports
```

Это 12 вымышленных русскоязычных диалогов, отдельно от Faker: Telegram JSON с авторами,
пересланными и форматированными сообщениями → настоящий CLI → TXT. Проверяются утечки
по фактическому TXT, полное/частичное покрытие, сохранение порядка/ролей, отсутствие
метаданных, ошибочные маски в чистых сообщениях и диалогах. Разделённые между сообщениями
идентификаторы остаются диагностическими случаями; косвенные признаки не размечены.
Отчёт: `reports/dialogues.md`. Реальные исходники не загружаются и не отправляются.

## Воспроизводимость полного прогона

`make eval` включает все доступные наборы, включая Sanorian и alrosait (пути
`RU_PII_SYNTHETIC` и `PII_SYNTHETIC_RU`). Отсутствующие/пустые наборы перечисляются
в manifest, прерванный прогон помечает незавершённые наборы. Перед публикацией проверяйте
`pending_datasets` и `missing_datasets`. SHA-256 считается от текста, идентификаторов
и использованной эталонной разметки каждого загруженного набора в порядке оценки.
`--reuse-detectors` запоминает находки каждого детектора по исходному тексту между
абляциями; docs/s оценивается по сумме реально измеренных времён детекторов (без ускорения
от повторного использования находок) и времени маскирования.

Для отрицательных наборов с нулём gold recall и leak_rate формально равны 0;
используйте `clean_docs_modified` и `clean_chars_masked`. Эти метрики интерпретируются
только при полной разметке; неполные внешние разметки могут ошибочно относить ПДн
к чистому тексту. NEREL и RuNNE имеют пересечение (93 текста), не складывайте их
в независимый суммарный показатель. Sanorian/alrosait размечены частично.

Для закрепления ревизии RuBERT задайте `ANONYMIZER_RUBERT_REVISION=<commit SHA>`;
для измерения без сети после скачивания модели — `HF_HUB_OFFLINE=1`.

## Военная выборка (#52)

Реальные вопросы и ответы 9111 по призыву, мобилизации, отсрочкам и военным документам
плюс **вымышленные** вставки ПДн (ФИО, дата рождения, адрес, телефон, e-mail, паспорт, военный билет).
Эталон — только вставки; ПДн, уже присутствующие в исходном тексте, не размечены, поэтому
`over_masking` и precision здесь завышены/занижены и не показывают реальную точность,
а `leak_rate` и recall относятся лишь к вставленным значениям.

Отбор (`eval/military.py`, seed 2026): регулярное выражение по теме (призыв, мобилизация,
военкомат, военный билет, отсрочка, срочная служба, контракт с Минобороны…) в вопросе или ответе;
повторы вопросов отбрасываются; длина 80–2000 символов у вопроса и ответа; перемешивание с seed;
первые 400 пар; чётные документы берут вопрос, нечётные ответ. Идентификаторы записей
не сохраняются (`military-0000`…), тексты и примеры утечек в отчёты не попадают
(`leaks.csv` для этого набора пуст). Счётчики отбора и SHA-256 parquet-файла пишутся в
`manifest.json` (`selections`). Запуск: `make eval` или `python -m eval --military <файл> --datasets military`.

Первый прогон (main `e8702d7`, RuBERT на CUDA, 400 документов, 2492 вставленных значения;
всего 298 608 пар, тематических 8707, повторов 110, неподходящей длины 225):

| Кандидат | leak_rate | docs_with_leak | recall_full | docs/s |
| --- | ---: | ---: | ---: | ---: |
| `pipeline` | 0.0024 | 0.0075 | 0.9563 | 27.0 |
| `pipeline+rubert` | 0.0 | 0.0 | 0.9587 | 17.2 |
| `rubert-pii` | 0.0983 | 0.4975 | 0.7921 | 47.2 |
| `regex` | 0.0835 | 0.2525 | 0.8748 | 690.5 |
| `natasha` | 0.425 | 1.0 | 0.5048 | 28.2 |

Пропуски `pipeline` — только имя и фамилия (по 0.75% вставок). Вставки шаблонные, поэтому
результат оптимистичнее, чем на живых обращениях.

## Судебные решения (#53)

Реальные решения федеральных судов общей юрисдикции плюс **вымышленные** вставки
(подсудимый с адресом и датой рождения, номер дела с паспортом и военным билетом,
свидетель с телефоном и e-mail, защитник с ИНН и СНИЛС). Эталон — только вставки, как в `military`:
`leak_rate` и recall относятся к вставкам, `over_masking` и precision не показывают реальную точность.
**В исходных решениях встречаются настоящие ФИО** (инициалы в большинстве текстов, полные ФИО примерно в
половине): не отправлять их внешним сервисам, не публиковать, не коммитить.

Военных судов в корпусе нет (поле `court_name`), поэтому отбор по статье УК РФ (328, 332–339) или
по ключевым словам в тексте (`eval/courts.py`, seed 2026): повторы по началу текста отбрасываются, текст
обрезается до 8000 символов по границе слова, берутся 300 решений. Счётчики отбора и SHA-256 файла — в
`manifest.json` (`selections`). Идентификаторы записей и номера дел не сохраняются (`court-0000`…),
`leaks.csv` для набора пуст. Запуск: `make eval` или `python -m eval --courts <файл> --datasets courts`.

Первый прогон (RuBERT на CUDA; 38 733 решения, тематических 1705, повторов 2, взято 300; 1533 вставленных значения):

| Кандидат | leak_rate | docs_with_leak | recall_full | docs/s |
| --- | ---: | ---: | ---: | ---: |
| `pipeline` | 0.0026 | 0.0133 | 0.9615 | 2.8 |
| `pipeline+rubert` | 0.0026 | 0.0133 | 0.9615 | 2.1 |
| `rubert-pii` | 0.1435 | 0.7133 | 0.7410 | 7.4 |
| `regex` | 0.1142 | 0.2967 | 0.8480 | 31.9 |
| `natasha` | 0.4781 | 1.0 | 0.4560 | 3.1 |

По типам у `pipeline` пропущено 1,25% имён (240 вставок) и 1,8% номеров квартир (55); номера дел, паспорта,
военные билеты, ИНН, СНИЛС, телефоны, e-mail и адреса вставок найдены полностью. RuBERT здесь ничего не
добавляет. Вставки шаблонные, а текст решений в этой проверке не размечен, поэтому реальные оставшиеся
в решениях ПДн не оцениваются.
