"""Deterministic Russian/archaizing translations of CPython diagnostics.

Original identifiers, paths and custom exception text are retained. The
decoder does not alter exception objects or use any external service.
"""
import errno
import re
from .lexicon import PYTHON_TO_UDAV


def symbol(value):
    return PYTHON_TO_UDAV.get(value, value)


EXACT = {
    # Arithmetic and containers
    "division by zero": "На ноль делить не велено.",
    "integer division or modulo by zero": "Целое деление или остаток на ноль не дозволены.",
    "float division by zero": "Дробное деление на ноль не дозволено.",
    "float modulo": "Остаток дробного числа при делении на ноль неведом.",
    "float modulo by zero": "Остаток дробного числа при делении на ноль неведом.",
    "complex division by zero": "Мнимые и действительные числа на ноль делить нельзя.",
    "integer modulo by zero": "Остаток от деления на ноль не определён.",
    "0.0 cannot be raised to a negative power": "Ноль нельзя возвести в отрицательную степень.",
    "math domain error": "Число вышло из области дозволенных значений.",
    "math range error": "Итог счёта вышел за пределы представимых чисел.",
    "list index out of range": "Нет такого места в списке.",
    "tuple index out of range": "Нет такого места в кортеже.",
    "string index out of range": "Нет такой буквы в строке.",
    "index out of range": "Указатель вышел за пределы.",
    "list assignment index out of range": "Нельзя записать в несуществующее место списка.",
    "pop from empty list": "Нечего изымать: список пуст.",
    "pop from an empty deque": "Нечего изымать: череда пуста.",
    "popitem(): dictionary is empty": "Нечего изымать: словарь пуст.",
    "list.remove(x): x not in list": "Сей вещи в списке нет.",
    "substring not found": "Искомая часть строки не сыскана.",
    "slice step cannot be zero": "Шаг среза нулём быть не может.",
    "range() arg 3 must not be zero": "Шаг череды нулём быть не может.",
    "empty range for randrange()": "Череда для жребия пуста.",
    "Cannot choose from an empty sequence": "Нечего избрать из пустой череды.",
    "Sample larger than population or is negative": "Нельзя избрать больше имеющегося либо отрицательное число.",
    "Set changed size during iteration": "Множество изменилось посреди перебора.",
    "dictionary changed size during iteration": "Размер словаря изменился посреди перебора.",
    "dictionary keys changed during iteration": "Ключи словаря изменились посреди перебора.",
    "maximum recursion depth exceeded": "Слишком глубоко зашли вложенные вызовы.",
    "maximum recursion depth exceeded while calling a Python object": "Слишком глубоко зашли вложенные вызовы.",
    "maximum recursion depth exceeded in comparison": "Слишком глубоко зашли сравнения.",
    "invalid literal for int() with base 10": "Не удалось обратить запись в целое число.",
    "cannot convert float NaN to integer": "Не-число нельзя обратить в целое.",
    "cannot convert float infinity to integer": "Бесконечность нельзя обратить в целое.",
    "int too large to convert to float": "Целое число слишком велико для дробного.",
    "float too large to pack with e format": "Дробное число не вмещается в избранный формат.",
    "no active exception to reraise": "Нет ныне беды, чтобы возопить о ней вновь.",
    "exceptions must derive from BaseException": "Беды должны быть потомками ВеликойБеды.",
    "catching classes that do not inherit from BaseException is not allowed": "В коль_беда дозволены лишь потомки ВеликойБеды.",
    "EOF when reading a line": "До конца свитка дошли, а строки для ввода больше нет.",
    "I/O operation on closed file.": "Свиток уже затворён; читать или писать нельзя.",
    "I/O operation on closed file": "Свиток уже затворён; читать или писать нельзя.",
    "generator raised StopIteration": "Генератор преждевременно окончил череду.",
    "cannot reuse already awaited coroutine": "Ожидаемое деяние уже совершилось; повторно ждать его нельзя.",
    "no running event loop": "Не запущен круговорот асинхронных деяний.",
    "Event loop is closed": "Круговорот асинхронных деяний уже затворён.",
    "attempted relative import with no known parent package": "Для относительного внедрения не ведом родительский пакет.",
    "attempted relative import beyond top-level package": "Относительное внедрение вышло за пределы родительского пакета.",
    # Syntax and indentation
    "invalid syntax": "Неверно сложены слова летописи.",
    "expected ':'": "Надобно поставить двоеточие «:».",
    "unexpected indent": "Отступ возник там, где он не надобен.",
    "unindent does not match any outer indentation level": "Убавленный отступ не сходится ни с одним внешним.",
    "inconsistent use of tabs and spaces in indentation": "Смешаны табуляции и пробелы в отступах.",
    "expected an indented block": "После сей строки надобен блок с отступом.",
    "unexpected EOF while parsing": "Свиток окончился прежде, чем завершилась запись.",
    "incomplete input": "Запись не окончена.",
    "invalid decimal literal": "Неверная запись десятичного числа.",
    "invalid binary literal": "Неверная запись двоичного числа.",
    "invalid hexadecimal literal": "Неверная запись шестнадцатеричного числа.",
    "invalid octal literal": "Неверная запись восьмеричного числа.",
    "cannot assign to literal": "Нельзя присвоить значение самой буквальной записи.",
    "cannot assign to literal here. Maybe you meant '==' instead of '='?": "Литеральной записи нельзя присвоить значение. Быть может, надобно «==», а не «=»?",
    "cannot assign to function call": "Нельзя присвоить значение вызову функции.",
    "cannot assign to expression": "Нельзя присвоить значение этому выражению.",
    "expression cannot contain assignment, perhaps you meant \"==\"?": "В выражении нельзя делать такое присваивание; быть может, надобно «==»?",
    "'return' outside function": "Воздать дозволено лишь внутри сотворённой функции.",
    "'yield' outside function": "Даровать дозволено лишь внутри функции.",
    "'break' outside loop": "Отступить дозволено лишь внутри круговорота.",
    "'continue' not properly in loop": "Продолжить поход дозволено лишь внутри круговорота.",
    "'await' outside function": "Дождаться дозволено лишь внутри подходящей функции.",
    "'async for' outside async function": "Параллельный перебор дозволен лишь внутри параллельной функции.",
    "'async with' outside async function": "Параллельное деяние дозволено лишь внутри параллельной функции.",
    "'return' with value in async generator": "Параллельный дарователь не может воздать значение.",
    "expected 'except' or 'finally' block": "После «дерзнуть» надобен блок «коль_беда» либо «напоследок».",
    "default 'except:' must be last": "Безымянное «коль_беда» должно быть последним.",
    "cannot have both 'except' and 'except*' on the same 'try'": "Нельзя смешивать «коль_беда» и «коль_беда*» в одном «дерзнуть».",
    "positional argument follows keyword argument": "Безымянный довод поставлен после именованного.",
    "non-default argument follows default argument": "Обязательный довод поставлен после довода со значением по умолчанию.",
    "named arguments must follow bare *": "После одиночной звёздочки надобны именованные доводы.",
    "f-string: expecting '}'": "В строке с подстановкой не хватает закрывающей скобки «}».",
    "f-string: single '}' is not allowed": "В строке с подстановкой одиночная скобка «}» не дозволена.",
    "f-string: empty expression not allowed": "В строке с подстановкой пустое выражение не дозволено.",
    "f-string: unmatched '('": "В строке с подстановкой не сошлись круглые скобки.",
    "f-string: unmatched '['": "В строке с подстановкой не сошлись квадратные скобки.",
    "f-string: invalid syntax": "В строке с подстановкой неверное выражение.",
    "f-string: valid expression required before '}'": "Перед закрывающей фигурной скобкой надобно выражение.",
    "source code string cannot contain null bytes": "В летописи не дозволены нулевые байты.",
    "invalid non-printable character": "В летописи непечатное письмено.",
    "too many nested parentheses": "Слишком много вложенных скобок.",
    "too many statically nested blocks": "Слишком много вложенных блоков.",
    "leading zeros in decimal integer literals are not permitted; use an 0o prefix for octal integers":
        "В десятичном числе не дозволены ведущие нули; для восьмеричного числа нужен префикс 0o.",
    "multiple statements found while compiling a single statement": "Ожидалось одно повеление, а найдено несколько.",
    "unexpected character after line continuation character": "После знака продолжения строки явилось лишнее письмено.",
    # Tokenizer and common JSON/encoding failures
    "EOF in multi-line statement": "Многострочное повеление осталось незавершённым.",
    "EOF in multi-line string": "Многострочная строка не закрыта.",
    "unterminated string literal": "Строка не затворена кавычкой.",
    "invalid start byte": "недозволенный начальный байт",
    "invalid continuation byte": "недозволенный байт продолжения",
    "unexpected end of data": "неожиданный конец данных",
    "ordinal not in range(128)": "письмено вне пределов набора из 128 знаков",
    "ordinal not in range(256)": "письмено вне пределов набора из 256 знаков",
    "surrogates not allowed": "непарные суррогатные письмена не дозволены",
    "Expecting value": "Ожидалось значение.",
    "Extra data": "После записи остались лишние данные.",
    "Expecting property name enclosed in double quotes": "Имя свойства надобно заключить в двойные кавычки.",
    "Unterminated string starting at": "Строка записи не затворена.",
    "Expecting ',' delimiter": "Между значениями надобна запятая.",
    "Expecting ':' delimiter": "После имени свойства надобно двоеточие.",
}

