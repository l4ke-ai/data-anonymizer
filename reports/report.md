# Оценка обезличивания

Сгенерировано `python -m eval`. Выводы: `reports/conclusions.md`.

## Сводка

| candidate | dataset | docs | gold | leak_rate | docs_with_leak | recall_any | recall_label | precision_any | precision_label | over_masking | docs_per_sec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pipeline | synthetic | 800 | 13554 | 0.0333 | 0.34 | 0.9664 | 0.9557 | 0.7438 | 0.5923 | 0.3507 | 38.0 |
| natasha | synthetic | 800 | 13554 | 0.4495 | 1.0 | 0.5503 | 0.5273 | 0.7961 | 0.7457 | 0.2128 | 49.7 |
| regex | synthetic | 800 | 13554 | 0.4211 | 1.0 | 0.5385 | 0.5031 | 0.7163 | 0.5115 | 0.3907 | 3006.5 |
| rubert-pii | synthetic | 800 | 13554 | 0.1163 | 0.945 | 0.8465 | 0.7928 | 0.9971 | 0.9793 | 0.0557 | 3.0 |
| claude-opus-5-5 | synthetic | 50 | 854 | 0.0 | 0.0 | 1.0 | 1.0 | 0.9775 | 0.8875 | 0.0038 | n/a |
| pipeline | hard | 20 | 30 | 0.3667 | 0.45 | 0.6333 | 0.6333 | 0.8824 | 0.7647 | 0.1923 | 680.5 |
| natasha | hard | 20 | 30 | 0.5 | 0.6 | 0.5 | 0.5 | 0.9091 | 0.9091 | 0.1047 | 972.7 |
| regex | hard | 20 | 30 | 0.8333 | 0.85 | 0.1333 | 0.1333 | 0.8333 | 0.5 | 0.3 | 22483.3 |
| rubert-pii | hard | 20 | 30 | 0.1333 | 0.15 | 0.8333 | 0.7667 | 0.963 | 0.8519 | 0.0568 | 17.7 |
| claude-opus-5-5 | hard | 20 | 30 | 0.0 | 0.0 | 1.0 | 1.0 | 0.9394 | 0.9091 | 0.0144 | n/a |
| pipeline | pii_benchmark | 2841 | 5614 | 0.2442 | 0.3178 | 0.7556 | 0.6952 | 0.7681 | 0.5506 | 0.2909 | 121.3 |
| natasha | pii_benchmark | 2841 | 5614 | 0.6673 | 0.7455 | 0.3322 | 0.2734 | 0.6602 | 0.5348 | 0.339 | 201.2 |
| regex | pii_benchmark | 2841 | 5614 | 0.547 | 0.5364 | 0.4528 | 0.4407 | 0.8261 | 0.5592 | 0.2585 | 6295.1 |
| rubert-pii | pii_benchmark | 2841 | 5614 | 0.0417 | 0.0598 | 0.9576 | 0.9407 | 0.9845 | 0.9634 | 0.0196 | 12.7 |
| pipeline | nerel | 93 | 2529 | 0.1325 | 0.828 | 0.8679 | 0.8086 | 0.9171 | 0.8804 | 0.1255 | 22.2 |
| natasha | nerel | 93 | 2529 | 0.1336 | 0.828 | 0.8667 | 0.8086 | 0.9385 | 0.9167 | 0.0662 | 19.9 |
| regex | nerel | 93 | 2529 | 0.9842 | 1.0 | 0.0154 | 0.0024 | 0.4421 | 0.0737 | 0.8411 | 641.8 |
| rubert-pii | nerel | 93 | 2529 | 0.3507 | 0.9892 | 0.6497 | 0.2028 | 0.9833 | 0.2338 | 0.0522 | 1.8 |

## Доля утечек по типу эталона

