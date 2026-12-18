# Оценка обезличивания

Сгенерировано `python -m eval`. Выводы: `reports/conclusions.md`.

## Сводка

| candidate | dataset | docs | gold | leak_rate | docs_with_leak | recall_any | recall_label | precision_any | precision_label | over_masking | docs_per_sec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pipeline | synthetic | 800 | 13554 | 0.0215 | 0.22 | 0.9782 | 0.9675 | 0.7565 | 0.6375 | 0.3525 | 23.6 |
| natasha | synthetic | 800 | 13554 | 0.4495 | 1.0 | 0.5504 | 0.5274 | 0.7672 | 0.7186 | 0.2129 | 21.3 |
| regex | synthetic | 800 | 13554 | 0.4093 | 1.0 | 0.5503 | 0.5149 | 0.7503 | 0.5907 | 0.3927 | 2527.0 |
| pipeline+rubert | synthetic | 800 | 13554 | 0.0006 | 0.01 | 0.9992 | 0.9987 | 0.8464 | 0.7675 | 0.3512 | 2.0 |
| rubert-pii | synthetic | 800 | 13554 | 0.1163 | 0.945 | 0.8465 | 0.8372 | 0.9971 | 0.9855 | 0.0557 | 3.2 |
| claude-opus-5-5 | synthetic | 50 | 854 | 0.0 | 0.0 | 1.0 | 1.0 | 0.9775 | 0.8875 | 0.0038 | n/a |
| pipeline | hard | 20 | 30 | 0.2667 | 0.3 | 0.7333 | 0.7333 | 0.9167 | 0.8333 | 0.1485 | 352.7 |
| natasha | hard | 20 | 30 | 0.5 | 0.6 | 0.5 | 0.5 | 0.9167 | 0.9167 | 0.1047 | 788.1 |
| regex | hard | 20 | 30 | 0.7333 | 0.7 | 0.2333 | 0.2333 | 0.9167 | 0.75 | 0.181 | 19000.0 |
| pipeline+rubert | hard | 20 | 30 | 0.0 | 0.0 | 1.0 | 0.9333 | 0.9412 | 0.8431 | 0.1399 | 13.6 |
| rubert-pii | hard | 20 | 30 | 0.1333 | 0.15 | 0.8333 | 0.7667 | 0.963 | 0.8519 | 0.0568 | 21.3 |
| claude-opus-5-5 | hard | 20 | 30 | 0.0 | 0.0 | 1.0 | 1.0 | 0.9394 | 0.9091 | 0.0144 | n/a |
| pipeline | pii_benchmark | 2841 | 5614 | 0.1482 | 0.1806 | 0.8518 | 0.8124 | 0.7552 | 0.6356 | 0.3121 | 63.5 |
| natasha | pii_benchmark | 2841 | 5614 | 0.645 | 0.7367 | 0.3546 | 0.2891 | 0.6129 | 0.4861 | 0.3646 | 82.7 |
| regex | pii_benchmark | 2841 | 5614 | 0.4492 | 0.4182 | 0.5506 | 0.544 | 0.8641 | 0.7501 | 0.2766 | 5340.7 |
| pipeline+rubert | pii_benchmark | 2841 | 5614 | 0.0221 | 0.0289 | 0.9781 | 0.9736 | 0.8447 | 0.7701 | 0.2842 | 6.0 |
| rubert-pii | pii_benchmark | 2841 | 5614 | 0.0417 | 0.0598 | 0.9576 | 0.9546 | 0.9845 | 0.9801 | 0.0196 | 13.2 |
| pipeline | nerel | 93 | 2529 | 0.1317 | 0.828 | 0.8687 | 0.8114 | 0.9198 | 0.8855 | 0.1263 | 3.3 |
| natasha | nerel | 93 | 2529 | 0.1325 | 0.828 | 0.8679 | 0.8114 | 0.9355 | 0.9123 | 0.0673 | 7.0 |
| regex | nerel | 93 | 2529 | 0.9842 | 1.0 | 0.0154 | 0.0024 | 0.4421 | 0.0737 | 0.8411 | 520.4 |
| pipeline+rubert | nerel | 93 | 2529 | 0.117 | 0.7957 | 0.8834 | 0.8391 | 0.9469 | 0.9253 | 0.1331 | 1.2 |
| rubert-pii | nerel | 93 | 2529 | 0.3507 | 0.9892 | 0.6497 | 0.601 | 0.9833 | 0.9788 | 0.0522 | 1.7 |