# Captures are source identifiers, numerical arguments or original paths.
# Never mass-replace words within a user's free-form exception message.
RULES = [
    (r"name '(.+)' is not defined", lambda m: f"Имя «{symbol(m[1])}» не ведомо сему свитку."),
    (r"free variable '(.+)' referenced before assignment in enclosing scope", lambda m: f"Имя «{symbol(m[1])}» прочитано прежде присваивания во внешней области."),
    (r"cannot access (?:local|free) variable '(.+)' where it is not associated with a value(?: in enclosing scope)?", lambda m: f"Имя «{symbol(m[1])}» ещё не получило значения."),
    (r"local variable '(.+)' referenced before assignment", lambda m: f"Местное имя «{symbol(m[1])}» прочитано прежде присваивания."),
    (r"'(.+)' object has no attribute '(.+)'", lambda m: f"У существа чина «{symbol(m[1])}» нет свойства «{symbol(m[2])}»."),
    (r"module '(.+)' has no attribute '(.+)'", lambda m: f"У свитка «{symbol(m[1])}» нет свойства «{symbol(m[2])}»."),
    (r"type object '(.+)' has no attribute '(.+)'", lambda m: f"У чина «{symbol(m[1])}» нет свойства «{symbol(m[2])}»."),
    (r"'(.+)' object is not callable", lambda m: f"Существо чина «{symbol(m[1])}» нельзя вызвать как функцию."),
    (r"'(.+)' object is not iterable", lambda m: f"Существо чина «{symbol(m[1])}» нельзя перебирать."),
    (r"'(.+)' object is not an iterator", lambda m: f"Существо чина «{symbol(m[1])}» не является переборщиком."),
    (r"'(.+)' object is not subscriptable", lambda m: f"К существу чина «{symbol(m[1])}» нельзя обращаться по указателю."),
    (r"'(.+)' object does not support item assignment", lambda m: f"У существа чина «{symbol(m[1])}» нельзя менять элементы."),
    (r"'(.+)' object does not support item deletion", lambda m: f"У существа чина «{symbol(m[1])}» нельзя удалять элементы."),
    (r"object of type '(.+)' has no len\(\)", lambda m: f"У существа чина «{symbol(m[1])}» нет длины."),
    (r"unhashable type: '(.+)'", lambda m: f"Чин «{symbol(m[1])}» не имеет вычисляемой печати; его нельзя использовать как ключ."),
    (r"unsupported operand type\(s\) for (.+): '(.+)' and '(.+)'", lambda m: f"Деяние «{m[1]}» не дозволено для чинов «{symbol(m[2])}» и «{symbol(m[3])}»."),
    (r"bad operand type for unary (.+): '(.+)'", lambda m: f"Деяние «{m[1]}» не дозволено для чина «{symbol(m[2])}»."),
    (r"'(.+)' not supported between instances of '(.+)' and '(.+)'", lambda m: f"Сравнение «{m[1]}» не дозволено между чинами «{symbol(m[2])}» и «{symbol(m[3])}»."),
    (r"can only concatenate (\w+) \(not \"(.+)\"\) to \w+", lambda m: f"Соединять надо значения чина «{symbol(m[1])}», а не «{symbol(m[2])}»."),
    (r"can't multiply sequence by non-int of type '(.+)'", lambda m: f"Череду можно умножить лишь на целое, не на «{symbol(m[1])}»."),
    (r"(.+) indices must be integers(?: or slices)?, not (.+)", lambda m: f"Указатели чина «{symbol(m[1])}» должны быть целыми числами либо срезами, а не «{symbol(m[2])}»."),
    (r"'(.+)' object cannot be interpreted as an integer", lambda m: f"Существо чина «{symbol(m[1])}» нельзя истолковать как целое число."),
    (r"(int|float|complex)\(\) argument must be a string, a bytes-like object or a real number, not '(.+)'", lambda m: f"Для «{symbol(m[1])}» надобна строка, байты либо число, а не «{symbol(m[2])}»."),
    (r"(int|float|complex)\(\) argument must be a string or a (?:real )?number, not '(.+)'", lambda m: f"Для «{symbol(m[1])}» надобна строка или число, а не «{symbol(m[2])}»."),
    (r"empty range (?:in|for) randrange\((.*)\)", lambda m: f"Пустая череда для броска жребия ({m[1]})."),
    (r"empty range for randrange\(\) \((.*)\)", lambda m: f"Пустая череда для броска жребия ({m[1]})."),
    (r"non-integer (?:arg|stop|start|step) (.+) for randrange\(\)", lambda m: "Границы и шаг жребия должны быть целыми числами."),
    (r"(.+) must be greater than (.+)", lambda m: f"«{symbol(m[1])}» должно быть больше {m[2]}."),
    (r"(.+) must be non-negative", lambda m: f"«{symbol(m[1])}» не должно быть отрицательным."),
    (r"(.+) must be a non-negative integer", lambda m: f"«{symbol(m[1])}» должно быть целым неотрицательным числом."),
    (r"(.+)\(\) argument after \* must be an iterable, not (.+)", lambda m: f"После «*» функции «{symbol(m[1])}» надобна перебираемая череда, а не «{symbol(m[2])}»."),
    (r"(.+)\(\) argument after \*\* must be a mapping, not (.+)", lambda m: f"После «**» функции «{symbol(m[1])}» надобен словарь, а не «{symbol(m[2])}»."),
    (r"invalid literal for int\(\) with base (\d+): (.+)", lambda m: f"Не удалось обратить {m[2]} в целое число по основанию {m[1]}."),
    (r"could not convert string to float: (.+)", lambda m: f"Не удалось обратить строку {m[1]} в дробное число."),
    (r"not enough values to unpack \(expected (\d+), got (\d+)\)", lambda m: f"Не хватает значений для распаковки: надобно {m[1]}, получено {m[2]}."),
    (r"too many values to unpack \(expected (\d+)(?:, got (\d+))?\)", lambda m: f"Лишние значения при распаковке: надобно {m[1]}" + (f", получено {m[2]}" if m[2] else "") + "."),
    (r"not enough values to unpack \(expected at least (\d+), got (\d+)\)", lambda m: f"Мало значений: надобно не менее {m[1]}, получено {m[2]}."),
    (r"(.+)\(\) missing (\d+) required positional arguments?: (.+)", lambda m: f"Функции «{symbol(m[1])}» недостаёт обязательных доводов ({m[2]}): {m[3]}."),
    (r"(.+)\(\) missing (\d+) required keyword-only arguments?: (.+)", lambda m: f"Функции «{symbol(m[1])}» недостаёт именованных доводов ({m[2]}): {m[3]}."),
    (r"(.+)\(\) got an unexpected keyword argument '(.+)'", lambda m: f"Функция «{symbol(m[1])}» не ведает довода «{symbol(m[2])}»."),
    (r"(.+)\(\) got multiple values for argument '(.+)'", lambda m: f"Функции «{symbol(m[1])}» многократно передан довод «{symbol(m[2])}»."),
    (r"(.+)\(\) takes (\d+) positional arguments? but (\d+) (?:was|were) given", lambda m: f"Функции «{symbol(m[1])}» надобно {m[2]} доводов, а дано {m[3]}."),
    (r"(.+)\(\) takes no arguments \((\d+) given\)", lambda m: f"Функция «{symbol(m[1])}» не принимает доводов, а дано {m[2]}."),
    (r"(.+)\(\) takes exactly (\d+) arguments? \((\d+) given\)", lambda m: f"Функции «{symbol(m[1])}» надобно ровно {m[2]} доводов, а дано {m[3]}."),
    (r"(.+)\(\) takes at (most|least) (\d+) arguments? \((\d+) given\)", lambda m: f"Функции «{symbol(m[1])}» надобно {'не более' if m[2]=='most' else 'не менее'} {m[3]} доводов, а дано {m[4]}."),
    (r"(.+)\(\) takes no keyword arguments", lambda m: f"Функция «{symbol(m[1])}» не принимает именованных доводов."),
    (r"must be (.+), not (.+)", lambda m: f"Надобен чин «{symbol(m[1])}», а не «{symbol(m[2])}»."),
    (r"(.+) is not in list", lambda m: f"Значение {m[1]} не сыскано в списке."),
    (r"No module named '(.+)'", lambda m: f"Свиток «{symbol(m[1])}» не сыскан."),
    (r"No module named '(.+)'; '(.+)' is not a package", lambda m: f"Свиток «{m[1]}» не сыскан: «{symbol(m[2])}» не является пакетом."),
    (r"cannot import name '(.+)' from '(.+)' \((.+)\)", lambda m: f"Не удалось внедрить «{symbol(m[1])}» из «{symbol(m[2])}» ({m[3]})."),
    (r"cannot import name '(.+)' from '(.+)'", lambda m: f"Не удалось внедрить «{symbol(m[1])}» из «{symbol(m[2])}»."),
    (r"expected '(.+)'", lambda m: f"Надобно поставить «{symbol(m[1])}»."),
    (r"expected expression after '(.+)'", lambda m: f"После «{symbol(m[1])}» надобно выражение."),
    (r"invalid syntax\. Maybe you meant '==' or ':=' instead of '='\?", lambda m: "Неверно сложены слова. Быть может, надобно «==» либо «:=», а не «=»?"),
    (r"cannot assign to (None|True|False|__debug__)", lambda m: f"Нельзя присвоить значение неизменному слову «{symbol(m[1])}»."),
    (r"cannot delete (None|True|False|__debug__|literal|function call)", lambda m: f"Не дозволено истребить сию запись: «{symbol(m[1])}»."),
    (r"invalid syntax\. Maybe you meant '==' instead of '='\?", lambda m: "Быть может, надобен знак сравнения «==», а не присваивания «=»?"),
    (r"multiple exception types must be parenthesized", lambda m: "Несколько чинов бед надо заключить в круглые скобки."),
    (r"cannot use starred expression here", lambda m: "Здесь нельзя использовать выражение со звёздочкой."),
    (r"iterable unpacking cannot be used in comprehension", lambda m: "Распаковка череды здесь не дозволена."),
    (r"invalid syntax\. Perhaps you forgot a comma\?", lambda m: "Быть может, забыта запятая?"),
    (r"encoding problem: udav with BOM", lambda m: "Летопись надобно хранить в UTF-8 без начальной метки BOM."),
    (r"expected an indented block after (?:the )?(.+) on line (\d+)", lambda m: f"После {block_name(m[1])} в строке {m[2]} надобен блок с отступом."),
    (r"'(.+)' was never closed", lambda m: f"Скобка «{m[1]}» осталась незатворённой."),
    (r"unmatched '(.+)'", lambda m: f"Закрывающей скобке «{m[1]}» не нашлось пары."),
    (r"closing parenthesis '(.+)' does not match opening parenthesis '(.+)'(?: on line (\d+))?", lambda m: f"Скобка «{m[1]}» не подходит к открывающей «{m[2]}»" + (f" в строке {m[3]}" if m[3] else "") + "."),
    (r"unterminated (triple-quoted )?string literal \(detected at line (\d+)\)", lambda m: f"{'Тройная строка' if m[1] else 'Строка'} не затворена кавычками (обнаружено в строке {m[2]})."),
    (r"unterminated f-string literal \(detected at line (\d+)\)", lambda m: f"Строка с подстановкой не затворена (строка {m[1]})."),
    (r"unterminated triple-quoted f-string literal \(detected at line (\d+)\)", lambda m: f"Тройная строка с подстановкой не затворена (строка {m[1]})."),
    (r"invalid (?:non-printable )?character '?(.*?)'? \((U\+[0-9A-Fa-f]+)\)", lambda m: f"Недозволенное письмено «{m[1]}» ({m[2]})."),
    (r"invalid non-printable character (U\+[0-9A-Fa-f]+)", lambda m: f"Недозволенное непечатное письмено ({m[1]})."),
    (r"duplicate argument '(.+)' in function definition", lambda m: f"Довод «{symbol(m[1])}» дважды назван при сотворении функции."),
    (r"name '(.+)' is (.+) prior to global declaration", lambda m: f"Имя «{symbol(m[1])}» употреблено прежде объявления «всемирно»."),
    (r"name '(.+)' is (.+) prior to nonlocal declaration", lambda m: f"Имя «{symbol(m[1])}» употреблено прежде объявления «извне»."),
    (r"no binding for nonlocal '(.+)' found", lambda m: f"Для имени «{symbol(m[1])}» не найдено внешнее связывание."),
    (r"cannot assign to (.+) here\. Maybe you meant '==' instead of '='\?", lambda m: f"Такое присваивание не дозволено. Быть может, надобно «==», а не «=»?"),
    (r"(?:invalid syntax\. )?Perhaps you forgot a comma\?", lambda m: "Быть может, забыта запятая?"),
    (r"f-string: expecting '=', or '!', or ':', or '}'", lambda m: "В подстановке ожидался один из знаков «=», «!», «:», «}»."),
    (r"f-string: (?:unmatched|expecting) '(.+)'", lambda m: f"В строке с подстановкой не хватает парного знака «{m[1]}»."),
    (r"f-string: expressions nested too deeply", lambda m: "Подстановки вложены слишком глубоко."),
    (r"unknown encoding: (.+)", lambda m: f"Не ведаем такой кодировки: «{m[1]}»."),
    (r"encoding problem: (.+)", lambda m: f"Беда при чтении свитка в кодировке «{m[1]}»."),
    (r"(.+) \(line (\d+)\)", lambda m: f"{EXACT[m[1]]} Строка {m[2]}." if m[1] in EXACT else None),
]

