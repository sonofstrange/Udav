"""Canonical translations; every spelling is reserved by Udav."""

PYTHON_TO_UDAV = {'and': 'и',
 'as': 'наречь',
 'assert': 'поклясться',
 'async': 'параллельно',
 'await': 'дождаться',
 'break': 'отступить',
 'class': 'сословие',
 'continue': 'продолжить_поход',
 'def': 'сотворить',
 'del': 'истребить',
 'elif': 'иначе_коли',
 'else': 'иначе',
 'except': 'коль_беда',
 'False': 'ложь',
 'finally': 'напоследок',
 'for': 'для',
 'from': 'от',
 'global': 'всемирно',
 'if': 'коли',
 'import': 'внедрить',
 'in': 'из',
 'is': 'есть',
 'lambda': 'безымянка',
 'None': 'пустошь',
 'nonlocal': 'извне',
 'not': 'не',
 'or': 'или',
 'pass': 'бездействовать',
 'raise': 'возопить',
 'return': 'воздать',
 'True': 'истина',
 'try': 'дерзнуть',
 'while': 'покуда',
 'with': 'вместе_с',
 'yield': 'даровать',
 'match': 'сопоставить',
 'case': 'случай',
 'type': 'тип',
 'print': 'молвить',
 'range': 'череда',
 'input': 'внемлить',
 'len': 'длина',
 'int': 'целое',
 'float': 'дробное',
 'str': 'строка',
 'bool': 'логическое',
 'list': 'список',
 'tuple': 'кортеж',
 'dict': 'словарь',
 'set': 'множество',
 'frozenset': 'замороженное_множество',
 'bytes': 'байты',
 'bytearray': 'массив_байтов',
 'complex': 'комплексное',
 'sum': 'сумма',
 'min': 'наименьшее',
 'max': 'наибольшее',
 'abs': 'модуль',
 'round': 'округлить',
 'all': 'все',
 'any': 'хоть_один',
 'enumerate': 'перечислить',
 'zip': 'сопрячь',
 'map': 'применить',
 'filter': 'отсеять',
 'sorted': 'упорядочить',
 'reversed': 'обратить',
 'open': 'отворить',
 'format': 'оформить',
 'isinstance': 'является',
 'issubclass': 'потомок',
 'getattr': 'взять_свойство',
 'setattr': 'задать_свойство',
 'hasattr': 'имеет_свойство',
 'delattr': 'истребить_свойство',
 'super': 'предок',
 'object': 'существо',
 'self': 'азъ',
 '__init__': '__зачин__',
 'Exception': 'Беда',
 'ValueError': 'НеверноеЗначение',
 'TypeError': 'НеверныйТип',
 'NameError': 'НеВедомоИмя',
 'ZeroDivisionError': 'ДелениеНаНоль',
 'FileNotFoundError': 'СвитокНеНайден',
 'KeyError': 'КлючНеНайден',
 'IndexError': 'ЗаПределами',
 'RuntimeError': 'Сбой',
 'StopIteration': 'КончиласьЧереда'}
from .library_lexicon import LIBRARY_TO_UDAV, LIBRARY_GROUPS
from .error_lexicon import ERROR_TO_UDAV
from .argument_lexicon import ARGUMENT_TO_UDAV, MAGIC_TO_UDAV, ALTERNATE_TO_PYTHON, KEYWORD_SPELLINGS

for original, spelling in (LIBRARY_TO_UDAV | ERROR_TO_UDAV | ARGUMENT_TO_UDAV | MAGIC_TO_UDAV | {
            "udav": "удавъ", "format_exception": "сочинить_весть_о_беде",
            "print_exception": "поведать_беду", "print_last_exception": "поведать_последнюю_беду", "file_mode": "режим_свитка", "keyword_args": "наречь_доводы",
        }).items():
    if original in PYTHON_TO_UDAV and PYTHON_TO_UDAV[original] != spelling:
        raise ValueError(f"Conflicting spelling of {original!r}")
    PYTHON_TO_UDAV[original] = spelling

# Preserve the original 0.5.1 vocabulary for backwards compatibility and
# reproducible generation of the much larger, frozen standard-library catalog.
CORE_PYTHON_TO_UDAV = dict(PYTHON_TO_UDAV)
CORE_UDAV_TO_PYTHON = {value: key for key, value in CORE_PYTHON_TO_UDAV.items()} | ALTERNATE_TO_PYTHON
from .stdlib_lexicon import STDLIB_TO_UDAV, STDLIB_ALIASES
for original, spelling in STDLIB_TO_UDAV.items():
    if original in PYTHON_TO_UDAV and PYTHON_TO_UDAV[original] != spelling:
        raise ValueError(f"Conflicting standard-library spelling of {original!r}")
    PYTHON_TO_UDAV[original] = spelling

# Updated canonical spellings keep the old generated forms as synonyms.
from .revised_lexicon import REVISED_NAMES
LEGACY_REVISED = {}
for original, spelling in REVISED_NAMES.items():
    if original not in PYTHON_TO_UDAV:
        raise ValueError(f"Unknown revised name {original!r}")
    previous = PYTHON_TO_UDAV[original]
    if previous != spelling:
        LEGACY_REVISED[previous] = original
        PYTHON_TO_UDAV[original] = spelling

UDAV_TO_PYTHON = {value: key for key, value in PYTHON_TO_UDAV.items()}
if len(UDAV_TO_PYTHON) != len(PYTHON_TO_UDAV):
    raise ValueError("Duplicate Udav spelling")

# Alternate token spellings are deliberately separate from the bijective
# canonical vocabulary. This keeps old spellings valid for reverse translation.
for alias, original in (ALTERNATE_TO_PYTHON | STDLIB_ALIASES).items():
    if alias in UDAV_TO_PYTHON and UDAV_TO_PYTHON[alias] != original:
        raise ValueError(f"Conflicting alternate spelling {alias!r}")
TYPE_ALIASES = {"дружина": "list", "летопись": "dict", "словеса": "str"}
for alias, original in TYPE_ALIASES.items():
    if alias in UDAV_TO_PYTHON and UDAV_TO_PYTHON[alias] != original:
        raise ValueError(f"Conflicting type alias {alias!r}")
AI_ALIASES = {
    "ведун": "openai",
    "Ведун": "OpenAI",
    "ключ_ведуна": "api_key",
    "ответы_ведуна": "responses",
    "воззвать": "create",
    "лик_разума": "model",
    "вопрос": "input",
    "текст_ответа": "output_text",
}
for alias, original in AI_ALIASES.items():
    if alias in UDAV_TO_PYTHON and UDAV_TO_PYTHON[alias] != original:
        raise ValueError(f"Conflicting AI alias {alias!r}")
for alias, original in LEGACY_REVISED.items():
    if alias in UDAV_TO_PYTHON and UDAV_TO_PYTHON[alias] != original:
        raise ValueError(f"Revised spelling conflicts with an old alias {alias!r}")
ALL_UDAV_TO_PYTHON = UDAV_TO_PYTHON | ALTERNATE_TO_PYTHON | STDLIB_ALIASES | TYPE_ALIASES | AI_ALIASES | LEGACY_REVISED