## Доля утечек по типу эталона

| dataset | gold_label | pipeline | natasha | regex | rubert-pii | pipeline+rubert | claude-opus-5-5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hard | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | EMAIL | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| hard | FIRST_NAME | 0.25 | 0.25 | 0.875 | 0.125 | 0.0 | 0.0 |
| hard | HOUSE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | INN | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | LAST_NAME | 0.2222 | 0.2222 | 1.0 | 0.0 | 0.0 | 0.0 |
| hard | MIDDLE_NAME | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| hard | PASSPORT | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| hard | PHONE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| hard | SNILS | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.0 |
| hard | STREET | 0.5 | 1.0 | 0.5 | 0.0 | 0.0 | 0.0 |
| nerel | CITY | 0.0879 | 0.0879 | 0.9289 | 0.2134 | 0.0795 | — |
| nerel | COUNTRY | 0.2456 | 0.25 | 0.9868 | 0.307 | 0.239 | — |
| nerel | DISTRICT | 0.0 | 0.0 | 0.96 | 0.08 | 0.0 | — |
| nerel | LOCATION | 0.2459 | 0.2459 | 1.0 | 0.7705 | 0.2295 | — |
| nerel | ORGANIZATION | 0.1778 | 0.1778 | 0.9926 | 0.8207 | 0.1763 | — |
| nerel | PERSON | 0.0604 | 0.0604 | 0.9917 | 0.0843 | 0.0302 | — |
| nerel | STATE_OR_PROVINCE | 0.0625 | 0.0625 | 0.9732 | 0.1071 | 0.0536 | — |
| pii_benchmark | BIRTH_CERTIFICATE | 0.0762 | 0.7771 | 0.0968 | 0.0059 | 0.0029 | — |
| pii_benchmark | CITY | 0.236 | 0.2507 | 0.8732 | 0.0501 | 0.0295 | — |
| pii_benchmark | COUNTRY | 0.1322 | 0.1322 | 0.9752 | 0.0413 | 0.0165 | — |
| pii_benchmark | CREDIT_CARD | 0.0788 | 1.0 | 0.0788 | 0.0099 | 0.0049 | — |
| pii_benchmark | DISTRICT | 0.1242 | 0.1242 | 0.9752 | 0.0186 | 0.0186 | — |
| pii_benchmark | DRIVER_LICENSE | 0.1779 | 1.0 | 0.1779 | 0.0539 | 0.0404 | — |
| pii_benchmark | EMAIL | 0.0 | 0.9683 | 0.0 | 0.0 | 0.0 | — |
| pii_benchmark | FIRST_NAME | 0.2665 | 0.2745 | 0.9739 | 0.0561 | 0.0441 | — |
| pii_benchmark | HOUSE | 0.2761 | 0.9632 | 0.2945 | 0.0184 | 0.0061 | — |
| pii_benchmark | INN | 0.0989 | 0.943 | 0.0989 | 0.0798 | 0.0228 | — |
| pii_benchmark | IP_ADDRESS | 0.0194 | 0.9806 | 0.0194 | 0.1484 | 0.0065 | — |
| pii_benchmark | LAST_NAME | 0.2932 | 0.2976 | 0.9694 | 0.081 | 0.0613 | — |
| pii_benchmark | MIDDLE_NAME | 0.1071 | 0.1169 | 0.9578 | 0.0 | 0.0 | — |
| pii_benchmark | MILITARY_ID | 0.036 | 0.6978 | 0.1187 | 0.0 | 0.0 | — |
| pii_benchmark | OMS | 0.0765 | 0.9706 | 0.0765 | 0.0529 | 0.0412 | — |
| pii_benchmark | PASSPORT | 0.1032 | 1.0 | 0.1032 | 0.0668 | 0.0162 | — |
| pii_benchmark | PHONE | 0.0173 | 0.9884 | 0.0231 | 0.0 | 0.0 | — |
| pii_benchmark | REGION | 0.1307 | 0.1307 | 0.9716 | 0.0511 | 0.0227 | — |
| pii_benchmark | SNILS | 0.1435 | 1.0 | 0.1435 | 0.0628 | 0.0538 | — |
| pii_benchmark | STREET | 0.1462 | 0.538 | 0.2982 | 0.0117 | 0.0058 | — |
| pii_benchmark | URL | 0.2961 | 0.9854 | 0.301 | 0.0049 | 0.0 | — |
| synthetic | APARTMENT | 0.0109 | 1.0 | 0.0109 | 0.0018 | 0.0 | 0.0 |
| synthetic | CITY | 0.1215 | 0.2118 | 0.558 | 0.0212 | 0.0037 | 0.0 |
| synthetic | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.1075 | 0.0 | 0.0 |
| synthetic | DATE_OF_BIRTH | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.0 |
| synthetic | EMAIL | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| synthetic | FIRST_NAME | 0.0238 | 0.0271 | 0.7081 | 0.0117 | 0.0015 | 0.0 |
| synthetic | HOUSE | 0.0091 | 1.0 | 0.0091 | 0.0026 | 0.0 | 0.0 |
| synthetic | INN | 0.0 | 1.0 | 0.0 | 0.7688 | 0.0 | 0.0 |
| synthetic | LAST_NAME | 0.0272 | 0.0277 | 0.8499 | 0.0 | 0.0 | 0.0 |
| synthetic | MIDDLE_NAME | 0.0103 | 0.0109 | 0.7344 | 0.2726 | 0.0 | 0.0 |
| synthetic | OMS | 0.0 | 1.0 | 0.0 | 0.35 | 0.0 | 0.0 |
| synthetic | PASSPORT | 0.0 | 1.0 | 0.0 | 0.3695 | 0.0 | 0.0 |
| synthetic | PHONE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| synthetic | REGION | 0.0132 | 0.0132 | 0.3772 | 0.0 | 0.0 | 0.0 |
| synthetic | SNILS | 0.0 | 1.0 | 0.0 | 0.4844 | 0.0 | 0.0 |
| synthetic | STREET | 0.0091 | 0.7572 | 0.0091 | 0.0 | 0.0 | 0.0 |
| synthetic | TELEGRAM | 0.0 | 1.0 | 0.0 | 0.0323 | 0.0 | 0.0 |