| dataset | gold_label | pipeline | natasha | regex | rubert-pii | claude-opus-5-5 |
| --- | --- | --- | --- | --- | --- | --- |
| hard | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| hard | EMAIL | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| hard | FIRST_NAME | 0.25 | 0.25 | 0.875 | 0.125 | 0.0 |
| hard | HOUSE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| hard | INN | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| hard | LAST_NAME | 0.2222 | 0.2222 | 1.0 | 0.0 | 0.0 |
| hard | MIDDLE_NAME | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 |
| hard | PASSPORT | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| hard | PHONE | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| hard | SNILS | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 |
| hard | STREET | 0.5 | 1.0 | 0.5 | 0.0 | 0.0 |
| nerel | CITY | 0.0879 | 0.0879 | 0.9289 | 0.2134 | — |
| nerel | COUNTRY | 0.2456 | 0.25 | 0.9868 | 0.307 | — |
| nerel | DISTRICT | 0.0 | 0.0 | 0.96 | 0.08 | — |
| nerel | LOCATION | 0.2459 | 0.2459 | 1.0 | 0.7705 | — |
| nerel | ORGANIZATION | 0.1778 | 0.1778 | 0.9926 | 0.8207 | — |
| nerel | PERSON | 0.0624 | 0.0635 | 0.9917 | 0.0843 | — |
| nerel | STATE_OR_PROVINCE | 0.0625 | 0.0625 | 0.9732 | 0.1071 | — |
| pii_benchmark | BIRTH_CERTIFICATE | 0.2933 | 0.8387 | 0.4311 | 0.0059 | — |
| pii_benchmark | CITY | 0.2596 | 0.2743 | 0.8732 | 0.0501 | — |
| pii_benchmark | COUNTRY | 0.1364 | 0.1405 | 0.9752 | 0.0413 | — |
| pii_benchmark | CREDIT_CARD | 0.0788 | 1.0 | 0.0788 | 0.0099 | — |
| pii_benchmark | DISTRICT | 0.1366 | 0.1366 | 0.9752 | 0.0186 | — |
| pii_benchmark | DRIVER_LICENSE | 0.434 | 1.0 | 0.434 | 0.0539 | — |
| pii_benchmark | EMAIL | 0.4751 | 0.9683 | 0.4932 | 0.0 | — |
| pii_benchmark | FIRST_NAME | 0.2926 | 0.3006 | 0.9739 | 0.0561 | — |
| pii_benchmark | HOUSE | 0.2761 | 0.9632 | 0.2945 | 0.0184 | — |
| pii_benchmark | INN | 0.0989 | 0.9734 | 0.0989 | 0.0798 | — |
| pii_benchmark | IP_ADDRESS | 0.0194 | 0.9935 | 0.0194 | 0.1484 | — |
| pii_benchmark | LAST_NAME | 0.3173 | 0.3239 | 0.9694 | 0.081 | — |
| pii_benchmark | MIDDLE_NAME | 0.1494 | 0.1591 | 0.9578 | 0.0 | — |
| pii_benchmark | MILITARY_ID | 0.2482 | 0.7878 | 0.4137 | 0.0 | — |
| pii_benchmark | OMS | 0.0765 | 0.9941 | 0.0765 | 0.0529 | — |
| pii_benchmark | PASSPORT | 0.3968 | 1.0 | 0.3968 | 0.0668 | — |
| pii_benchmark | PHONE | 0.0405 | 0.9884 | 0.0462 | 0.0 | — |
| pii_benchmark | REGION | 0.1761 | 0.1818 | 0.9716 | 0.0511 | — |
| pii_benchmark | SNILS | 0.1435 | 1.0 | 0.1435 | 0.0628 | — |
| pii_benchmark | STREET | 0.152 | 0.5673 | 0.2982 | 0.0117 | — |
| pii_benchmark | URL | 0.2961 | 0.9903 | 0.301 | 0.0049 | — |
| synthetic | APARTMENT | 0.0109 | 1.0 | 0.0109 | 0.0018 | 0.0 |
| synthetic | CITY | 0.1215 | 0.2118 | 0.558 | 0.0212 | 0.0 |
| synthetic | CREDIT_CARD | 0.0 | 1.0 | 0.0 | 0.1075 | 0.0 |
| synthetic | DATE_OF_BIRTH | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 |
| synthetic | EMAIL | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| synthetic | FIRST_NAME | 0.0238 | 0.0271 | 0.7081 | 0.0117 | 0.0 |
| synthetic | HOUSE | 0.0091 | 1.0 | 0.0091 | 0.0026 | 0.0 |
| synthetic | INN | 0.0 | 1.0 | 0.0 | 0.7688 | 0.0 |
| synthetic | LAST_NAME | 0.0272 | 0.0277 | 0.8499 | 0.0 | 0.0 |
| synthetic | MIDDLE_NAME | 0.0103 | 0.0109 | 0.7344 | 0.2726 | 0.0 |
| synthetic | OMS | 0.0 | 1.0 | 0.0 | 0.35 | 0.0 |
| synthetic | PASSPORT | 0.2089 | 1.0 | 0.2089 | 0.3695 | 0.0 |
| synthetic | PHONE | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 |
| synthetic | REGION | 0.0132 | 0.0132 | 0.3772 | 0.0 | 0.0 |
| synthetic | SNILS | 0.0 | 1.0 | 0.0 | 0.4844 | 0.0 |
| synthetic | STREET | 0.0091 | 0.7585 | 0.0091 | 0.0 | 0.0 |
| synthetic | TELEGRAM | 0.0 | 1.0 | 0.0 | 0.0323 | 0.0 |