ERRNO_TEXT = {
    "ENOENT": "Такого свитка или обители не сыскано.",
    "EACCES": "Доступ к свитку не дозволен.",
    "EPERM": "Сие деяние не дозволено.",
    "EEXIST": "Такой свиток уже есть.",
    "ENOTDIR": "Указанное место не является обителью.",
    "EISDIR": "Указана обитель, а надобен свиток.",
    "ENOTEMPTY": "Обитель не пуста.",
    "ENOSPC": "На хранилище не осталось места.",
    "ENOMEM": "Не хватает памяти.",
    "EINVAL": "Передано недозволенное значение.",
    "EIO": "Беда при чтении либо записи устройства.",
    "EBADF": "Неверная ссылка на открытый свиток.",
    "EPIPE": "Канал связи оборвался.",
    "ETIMEDOUT": "Время ожидания истекло.",
    "ECONNREFUSED": "В установлении связи отказано.",
    "ECONNRESET": "Связь сброшена другой стороной.",
    "ECONNABORTED": "Связь прервана.",
    "EHOSTUNREACH": "Ведущий узел недостижим.",
    "ENETUNREACH": "Сеть недостижима.",
    "EADDRINUSE": "Сей адрес уже занят.",
    "EADDRNOTAVAIL": "Сей адрес недоступен.",
    "EINTR": "Деяние прервано.",
    "EAGAIN": "Пока деяние невозможно; повтори позже.",
    "EWOULDBLOCK": "Деяние ожидало бы завершения.",
    "EMFILE": "Слишком много открытых свитков.",
    "ENFILE": "Переполнилась таблица открытых свитков.",
    "EROFS": "Хранилище дозволено лишь читать.",
}