## DOCX: значения ПДн, которых нет в тексте после чтения

| part | lost_values |
| --- | --- |
| header | 0 |
| footer | 0 |
| footnote | 0 |

## Примеры утечек

### pipeline / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline | synthetic | synthetic-contract-0001 | CITY | Аргаяш | ДОГОВОР № 646/24 г. «Аргаяш» 02.11.2024 ООО «Альфа-Сервис», в ли |
| pipeline | synthetic | synthetic-form-0014 | CITY | Шумиха | 2005 Место жительства: Еврейская АО, г. «Шумиха», алл. Кооперативная, д. 4/4, кв. 23 Тел |
| pipeline | synthetic | synthetic-telegram-0018 | FIRST_NAME | Любим | [27.12.2023 22:49] «Любим» Журавлев: Привет! Это Любим, мой номер |
| pipeline | synthetic | synthetic-telegram-0018 | FIRST_NAME | Любим | 2023 22:49] Любим Журавлев: Привет! Это «Любим», мой номер 8 607 392 7319 [07.07.2022 0 |
| pipeline | synthetic | synthetic-telegram-0018 | FIRST_NAME | Любим | Казачье, д. 4, кв. 8 [28.06.2022 16:30] «Любим» Журавлев: Пиши лучше в телегу @sofonsam |

### natasha / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | synthetic | synthetic-statement-0000 | HOUSE | 8/4 | о адресу: г. Кизилюрт, пер. Фадеева, д. «8/4» тел. +7 911 417 0753 ЗАЯВЛЕНИЕ Прошу |
| natasha | synthetic | synthetic-statement-0000 | PHONE | +7 911 417 0753 | г. Кизилюрт, пер. Фадеева, д. 8/4 тел. «+7 911 417 0753» ЗАЯВЛЕНИЕ Прошу выдать мне справку о |
| natasha | synthetic | synthetic-statement-0000 | PASSPORT | 4556 815188 | выдать мне справку о членстве. Паспорт «4556 815188», выдан 03.06.2023. Ответ прошу направит |
| natasha | synthetic | synthetic-statement-0000 | EMAIL | vjacheslav2019@rambler.ru | 06.2023. Ответ прошу направить на почту «vjacheslav2019@rambler.ru». Документы передаю через Соломона Борис |
| natasha | synthetic | synthetic-statement-0000 | PHONE | 84055761698 | едаю через Соломона Бориславовича (тел. «84055761698»). 14.06.2024 ________ / Л.С. Ковале |

### regex / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | synthetic | synthetic-statement-0000 | LAST_NAME | Ковалевой | Директору ООО «Гранит» от «Ковалевой» Ларисы Сергеевны проживающего по адресу |
| regex | synthetic | synthetic-statement-0000 | FIRST_NAME | Ларисы | Директору ООО «Гранит» от Ковалевой «Ларисы» Сергеевны проживающего по адресу: г. Ки |
| regex | synthetic | synthetic-statement-0000 | MIDDLE_NAME | Сергеевны | ектору ООО «Гранит» от Ковалевой Ларисы «Сергеевны» проживающего по адресу: г. Кизилюрт, пе |
| regex | synthetic | synthetic-statement-0000 | FIRST_NAME | Соломона | 019@rambler.ru. Документы передаю через «Соломона» Бориславовича (тел. 84055761698). 14.0 |
| regex | synthetic | synthetic-statement-0000 | MIDDLE_NAME | Бориславовича | er.ru. Документы передаю через Соломона «Бориславовича» (тел. 84055761698). 14.06.2024 ____ |

### pipeline+rubert / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline+rubert | synthetic | synthetic-telegram-0018 | FIRST_NAME | Любим | [27.12.2023 22:49] «Любим» Журавлев: Привет! Это Любим, мой номер |
| pipeline+rubert | synthetic | synthetic-contract-0111 | CITY | Вытегра | ДОГОВОР № 245/23 г. «Вытегра» 19.05.2023 ООО «Вектор», в лице ген |
| pipeline+rubert | synthetic | synthetic-telegram-0238 | FIRST_NAME | Олимпиада | [01.10.2024 21:04] «Олимпиада» Фомичева: Передай Олимпиаде Фомичевой, |
| pipeline+rubert | synthetic | synthetic-contract-0266 | FIRST_NAME | И. | 179) 398-35-84 Заказчик ________ Туров «И.»И. |
| pipeline+rubert | synthetic | synthetic-contract-0471 | CITY | Кажим | ДОГОВОР № 800/21 г. «Кажим» 14.07.2022 ООО «Альфа-Сервис», в ли |