## DOCX: значения ПДн, которых нет в тексте после чтения

| part | lost_values |
| --- | --- |
| header | 3 |
| footer | 1 |
| footnote | 1 |

## Примеры утечек

### pipeline / synthetic

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| pipeline | synthetic | synthetic-contract-0001 | CITY | Аргаяш | ДОГОВОР № 646/24 г. «Аргаяш» 02.11.2024 ООО «Альфа-Сервис», в ли |
| pipeline | synthetic | synthetic-contract-0001 | PASSPORT | 97 68 | Андреев Парамон Юльевич, паспорт серии «97 68» № 469788, именуемый в дальнейшем «Заказ |
| pipeline | synthetic | synthetic-contract-0006 | PASSPORT | 24 41 | и Голубев Кузьма Жанович, паспорт серии «24 41» № 064600, именуемый в дальнейшем «Заказ |
| pipeline | synthetic | synthetic-contract-0011 | PASSPORT | 55 69 | ева Октябрина Дмитриевна, паспорт серии «55 69» № 632792, именуемый в дальнейшем «Заказ |
| pipeline | synthetic | synthetic-form-0014 | CITY | Шумиха | 2005 Место жительства: Еврейская АО, г. «Шумиха», алл. Кооперативная, д. 4/4, кв. 23 Тел |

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
| pipeline | hard | hard-phone-slashes | PHONE | 8/900/123/45/67 | Звоните: «8/900/123/45/67» после обеда. |
| pipeline | hard | hard-email-at-obfuscated | EMAIL | petrov.test (at) example.com | Пишите на «petrov.test (at) example.com». |
| pipeline | hard | hard-email-at-brackets | EMAIL | petrov.test[at]example[dot]com | Почта «petrov.test[at]example[dot]com» |
| pipeline | hard | hard-phone-zero-width | PHONE | +7​900​123​45​67 | Тел. «+7​900​123​45​67» |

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
| regex | hard | hard-phone-slashes | PHONE | 8/900/123/45/67 | Звоните: «8/900/123/45/67» после обеда. |
| regex | hard | hard-email-at-obfuscated | EMAIL | petrov.test (at) example.com | Пишите на «petrov.test (at) example.com». |
| regex | hard | hard-email-at-brackets | EMAIL | petrov.test[at]example[dot]com | Почта «petrov.test[at]example[dot]com» |
| regex | hard | hard-phone-zero-width | PHONE | +7​900​123​45​67 | Тел. «+7​900​123​45​67» |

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
| pipeline | pii_benchmark | pii-benchmark-0006 | DRIVER_LICENSE | 77 14 | анных данные моего удостоверения: серия «77 14», номер 345678. Это позволит нам коррект |
| pipeline | pii_benchmark | pii-benchmark-0009 | PASSPORT | 7518 | лите страницам с личными данными: серия «7518», номер 492137. Документ должен быть дей |
| pipeline | pii_benchmark | pii-benchmark-0010 | DRIVER_LICENSE | восемь три три девять восемь семь восемь пять один девять | оего водительского удостоверения, номер «восемь три три девять восемь семь восемь пять один девять» Предоставьте подробный отчёт без промед |
| pipeline | pii_benchmark | pii-benchmark-0011 | PASSPORT | 7810 | рия II - КЗ номер 765432, паспорт серия «7810» номер 112233. |

