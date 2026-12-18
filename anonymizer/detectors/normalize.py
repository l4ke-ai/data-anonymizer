"""Приведение типографских пробелов и тире к ASCII перед поиском."""

# Замена строго символ в символ: смещения найденных фрагментов не меняются.
# Символы нулевой ширины тоже становятся пробелом, иначе они разрывают номер.
_SPACES = (
    "\u00a0\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000"
    "\u200b\u200c\u200d\u2060\ufeff"
)
_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"
_TABLE = str.maketrans(_SPACES + _DASHES, " " * len(_SPACES) + "-" * len(_DASHES))


def normalize(text: str) -> str:
    return text.translate(_TABLE)