### rubert-pii / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | synthetic | synthetic-statement-0000 | MIDDLE_NAME | С. | 055761698). 14.06.2024 ________ / Л.«С.» Ковалева |
| rubert-pii | synthetic | synthetic-contract-0001 | INN | 836573224669 | д. 9, кв. 57. Реквизиты Заказчика: ИНН «836573224669», e-mail oleg1994@hotmail.com, тел. +700 |
| rubert-pii | synthetic | synthetic-contract-0001 | MIDDLE_NAME | Ю. | 0029787534 Заказчик ________ Андреев П.«Ю.» |
| rubert-pii | synthetic | synthetic-power_of_attorney-0002 | DATE_OF_BIRTH | 04.04.1914 | 2.04.2025 Я, Шубина Пелагея Рубеновна, «04.04.1914» года рождения, паспорт 5717 847267, зар |
| rubert-pii | synthetic | synthetic-power_of_attorney-0002 | PASSPORT | 5717 847267 | овна, 04.04.1914 года рождения, паспорт «5717 847267», зарегистрированный по адресу: г. Богуч |

### pipeline / hard

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline | hard | hard-passport-lowercase | PASSPORT | ab1234567 | Паспорт «ab1234567» выдан в 2019 году. |
| pipeline | hard | hard-email-at-obfuscated | EMAIL | petrov.test (at) example.com | Пишите на «petrov.test (at) example.com». |
| pipeline | hard | hard-email-at-brackets | EMAIL | petrov.test[at]example[dot]com | Почта «petrov.test[at]example[dot]com» |
| pipeline | hard | hard-address-pr-short | STREET | пр. 5 | Живу на «пр. 5», рядом с парком. |
| pipeline | hard | hard-name-lowercase | FIRST_NAME | иван | пишет «иван» петров из чата |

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
| regex | hard | hard-passport-lowercase | PASSPORT | ab1234567 | Паспорт «ab1234567» выдан в 2019 году. |
| regex | hard | hard-email-at-obfuscated | EMAIL | petrov.test (at) example.com | Пишите на «petrov.test (at) example.com». |
| regex | hard | hard-email-at-brackets | EMAIL | petrov.test[at]example[dot]com | Почта «petrov.test[at]example[dot]com» |
| regex | hard | hard-address-pr-short | STREET | пр. 5 | Живу на «пр. 5», рядом с парком. |
| regex | hard | hard-name-line-break | FIRST_NAME | Иван | Заявитель «Иван» Петров просит... |

