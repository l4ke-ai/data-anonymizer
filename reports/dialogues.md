# Независимые вымышленные диалоги ДСО

Telegram JSON → CLI → TXT; только вымышленные данные.

| candidate | dataset | docs | gold | leak_rate | docs_with_leak | recall_any | recall_full | partially_masked | recall_label | precision_any | precision_label | over_masking | clean_docs | clean_docs_modified | clean_chars_masked | docs_per_sec | structure_errors | metadata_leaks | clean_messages | clean_messages_modified | leaks_by_type | cli_exit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pipeline | dso-dialogues | 12 | 19 | 0.2105 | 0.25 | 0.7895 | 0.7895 | 0.0 | 0.6842 | 0.8667 | 0.7333 | 0.1217 | 3 | 0.3333 | 0.0255 | n/a | 0 | 0 | 23 | 1 | LAST_NAME: 1; PASSPORT: 2; PERSON: 1 | 2 |
| pipeline+rubert | dso-dialogues | 12 | 19 | 0.1053 | 0.0833 | 0.8947 | 0.8421 | 0.0526 | 0.4737 | 0.8889 | 0.5556 | 0.1131 | 3 | 0.3333 | 0.0255 | n/a | 0 | 0 | 23 | 1 | PASSPORT: 2 | 2 |

Нулевая утечка на этой выборке не гарантирует анонимность. Разделённые между сообщениями идентификаторы — диагностические случаи. Косвенные признаки личности не размечены.
