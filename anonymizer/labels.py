"""Метки, общие для детекторов и объединения интервалов: одна таблица вместо строк по файлам."""

PERSON = "PER"
LOCATION = "LOC"
ORGANIZATION = "ORG"
DOCUMENT = "DOCUMENT"
IDENTIFIER = "ID"
IP = "IP"
EMAIL = "EMAIL"
URL = "URL"
TELEGRAM = "TELEGRAM"
# Пересечение разных меток: тип неизвестен, но фрагмент скрыт.
MIXED = "PII"