### rubert-pii / hard

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | hard | hard-initials-after | MIDDLE_NAME | П. | Подписал Соколов И.«П.» |
| rubert-pii | hard | hard-initials-before | FIRST_NAME | И. | «И.» П. Соколов против. |
| rubert-pii | hard | hard-initials-before | MIDDLE_NAME | П. | И. «П.» Соколов против. |
| rubert-pii | hard | hard-snils-no-separators | SNILS | 12345678901 | снилс «12345678901» |

### pipeline / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | II | жно предъявить свидительство о рождении «II» - АВ 123456. |
| pipeline | pii_benchmark | pii-benchmark-0010 | DRIVER_LICENSE | восемь три три девять восемь семь восемь пять один девять | оего водительского удостоверения, номер «восемь три три девять восемь семь восемь пять один девять» Предоставьте подробный отчёт без промед |
| pipeline | pii_benchmark | pii-benchmark-0019 | INN | 7711 | В выписке написали ИНН «7711» пробел 222 333 44. |
| pipeline | pii_benchmark | pii-benchmark-0026 | LAST_NAME | Сысоева | «Сысоева» Priscilla Леонтьевич Отдел кадров Зелен |
| pipeline | pii_benchmark | pii-benchmark-0026 | FIRST_NAME | Priscilla | Сысоева «Priscilla» Леонтьевич Отдел кадров Зеленодольск +8 |

### natasha / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | pii_benchmark | pii-benchmark-0000 | HOUSE | дом 10, офис 15 | онт и Обслуживание » УЛ. РОКОССОВСКОГО, «дом 10, офис 15», ВОЛЬСК, 191023, Танзания ТЕЛ. : +7 ( 8 |
| natasha | pii_benchmark | pii-benchmark-0000 | PHONE | +7 ( 812 ) 987 6543 | фис 15, ВОЛЬСК, 191023, Танзания ТЕЛ. : «+7 ( 812 ) 987 6543», www.REMONT-I-OBSLUZHIVANIE.RU |
| natasha | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | II | жно предъявить свидительство о рождении «II» - АВ 123456. |
| natasha | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | АВ 123456 | редъявить свидительство о рождении II - «АВ 123456». |
| natasha | pii_benchmark | pii-benchmark-0003 | IP_ADDRESS | 166.98.65.23 | Сервер на IP-адресе «166.98.65.23» сегодня утром был недоступен из-за техн |