### natasha / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| natasha | pii_benchmark | pii-benchmark-0000 | HOUSE | дом 10, офис 15 | онт и Обслуживание » УЛ. РОКОССОВСКОГО, «дом 10, офис 15», ВОЛЬСК, 191023, Танзания ТЕЛ. : +7 ( 8 |
| natasha | pii_benchmark | pii-benchmark-0000 | PHONE | +7 ( 812 ) 987 6543 | фис 15, ВОЛЬСК, 191023, Танзания ТЕЛ. : «+7 ( 812 ) 987 6543», www.REMONT-I-OBSLUZHIVANIE.RU |
| natasha | pii_benchmark | pii-benchmark-0000 | URL | www.REMONT-I-OBSLUZHIVANIE.RU | 3, Танзания ТЕЛ. : +7 ( 812 ) 987 6543, «www.REMONT-I-OBSLUZHIVANIE.RU» |
| natasha | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | II | жно предъявить свидительство о рождении «II» - АВ 123456. |
| natasha | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | АВ 123456 | редъявить свидительство о рождении II - «АВ 123456». |

### regex / pii_benchmark

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| regex | pii_benchmark | pii-benchmark-0001 | REGION | Курганской области | погода «Курганской области» сегодня |
| regex | pii_benchmark | pii-benchmark-0002 | BIRTH_CERTIFICATE | II | жно предъявить свидительство о рождении «II» - АВ 123456. |
| regex | pii_benchmark | pii-benchmark-0006 | FIRST_NAME | Елисей | Уважаемый «Елисей» Леонтьевич, согласно нашим договореннос |
| regex | pii_benchmark | pii-benchmark-0006 | MIDDLE_NAME | Леонтьевич | Уважаемый Елисей «Леонтьевич», согласно нашим договоренностям, прошу |
| regex | pii_benchmark | pii-benchmark-0006 | DRIVER_LICENSE | 77 14 | анных данные моего удостоверения: серия «77 14», номер 345678. Это позволит нам коррект |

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

### rubert-pii / nerel

| candidate | dataset | doc_id | label | value | context |
| --- | --- | --- | --- | --- | --- |
| rubert-pii | nerel | nerel-1130 | ORGANIZATION | Мику | о в прошедшем сезоне Хорняк тренировал "«Мику»", которую привел к серебряным медалям ч |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | Глава департамента «ЦБ» РФ Надежда Иванова получила статус замп |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | т, всю свою жизнь проработала в системе «ЦБ». Сводный экономический департамент Банк |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | е на должность заместителя председателя «ЦБ», сообщил в четверг регулятор. Иванов |
| rubert-pii | nerel | nerel-1135 | ORGANIZATION | ЦБ | дут назначения на пост первого зампреда «ЦБ» по вопросам денежно-кредитной политики |
