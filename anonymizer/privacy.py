"""Политика приватных полей для структурированных форматов."""

PRIVATE_KEYS: frozenset[str] = frozenset(
    {
        "name",
        "first_name",
        "last_name",
        "middle_name",
        "full_name",
        "fio",
        "username",
        "from",
        "from_id",
        "actor",
        "actor_id",
        "sender",
        "sender_id",
        "phone",
        "phone_number",
        "email",
        "address",
        "passport",
        "inn",
        "snils",
        "id",
        "user_id",
        "chat_id",
        "date",
        "date_unixtime",
        "birth_date",
        "file",
        "photo",
        "thumbnail",
        "media",
        "link",
        "url",
        "token",
        "password",
        "latitude",
        "longitude",
        "location",
        "contact",
        "contact_information",
        "имя",
        "фамилия",
        "отчество",
        "фио",
        "телефон",
        "адрес",
        "паспорт",
        "инн",
        "снилс",
    }
)


def is_private_key(name: str) -> bool:
    """Значение поля с таким именем скрывается целиком."""
    return name.strip().casefold() in PRIVATE_KEYS


# Метка, которой заменяется значение приватного поля целиком.
HIDDEN = "[PII]"
