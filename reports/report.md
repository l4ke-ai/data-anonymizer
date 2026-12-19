# Оценка обезличивания — промежуточный прогон

Сгенерировано `python -m eval`. Выводы: `reports/conclusions.md`.

SHA проверяемого кода: `d9f01fe4f71a438c127bd1108c9f77d50351026c`. Начало (UTC): 2026-12-19T12:51:37.045501+00:00.
Синтетика: seed 2026, документов 800, опорная дата 2026-12-01.
Полные параметры, версии и отпечатки загруженных наборов: `manifest.json`.
Полный прогон всех наборов: [GitHub Actions](https://github.com/l4ke-ai/data-anonymizer/actions/runs/50490152518). Примеры утечек приводятся только для synthetic/hard; по внешним наборам — агрегаты.
Пропущенные наборы: [].
Незавершённые наборы: ['collection3', 'factrueval', 'nerel', 'pii_benchmark', 'ru_pii_synthetic', 'pii_synthetic_ru'].
Скорость — сумма измеренного времени детекторов и маскирования, без выигрыша от повторного использования находок.

Покрытие кэша неполное (документов оценено): claude-opus-5-5/synthetic: 0 из 800; claude-opus-5-5/hard: 20 из 30.

## Сводка

| candidate | dataset | docs | gold | leak_rate | docs_with_leak | recall_any | recall_full | partially_masked | recall_label | precision_any | precision_label | over_masking | clean_docs | clean_docs_modified | clean_chars_masked | docs_per_sec | coverage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pipeline | synthetic | 800 | 13554 | 0.0 | 0.0 | 1.0 | 0.9996 | 0.0004 | 1.0 | 0.8984 | 0.7907 | 0.3265 | 0 | 0.0 | 0.0 | 38.1 | 1.0 |
| natasha | synthetic | 800 | 13554 | 0.4433 | 1.0 | 0.5566 | 0.5238 | 0.0328 | 0.5276 | 0.8855 | 0.8137 | 0.1297 | 0 | 0.0 | 0.0 | 39.8 | 1.0 |
| regex | synthetic | 800 | 13554 | 0.0027 | 0.0387 | 0.9973 | 0.9969 | 0.0004 | 0.9967 | 0.9033 | 0.7818 | 0.3068 | 0 | 0.0 | 0.0 | 878.2 | 1.0 |
| pipeline+rubert | synthetic | 800 | 13554 | 0.0 | 0.0 | 1.0 | 0.9996 | 0.0004 | 1.0 | 0.9319 | 0.8568 | 0.3293 | 0 | 0.0 | 0.0 | 2.3 | 1.0 |
| rubert-pii | synthetic | 800 | 13554 | 0.1163 | 0.9463 | 0.8465 | 0.8246 | 0.0219 | 0.8371 | 0.9971 | 0.9855 | 0.0557 | 0 | 0.0 | 0.0 | 2.4 | 1.0 |
| pipeline | hard | 30 | 48 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 0.9608 | 0.8824 | 0.189 | 0 | 0.0 | 0.0 | 228.1 | 1.0 |
| natasha | hard | 30 | 48 | 0.5 | 0.6 | 0.5 | 0.5 | 0.0 | 0.5 | 0.9444 | 0.9444 | 0.0875 | 0 | 0.0 | 0.0 | 237.3 | 1.0 |
| regex | hard | 30 | 48 | 0.3542 | 0.3333 | 0.6458 | 0.6458 | 0.0 | 0.6458 | 0.9697 | 0.8485 | 0.2159 | 0 | 0.0 | 0.0 | 6075.8 | 1.0 |
| pipeline+rubert | hard | 30 | 48 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 0.9688 | 0.875 | 0.1922 | 0 | 0.0 | 0.0 | 15.1 | 1.0 |
| rubert-pii | hard | 30 | 48 | 0.0833 | 0.1 | 0.8958 | 0.7708 | 0.125 | 0.8333 | 0.9778 | 0.8667 | 0.0767 | 0 | 0.0 | 0.0 | 16.2 | 1.0 |
| claude-opus-5-5 | hard | 20 | 30 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 0.9394 | 0.9091 | 0.0144 | 0 | 0.0 | 0.0 | n/a | 0.6667 |
| pipeline | clean_context | 24 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 24 | 0.0833 | 0.0358 | 338.8 | 1.0 |
| natasha | clean_context | 24 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 24 | 0.0833 | 0.0358 | 354.7 | 1.0 |
| regex | clean_context | 24 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 24 | 0.0 | 0.0 | 7694.4 | 1.0 |
| pipeline+rubert | clean_context | 24 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 24 | 0.0833 | 0.0358 | 19.9 | 1.0 |
| rubert-pii | clean_context | 24 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 24 | 0.0 | 0.0 | 21.2 | 1.0 |
| pipeline | runne | 93 | 2197 | 0.0437 | 0.4731 | 0.9568 | 0.9135 | 0.0432 | 0.9172 | 0.8007 | 0.772 | 0.2868 | 0 | 0.0 | 0.0 | 16.3 | 1.0 |
| natasha | runne | 93 | 2197 | 0.0442 | 0.4839 | 0.9563 | 0.9122 | 0.0442 | 0.9158 | 0.8096 | 0.7892 | 0.2544 | 0 | 0.0 | 0.0 | 17.9 | 1.0 |
| regex | runne | 93 | 2197 | 0.965 | 1.0 | 0.0346 | 0.0241 | 0.0105 | 0.0218 | 0.6513 | 0.4821 | 0.5976 | 0 | 0.0 | 0.0 | 188.2 | 1.0 |
| pipeline+rubert | runne | 93 | 2197 | 0.0341 | 0.4194 | 0.9663 | 0.9222 | 0.0442 | 0.9372 | 0.8685 | 0.8474 | 0.2917 | 0 | 0.0 | 0.0 | 1.2 | 1.0 |
| rubert-pii | runne | 93 | 2197 | 0.2763 | 0.957 | 0.7242 | 0.396 | 0.3282 | 0.6777 | 0.9747 | 0.9657 | 0.0624 | 0 | 0.0 | 0.0 | 1.3 | 1.0 |

## Доля утечек по типу эталона

| dataset | gold_label | pipeline | natasha | regex | rubert-pii | pipeline+rubert | claude-opus-5-5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hard | APARTMENT | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | — |
| hard | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | EMAIL | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | FIRST_NAME | 0.0 | 0.0909 | 0.7273 | 0.0909 | 0.0 | 0.0 |
| hard | HOUSE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | INN | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | LAST_NAME | 0.0 | 0.0909 | 0.7273 | 0.0 | 0.0 | 0.0 |
| hard | MIDDLE_NAME | 0.0 | 0.0 | 0.3333 | 0.6667 | 0.0 | 0.0 |
| hard | PASSPORT | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | PHONE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | SNILS | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.0 |
| hard | STREET | 0.0 | 0.8 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | URL | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | — |
| runne | CITY | 0.015 | 0.015 | 0.925 | 0.105 | 0.005 | — |
| runne | COUNTRY | 0.0094 | 0.0094 | 0.9875 | 0.047 | 0.0094 | — |
| runne | DISTRICT | 0.0 | 0.0 | 1.0 | 0.0 | 0.0 | — |
| runne | LOCATION | 0.1538 | 0.1538 | 1.0 | 0.8462 | 0.1282 | — |
| runne | ORGANIZATION | 0.0681 | 0.0681 | 0.991 | 0.8172 | 0.0681 | — |
| runne | PERSON | 0.0479 | 0.0489 | 0.949 | 0.0843 | 0.0291 | — |
| runne | STATE_OR_PROVINCE | 0.0 | 0.0 | 0.9596 | 0.0101 | 0.0 | — |
| synthetic | APARTMENT | 0.0 | 1.0 | 0.0 | 0.0018 | 0.0 | — |
| synthetic | CITY | 0.0 | 0.2072 | 0.0046 | 0.0212 | 0.0 | — |
| synthetic | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.1075 | 0.0 | — |
| synthetic | DATE_OF_BIRTH | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 | — |
| synthetic | EMAIL | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | — |
| synthetic | FIRST_NAME | 0.0 | 0.0268 | 0.0008 | 0.0117 | 0.0 | — |
| synthetic | HOUSE | 0.0 | 1.0 | 0.0 | 0.0013 | 0.0 | — |
| synthetic | INN | 0.0 | 1.0 | 0.0 | 0.7688 | 0.0 | — |
| synthetic | LAST_NAME | 0.0 | 0.0267 | 0.0009 | 0.0 | 0.0 | — |
| synthetic | MIDDLE_NAME | 0.0 | 0.0109 | 0.0013 | 0.2726 | 0.0 | — |
| synthetic | OMS | 0.0 | 1.0 | 0.0 | 0.35 | 0.0 | — |
| synthetic | PASSPORT | 0.0 | 1.0 | 0.0 | 0.3695 | 0.0 | — |
| synthetic | PHONE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | — |
| synthetic | REGION | 0.0 | 0.0132 | 0.1096 | 0.0 | 0.0 | — |
| synthetic | SNILS | 0.0 | 1.0 | 0.0 | 0.4875 | 0.0 | — |
| synthetic | STREET | 0.0 | 0.658 | 0.0 | 0.0 | 0.0 | — |
| synthetic | TELEGRAM | 0.0 | 1.0 | 0.0 | 0.0323 | 0.0 | — |

## DOCX: значения ПДн, которых нет в тексте после чтения

| part | lost_values |
| --- | --- |
| header | 0 |
| footer | 0 |
| footnote | 0 |

## Примеры утечек

### natasha / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | synthetic | synthetic-statement-0000 | HOUSE | 8/4 | о адресу: г. Кизилюрт, пер. Фадеева, д. «8/4» тел. +7 911 417 0753 ЗАЯВЛЕНИЕ Прошу |
| natasha | synthetic | synthetic-statement-0000 | PHONE | +7 911 417 0753 | г. Кизилюрт, пер. Фадеева, д. 8/4 тел. «+7 911 417 0753» ЗАЯВЛЕНИЕ Прошу выдать мне справку о |
| natasha | synthetic | synthetic-statement-0000 | PASSPORT | 4556 815188 | выдать мне справку о членстве. Паспорт «4556 815188», выдан 19.05.2023. Ответ прошу направит |
| natasha | synthetic | synthetic-statement-0000 | EMAIL | vjacheslav2019@rambler.ru | 05.2023. Ответ прошу направить на почту «vjacheslav2019@rambler.ru». Документы передаю через Соломона Борис |
| natasha | synthetic | synthetic-statement-0000 | PHONE | 84055761698 | едаю через Соломона Бориславовича (тел. «84055761698»). 29.05.2024 ________ / Л.С. Ковале |

### regex / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | synthetic | synthetic-power_of_attorney-0007 | CITY | Камень-на-Оби | ДОВЕРЕННОСТЬ «Камень-на-Оби», 20.09.2024 Я, Комиссаров Панкратий Жо |
| regex | synthetic | synthetic-form-0009 | REGION | Алтайский край | рождения: 05.10.1976 Место жительства: «Алтайский край», г. Палана, пр. Авиационный, д. 712 Тел |
| regex | synthetic | synthetic-telegram-0023 | REGION | Приморский край | т Сысоев: Паспорт 6709 409858, прописка «Приморский край», г. Кингисепп, бул. Февральский, д. 6, |
| regex | synthetic | synthetic-form-0039 | REGION | Забайкальский край | рождения: 23.03.1956 Место жительства: «Забайкальский край», г. Пушкинские Горы, наб. Осипенко, д. |
| regex | synthetic | synthetic-power_of_attorney-0107 | CITY | Гремячинск (Перм.) | ДОВЕРЕННОСТЬ «Гремячинск (Перм.)», 01.07.2024 Я, Турова Ангелина Никифор |

### rubert-pii / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | synthetic | synthetic-statement-0000 | MIDDLE_NAME | С. | 055761698). 29.05.2024 ________ / Л.«С.» Ковалева |
| rubert-pii | synthetic | synthetic-contract-0001 | INN | 836573224669 | д. 9, кв. 57. Реквизиты Заказчика: ИНН «836573224669», e-mail oleg1994@hotmail.com, тел. +700 |
| rubert-pii | synthetic | synthetic-contract-0001 | MIDDLE_NAME | Ю. | 0029787534 Заказчик ________ Андреев П.«Ю.» |
| rubert-pii | synthetic | synthetic-power_of_attorney-0002 | DATE_OF_BIRTH | 26.04.1942 | 7.03.2025 Я, Шубина Пелагея Рубеновна, «26.04.1942» года рождения, паспорт 5717 847267, зар |
| rubert-pii | synthetic | synthetic-power_of_attorney-0002 | PASSPORT | 5717 847267 | овна, 26.04.1942 года рождения, паспорт «5717 847267», зарегистрированный по адресу: г. Богуч |

### natasha / hard

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | hard | hard-passport-lowercase | PASSPORT | ab1234567 | Паспорт «ab1234567» выдан в 2019 году. |
| natasha | hard | hard-phone-slashes | PHONE | 8/900/123/45/67 | Звоните: «8/900/123/45/67» после обеда. |
| natasha | hard | hard-email-at-obfuscated | EMAIL | petrov.test (at) example.com | Пишите на «petrov.test (at) example.com». |
| natasha | hard | hard-email-at-brackets | EMAIL | petrov.test[at]example[dot]com | Почта «petrov.test[at]example[dot]com» |
| natasha | hard | hard-phone-zero-width | PHONE | +7​900​123​45​67 | Тел. «+7​900​123​45​67» |

### regex / hard

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | hard | hard-name-line-break | FIRST_NAME | Иван | Заявитель «Иван» Петров просит... |
| regex | hard | hard-name-line-break | LAST_NAME | Петров | Заявитель Иван «Петров» просит... |
| regex | hard | hard-name-hyphen-break | LAST_NAME | Петро-
вский | Ответственный: «Петро- вский» А. В. |
| regex | hard | hard-name-genitive | LAST_NAME | Смирновой | От «Смирновой» Анны |
| regex | hard | hard-name-genitive | FIRST_NAME | Анны | От Смирновой «Анны» |

### rubert-pii / hard

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | hard | hard-initials-after | MIDDLE_NAME | П. | Подписал Соколов И.«П.» |
| rubert-pii | hard | hard-initials-before | FIRST_NAME | И. | «И.» П. Соколов против. |
| rubert-pii | hard | hard-initials-before | MIDDLE_NAME | П. | И. «П.» Соколов против. |
| rubert-pii | hard | hard-snils-no-separators | SNILS | 12345678901 | снилс «12345678901» |