### regex / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | pii_benchmark | pii-benchmark-0001 | REGION | Курганской области | погода «Курганской области» сегодня |
| regex | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | II | жно предъявить свидительство о рождении «II» - АВ 123456. |
| regex | pii_benchmark | pii-benchmark-0006 | FIRST_NAME | Елисей | Уважаемый «Елисей» Леонтьевич, согласно нашим договореннос |
| regex | pii_benchmark | pii-benchmark-0006 | MIDDLE_NAME | Леонтьевич | Уважаемый Елисей «Леонтьевич», согласно нашим договоренностям, прошу |
| regex | pii_benchmark | pii-benchmark-0007 | REGION | Белгородская обл | Связаться с филиалом в «Белгородская обл». можно по 8-998-237-66-62. |

### pipeline+rubert / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline+rubert | pii_benchmark | pii-benchmark-0010 | DRIVER_LICENSE | восемь три три девять восемь семь восемь пять один девять | оего водительского удостоверения, номер «восемь три три девять восемь семь восемь пять один девять» Предоставьте подробный отчёт без промед |
| pipeline+rubert | pii_benchmark | pii-benchmark-0029 | SNILS | семь восемь девять - два три семь - три три два шесть ноль | анные: тип документа — СНИЛС, значение: «семь восемь девять - два три семь - три три два шесть ноль» Подскажите, пожалуйста, какие документы |
| pipeline+rubert | pii_benchmark | pii-benchmark-0037 | CITY | Hig Medow | , three different signposts disagree: “ «Hig Medow», ” “ HiGH MedDOw, ” and the supposedly |
| pipeline+rubert | pii_benchmark | pii-benchmark-0037 | CITY | HiGH MedDOw | nt signposts disagree: “ Hig Medow, ” “ «HiGH MedDOw», ” and the supposedly correct “High Mea |
| pipeline+rubert | pii_benchmark | pii-benchmark-0053 | LAST_NAME | Langford | оговор данные нового водителя: Cromwell «Langford» Чернецкий Лев Вениаминович, дата рожден |

### rubert-pii / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | pii_benchmark | pii-benchmark-0010 | DRIVER_LICENSE | восемь три три девять восемь семь восемь пять один девять | оего водительского удостоверения, номер «восемь три три девять восемь семь восемь пять один девять» Предоставьте подробный отчёт без промед |
| rubert-pii | pii_benchmark | pii-benchmark-0029 | SNILS | семь восемь девять - два три семь - три три два шесть ноль | анные: тип документа — СНИЛС, значение: «семь восемь девять - два три семь - три три два шесть ноль» Подскажите, пожалуйста, какие документы |
| rubert-pii | pii_benchmark | pii-benchmark-0037 | CITY | Hig Medow | , three different signposts disagree: “ «Hig Medow», ” “ HiGH MedDOw, ” and the supposedly |
| rubert-pii | pii_benchmark | pii-benchmark-0037 | CITY | HiGH MedDOw | nt signposts disagree: “ Hig Medow, ” “ «HiGH MedDOw», ” and the supposedly correct “High Mea |
| rubert-pii | pii_benchmark | pii-benchmark-0053 | LAST_NAME | Langford | оговор данные нового водителя: Cromwell «Langford» Чернецкий Лев Вениаминович, дата рожден |