EMPTY = {
    "KeyboardInterrupt": "Поход прерван тобою.",
    "AssertionError": "Клятва не сбылась.",
    "MemoryError": "Память иссякла.",
    "NotImplementedError": "Сие деяние ещё не сотворено.",
    "StopIteration": "Череда окончилась.",
    "StopAsyncIteration": "Параллельная череда окончилась.",
    "GeneratorExit": "Дарователь завершён.",
    "CancelledError": "Деяние отменено.",
    "EOFError": "Ввод окончился.",
}


def block_name(text):
    # CPython names constructs by their English keyword and sometimes appends
    # "statement", "definition", "function definition", etc.
    quoted = re.match(r"'([^']+)'(?: .*)?$", text)
    if quoted:
        return f"«{symbol(quoted[1])}»"
    known = {"function definition": "сотворения функции", "class definition": "объявления сословия",
             "match statement": "сопоставления", "case statement": "случая"}
    return known.get(text, f"блока «{text}»")


def translate_text(message):
    if message in EXACT:
        return EXACT[message]
    for pattern, render in RULES:
        match = re.fullmatch(pattern, message, flags=re.DOTALL)
        if match:
            translated = render(match)
            if translated is not None:
                return translated
    return None


def translate_message(error):
    """Return a translated diagnostic, preserving unknown/custom text."""
    text = error.msg if isinstance(error, SyntaxError) else str(error)
    name = type(error).__name__
    if isinstance(error, KeyError) and len(error.args) == 1:
        return f"Ключ {error.args[0]!r} в словаре не сыскан."
    if isinstance(error, (UnicodeDecodeError, UnicodeEncodeError, UnicodeTranslateError)):
        reason = EXACT.get(error.reason, error.reason)
        encoding = getattr(error, "encoding", None)
        action = "прочесть" if isinstance(error, UnicodeDecodeError) else ("записать" if isinstance(error, UnicodeEncodeError) else "истолковать")
        return f"Не удалось {action} письмена" + (f" ({encoding})" if encoding else "") + f" в позиции {error.start}–{error.end - 1}: {reason}."
    if isinstance(error, OSError) and error.errno is not None:
        known = ERRNO_TEXT.get(errno.errorcode.get(error.errno, ""))
        if known:
            parts = [f"[Беда {error.errno}] {known}"]
            if error.filename is not None:
                parts.append(f"Свиток: {error.filename!r}.")
            if error.filename2 is not None:
                parts.append(f"Другой свиток: {error.filename2!r}.")
            return " ".join(parts)
    if name == "JSONDecodeError":
        message = translate_text(getattr(error, "msg", "")) or getattr(error, "msg", text)
        return f"{message} Строка {error.lineno}, столбец {error.colno}."
    if isinstance(error, BaseExceptionGroup):
        return f"{error.message} (бед: {len(error.exceptions)})."
    if not text:
        return EMPTY.get(name, "")
    localized = translate_text(text)
    if localized is not None:
        return localized
    # Do not silently discard information from third-party or user errors.
    # Cyrillic/free-form messages remain exactly as authored; otherwise label
    # the untranslated diagnostic so it can be searched and acted upon.
    if re.search(r"[А-Яа-яЁё]", text):
        return text
    return f"Неведомая весть (подлинник): {text}"
