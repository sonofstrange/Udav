"""Russian spellings of built-in file modes, not a new I/O implementation."""
MODE_TO_UDAV = {
    "r": "чтение", "w": "запись", "a": "добавление", "x": "создание",
    "r+": "чтение_и_запись", "w+": "перезапись_и_чтение",
    "a+": "добавление_и_чтение", "x+": "создание_и_чтение",
    "rb": "двоичное_чтение", "wb": "двоичная_запись",
    "ab": "двоичное_добавление", "xb": "двоичное_создание",
    "rb+": "двоичное_чтение_и_запись", "wb+": "двоичная_перезапись_и_чтение",
    "ab+": "двоичное_добавление_и_чтение", "xb+": "двоичное_создание_и_чтение",
    "rt": "текстовое_чтение", "wt": "текстовая_запись",
    "at": "текстовое_добавление", "xt": "текстовое_создание",
    "rt+": "текстовое_чтение_и_запись", "wt+": "текстовая_перезапись_и_чтение",
    "at+": "текстовое_добавление_и_чтение", "xt+": "текстовое_создание_и_чтение",
}
UDAV_TO_MODE = {ru: en for en, ru in MODE_TO_UDAV.items()}
UDAV_TO_MODE.update({"читать": "r", "писать": "w", "приписать": "a",
                      "сотворить": "x", "ч": "r", "з": "w", "д": "a", "с": "x"})


def file_mode(value):
    """Convert dynamically selected Russian file modes, leaving native ones alone."""
    return UDAV_TO_MODE.get(value, value)


def keyword_args(mapping):
    """Translate a dynamically built dictionary of named argument spellings."""
    from .lexicon import ALL_UDAV_TO_PYTHON
    result = {}
    for key, value in mapping.items():
        name = ALL_UDAV_TO_PYTHON.get(key, key)
        if name in result:
            raise TypeError(f"Довод «{name}» назван дважды.")
        result[name] = value
    return result