### pipeline / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline | nerel | nerel-1135 | PERSON | Иванова | дежда Иванова получила статус зампреда «Иванова», которой 13 июня исполнилось 60 лет, вс |
| pipeline | nerel | nerel-1135 | PERSON | Иванова | еля ЦБ, сообщил в четверг регулятор. «Иванова», у которой 13 июня был 60-летний юбилей |
| pipeline | nerel | nerel-1135 | PERSON | Иванова | озглавляет почти 20 лет — с 1995 года. «Иванова» входит в совет директоров Центробанка. |
| pipeline | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | ончания института, то есть с 1975 года. «Сводный экономический департамент» возглавляет почти 20 лет — с 1995 года. |
| pipeline | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | сь в департаменте банковского надзора. «Сводный экономический департамент» входит в блок денежно-кредитной политик |

### natasha / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | nerel | nerel-1135 | PERSON | Иванова | дежда Иванова получила статус зампреда «Иванова», которой 13 июня исполнилось 60 лет, вс |
| natasha | nerel | nerel-1135 | PERSON | Иванова | еля ЦБ, сообщил в четверг регулятор. «Иванова», у которой 13 июня был 60-летний юбилей |
| natasha | nerel | nerel-1135 | PERSON | Иванова | озглавляет почти 20 лет — с 1995 года. «Иванова» входит в совет директоров Центробанка. |
| natasha | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | ончания института, то есть с 1975 года. «Сводный экономический департамент» возглавляет почти 20 лет — с 1995 года. |
| natasha | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | сь в департаменте банковского надзора. «Сводный экономический департамент» входит в блок денежно-кредитной политик |

### regex / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | nerel | nerel-1130 | PERSON | Жолт Хорняк | Словацкий тренер «Жолт Хорняк» возглавил "Бананц" (Ереван) Словацкий |
| regex | nerel | nerel-1130 | PERSON | Жолт Хорняк | вил "Бананц" (Ереван) Словацкий тренер «Жолт Хорняк» стал новым главным тренером футбольного |
| regex | nerel | nerel-1130 | ORGANIZATION | Бананц | Словацкий тренер Жолт Хорняк возглавил "«Бананц»" (Ереван) Словацкий тренер Жолт Хорняк |
| regex | nerel | nerel-1130 | ORGANIZATION | Бананц | вым главным тренером футбольного клуба "«Бананц»" (Ереван). Контракт с 40 летним тренеро |
| regex | nerel | nerel-1130 | CITY | Ереван | тренер Жолт Хорняк возглавил "Бананц" («Ереван») Словацкий тренер Жолт Хорняк стал нов |

### pipeline+rubert / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline+rubert | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | ончания института, то есть с 1975 года. «Сводный экономический департамент» возглавляет почти 20 лет — с 1995 года. |
| pipeline+rubert | nerel | nerel-1135 | ORGANIZATION | Сводный экономический департамент | сь в департаменте банковского надзора. «Сводный экономический департамент» входит в блок денежно-кредитной политик |
| pipeline+rubert | nerel | nerel-1135 | ORGANIZATION | сводного экономического департамента | одит в совет директоров Центробанка. До «сводного экономического департамента» она трудилась в департаменте банковског |
| pipeline+rubert | nerel | nerel-1135 | ORGANIZATION | департаменте банковского надзора | омического департамента она трудилась в «департаменте банковского надзора». Сводный экономический департамент вхо |
| pipeline+rubert | nerel | nerel-113534_text | ORGANIZATION | Трёхсторонняя комиссия | аем и СССР во времена «холодной войны». «Трёхсторонняя комиссия», основанная Рокфеллером в 1973 году для |

### rubert-pii / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | nerel | nerel-1130 | ORGANIZATION | Мику | о в прошедшем сезоне Хорняк тренировал "«Мику»", которую привел к серебряным медалям ч |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | Глава департамента «ЦБ» РФ Надежда Иванова получила статус замп |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | т, всю свою жизнь проработала в системе «ЦБ». Сводный экономический департамент Банк |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | е на должность заместителя председателя «ЦБ», сообщил в четверг регулятор. Иванов |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | дут назначения на пост первого зампреда «ЦБ» по вопросам денежно-кредитной политики |
