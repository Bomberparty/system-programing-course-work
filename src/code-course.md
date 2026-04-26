This file is a merged representation of the entire codebase, combined into a single document by Repomix.

# File Summary

## Purpose
This file contains a packed representation of the entire repository's contents.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
```
__init__.py
.repomixignore
console.py
exceptions.py
format_checker.py
macro_processor.py
macro_table.py
macro.py
main.py
parsed_line.py
parser.py
repomix.config.json
ui.py
```

# Files

## File: .repomixignore
```
# Add patterns to ignore here, one per line
# Example:
# *.log
# tmp/

__pycache__/
```

## File: console.py
```python
from src.exceptions import PassError
from src.macro_processor import MacroProcessor


def run_console_mode(input_file, output_file):
    lines = []

    if input_file:
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                lines = f.read().splitlines()
        except Exception as e:
            print(f"Ошибка при чтении файла '{input_file}': {e}")
            return
    else:
        print("Консольный режим ввода активирован.")
        print("Введите исходный код построчно.")
        print("Для завершения ввода введите строку с директивой 'END'.")
        print("-" * 40)

        while True:
            try:
                line = input()
                lines.append(line)
                if line.split() and "END" == line.split()[0]:
                    break
            except EOFError:
                break

    try:
        macro_proc = MacroProcessor(lines)
        macro_proc.first_pass()
        macro_proc.second_pass()
        result_lines = macro_proc.get_result()
    except PassError as e:
        print(f"\n[ОШИБКА МАКРОПРОЦЕССОРА]: {e.get_msg()}")
        return
    except Exception as e:
        print(f"\n[НЕИЗВЕСТНАЯ ОШИБКА]: {e}")
        return

    # Вывод результатов
    if output_file:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                for line in result_lines:
                    f.write(line + "\n")
            print(
                f"\nУспех! Результат макрогенерации сохранен в файл: '{output_file}'")
        except Exception as e:
            print(
                f"\n[ОШИБКА ЗАПИСИ]: Не удалось записать в файл '{output_file}': {e}")
    else:
        print("\n" + "=" * 40)
        print("РЕЗУЛЬТАТ (Ассемблерный код):")
        print("=" * 40)
        for line in result_lines:
            print(line)
```

## File: exceptions.py
```python
class PassError(Exception):
    msg: str

    def __init__(self, msg: str) -> None:
        super().__init__(msg)
        self.msg = msg

    def get_msg(self) -> str:
        return self.msg
```

## File: format_checker.py
```python
SYSTEM_WORDS = [
    "MACRO",
    "MEND",
    "START"
    "END",
    "GLOBAL",
    "SET",
    "INC",
    "IF",
    "ELSE",
    "ENDIF"
]

ASSEMBLY_WORDS = [
    'START',
    'END',
    'EXTDEF',
    'EXTREF',
    'BYTE',
    'WORD',
    'RESB',
    'RESW',
    "ADD",
    "SAVER1",
    "SAVER2",
    "LOADR1",
    "JMP",
    "NOP",
    "MUL",
    "SUB",
    "INT"
]

class FormatChecker:
    @staticmethod
    def is_name(string: str) -> bool:
        if not string:
            return False
        first_char = string[0]
        if not (first_char.isalpha() or first_char == '_'):
            return False
        for char in string:
            if not (char.isalnum() or char == '_'):
                return False
        return True

    @staticmethod
    def is_number(string: str) -> bool:
        if not string:
            return False
        temp_str = string
        if string[0] in ('+', '-'):
            if len(string) == 1:
                return False
            temp_str = string[1:]
        return temp_str.isdigit()

    @staticmethod
    def is_keyword(string: str) -> bool:
        return string in SYSTEM_WORDS

    @staticmethod
    def is_assembler_word(word: str) -> bool:
        return word in ASSEMBLY_WORDS
```

## File: macro_processor.py
```python
from typing import Optional
from enum import Enum

from src.exceptions import PassError
from src.format_checker import FormatChecker
from src.macro_table import MacroTable
from src.parsed_line import ParsedLine
from src.parser import Parser

IF_OPS = {
    '==': lambda a, b: a == b,
    '!=': lambda a, b: a != b,
    '>': lambda a, b: a > b,
    '<': lambda a, b: a < b,
    '>=': lambda a, b: a >= b,
    '<=': lambda a, b: a <= b,
}


class IfOperation(Enum):
    IF = 1
    ELSE = 2


class MacroProcessor:
    global_vars: dict[str, Optional[int]]
    label_counters: dict[str, int]
    current_labels: dict[str, str]
    result: list[ParsedLine]
    if_stack: list[tuple[IfOperation, Optional[bool]]]
    defined_labels: list[str]
    used_labels: list[str]

    def __init__(self, source_code: list[str]):
        self.macro_table = MacroTable()
        self.global_vars = {}
        self.label_counters = {}
        self.level = 0
        self.output = ""
        self.has_end = False
        self.cur_macro = ''
        self.source_code = source_code
        self.result = []
        self.current_labels = {}
        self.if_stack = []

    def copy(self):
        obj = MacroProcessor(self.source_code)
        obj.macro_table = self.macro_table.copy()
        return obj

    def first_pass(self):
        self.has_end = False
        for idx, line in enumerate(self.source_code):
            parsed_line = Parser.parse_line(line)
            if parsed_line is None:
                continue
            try:
                self.__first_pass_process_row(parsed_line)
                if self.has_end:
                    break
            except PassError as e:
                raise PassError(f"Строка {idx+1}: {e.get_msg()}")
        if not self.has_end:
            raise PassError("Отсутствует директива END")

    def __process_end_first(self, line: ParsedLine):
        if self.level != 0:
            raise PassError("Найдена директива 'END' внутри макроса")
        self.has_end = True

    def __process_macro_first(self, line: ParsedLine):
        self.level += 1
        if self.level > 1:
            return self.__process_other_first(line)
        if not line.get_label():
            raise PassError("Не задано имя макроса")
        if not FormatChecker.is_name(line.get_label()):
            raise PassError(f"Некорректное имя макроса: {line.get_label()}")
        if FormatChecker.is_keyword(line.get_label()):
            raise PassError(f"Имя макроса зарезервировано: {line.get_label()}")
        if len(line.get_args()):
            raise PassError("Нельзя назначать макросу аргументы")
        if self.macro_table.has_macro(line.get_label()):
            raise PassError(f"Невозможно объявить макрос: найден макрос с именем {line.get_label()}")
        self.macro_table.add_macro(line.get_label())
        self.cur_macro = line.get_label()

    def __process_mend_first(self, line: ParsedLine):
        self.level -= 1
        if line.get_label():
            raise PassError("Нельзя ставить метку перед директивой MEND")
        if line.get_args():
            raise PassError("У директивы MEND не должно быть операндов")
        if self.level < 0:
            raise PassError("Количество MEND превышает MACRO")
        if self.level > 0:
            macro = self.macro_table.get_macro(self.cur_macro)
            macro.add_line(line)
        else:
            self.cur_macro = ''

    def __process_other_first(self, line: ParsedLine):
        if self.level > 0:
            self.macro_table.get_macro(self.cur_macro).add_line(line)

    def __first_pass_process_row(self, line: ParsedLine, is_inner: bool = False):
        if line.get_command() == "END":
            self.__process_end_first(line)
        elif line.get_command() == "MACRO":
            self.__process_macro_first(line)
        elif line.get_command() == "MEND":
            self.__process_mend_first(line)
        elif not is_inner and line.get_command() and self.level == 0 in ['IF', 'ELSE', 'ENDIF']:
            raise PassError(f"Нельзя использовать директивы условной макрогенериции не внутри макроса")
        else:
            self.__process_other_first(line)

    def second_pass(self):
        self.has_end = False
        for idx, line in enumerate(self.source_code):
            parsed_line = Parser.parse_line(line)
            if parsed_line is None:
                continue
            try:
                self.__second_pass_process_row(parsed_line)
                if self.has_end:
                    break
            except PassError as e:
                raise PassError(f"Строка {idx+1}: {e.get_msg()}")

    def __second_pass_process_row(self, line: ParsedLine, is_inner: bool = False):
        if line.get_command() == "MACRO":
            if self.if_stack:
                raise PassError("Не разрешается объявления макроса внутри IF-ELSE-ENDIF")
            self.level += 1
            return
        if line.get_command() == 'MEND':
            self.level -= 1
            return
        if line.get_command() == 'END':
            self.__process_end_first(line)
            self.result.append(line)
            return
        if self.level > 0:
            return

        if line.get_command() == "IF":
            return self.__process_if_second(line)
        if line.get_command() == "ELSE":
            return self.__process_else(line)
        if line.get_command() == "ENDIF":
            return self.__process_endif(line)
        if not self.__is_in_if_or_output():
            return

        if line.get_command() == 'GLOBAL':
            return self.__process_global_second(line)
        if line.get_command() == 'SET':
            return self.__process_set_second(line)
        if line.get_command() == 'INC':
            return self.__process_inc_second(line)
        if self.macro_table.has_macro(line.get_command()):
            if is_inner:
                raise PassError("Макровызовы внутри макросов запрещены")
            return self.__process_call_second(line)
        self.__process_other_second(line)

    def __process_global_second(self, line: ParsedLine):
        if line.get_label():
            raise PassError("Нельзя указывать метку при объявлении глобальной переменной")
        if len(line.get_args()) > 2:
            raise PassError("Слишком много аргументов у GLOBAL")
        if len(line.get_args()) == 0:
            raise PassError("Отсутствует имя глобальной переменной")
        if not FormatChecker.is_name(line.get_args()[0]):
            raise PassError("Неверный формат глобальной переменной")
        if len(line.get_args()) == 2 and not FormatChecker.is_number(line.get_args()[1]):
            raise PassError("Значение глобальной переменной должно быть целочисленным значением")
        if FormatChecker.is_keyword(line.get_label()):
            raise PassError(f"Имя глобальной переменной зарезервировано: {line.get_label()}")
        if self.macro_table.has_macro(line.get_args()[0]):
            raise PassError(f"Конфликт имени с макросом f{line.get_args()[0]}")
        if line.get_args()[0] in self.global_vars:
            raise PassError(f"Переменная {line.get_args()[0]} уже объявлена")
        self.global_vars[line.get_args()[0]] = None
        if len(line.get_args()) == 2:
            self.global_vars[line.get_args()[0]] = int(line.get_args()[1])

    def __process_set_second(self, line: ParsedLine):
        if line.get_label():
            raise PassError("Метка у директивы SET должна отсутствовать")
        if len(line.get_args()) != 2:
            raise PassError("Неверное количество операндов у SET (должно быть 2)")
        name = line.get_args()[0]
        value = line.get_args()[1]
        if not FormatChecker.is_name(name):
            raise PassError("Неверный формат глобальной переменной")
        if FormatChecker.is_keyword(name):
            raise PassError(f"Имя глобальной переменной зарезервировано: {name}")
        if name not in self.global_vars:
            raise PassError(f"Глобальная переменная {name} не найдена")
        if not FormatChecker.is_number(value):
            raise PassError(f"Новое значение переменной {name} должно быть целочисленным")
        self.global_vars[name] = int(value)

    def __process_inc_second(self, line: ParsedLine):
        if line.get_label():
            raise PassError("Метка у директивы INC должна отсутствовать")
        if len(line.get_args()) > 2:
            raise PassError("Лишние операнды у директивы INC")
        if len(line.get_args()) == 0:
            raise PassError("Не задано имя глобальной переменной")
        name = line.get_args()[0]
        if not FormatChecker.is_name(name):
            raise PassError("Неверный формат глобальной переменной")
        if FormatChecker.is_keyword(name):
            raise PassError(f"Имя глобальной переменной зарезервировано: {name}")
        if name not in self.global_vars:
            raise PassError(f"Глобальная переменная {name} не найдена")
        self.global_vars[name] += 1

    def __process_call_second(self, line: ParsedLine):
        if line.get_label():
            raise PassError("Нельзя использовать метки при макровызове")
        if line.get_args():
            raise PassError("Лишние аргументы у макроса")
        macro = self.macro_table.get_macro(line.get_command())
        old_level = self.level
        old_current_labels = self.current_labels
        self.current_labels = {}
        self.defined_labels = []
        self.used_labels = []
        self.level = 0
        self.if_stack = []
        body = macro.body
        for inner_line in body:
            self.__preprocess_inner_line_second(inner_line)
        for inner_line in body:
            self.__preprocess_collect_label(inner_line)
        for inner_line in body:
            self.__second_pass_process_row(inner_line, is_inner=True)
        if len(self.if_stack):
            raise PassError("Не найден ENDIF")
        for used_label in self.used_labels:
            if used_label not in self.defined_labels:
                raise PassError(f"Обнаружено использование необъявленной метки {used_label}")
        self.level = old_level
        self.current_labels = old_current_labels
        self.defined_labels = []
        self.used_labels = []

    def __preprocess_inner_line_second(self, line: ParsedLine):
        if line.get_command() == "MACRO":
            self.__process_macro_first(line)
        elif line.get_command() == "MEND":
            self.__process_mend_first(line)
        else:
            self.__process_other_first(line)

    def __preprocess_collect_label(self, line: ParsedLine):
        if line.get_command() == "MACRO":
            self.level += 1
            return
        if line.get_command() == "MEND":
            self.level -= 1
            return
        if self.level > 0:
            return
        if FormatChecker.is_keyword(line.get_command()):
            return
        if self.macro_table.has_macro(line.get_command()):
            return
        if not line.get_label():
            return
        if line.get_label() in self.current_labels:
            return
            # raise PassError(f"Повторное использование метки {line.get_label()} внутри макроса")
        count = self.label_counters.get(line.get_label(), 0) + 1
        self.label_counters[line.get_label()] = count
        self.current_labels[line.get_label()] = f"{line.get_label()}_GENERATED_{count}"

    def __process_other_second(self, line: ParsedLine):
        command = line.get_command()
        if not FormatChecker.is_name(command):
            raise PassError(f"Некорректное имя МКОП: {command}")
        if command in self.global_vars:
            raise PassError(f"МКОП '{command}' совпадает с именем глобальной переменной")
        if len(line.get_args()) > 2:
            raise PassError(f"Слишком много операндов")
        if line.get_label():
            if not FormatChecker.is_name(line.get_label()):
                raise PassError("Некорректное название метки")
            if FormatChecker.is_keyword(line.get_label()):
                raise PassError("Использование ключевого слова в качестве метки")
            if line.get_label() in self.global_vars:
                raise PassError("Использование глобальной переменной в качестве метки")
            if self.macro_table.has_macro(line.get_label()):
                raise PassError("Использование макроса в качестве метки")
        args = []
        for arg in line.get_args():
            if FormatChecker.is_keyword(arg):
                raise PassError(f"Использование ключевого слова '{arg}' в качестве операнда")
            if self.macro_table.has_macro(arg):
                raise PassError(f"Использование макроса '{arg}' в качестве операнда")
            if arg in self.global_vars:
                if self.global_vars[arg] is None:
                    raise PassError(f"Переменной {arg} не присвоено значение")
                args.append(self.global_vars[arg])
            elif arg in self.current_labels:
                args.append(self.current_labels[arg])
                self.used_labels.append(arg)
            else:
                args.append(arg)
        if line.get_label() in self.current_labels:
            if line.get_label() in self.defined_labels:
                raise PassError(f"Повторное объявление метки {line.get_label()} внутри макроса")
            self.defined_labels.append(line.get_label())
        if not FormatChecker.is_assembler_word(line.get_command()):
            raise PassError(f"Неизвестный МКОП {line.get_command()}")

        final_line = ParsedLine(
            self.current_labels.get(line.get_label(), line.get_label()),
            line.get_command(),
            args,
            line.get_source()
        )

        self.result.append(final_line)

    def get_result(self) -> list[str]:
        result = []
        for line in self.result:
            final_line = line.get_command()
            if line.get_label():
                final_line = f"{line.get_label()}: " + final_line
            result.append(" ".join([final_line, *(map(str, line.get_args()))]))
        return result

    def get_global_vars(self) -> list[tuple[str, Optional[str]]]:
        res = []
        for name, value in self.global_vars.items():
            res.append((name, value))
        return res

    def __process_if_second(self, line: ParsedLine):
        if not self.__is_in_if_or_output():
            self.if_stack.append((IfOperation.IF, None))
            return False
        if line.get_label():
            raise PassError("Нельзя указывать метку в IF")
        if len(line.get_args()) < 3:
            raise PassError("Не хватает операндов в IF")
        if len(line.get_args()) > 3:
            raise PassError("Слишком много операндов в IF")
        left_raw, op, right_raw = line.get_args()
        if op not in IF_OPS:
            raise PassError(f"Неизвестный логический оператор {op}")

        if FormatChecker.is_number(left_raw):
            left = int(left_raw)
        else:
            if left_raw not in self.global_vars:
                raise PassError(f"Не найдена глобальная переменная {left_raw}")
            left = self.global_vars[left_raw]
            if left is None:
                raise PassError(f"Значение переменной {left_raw} не задано")
        if FormatChecker.is_number(right_raw):
            right = int(right_raw)
        else:
            if right_raw not in self.global_vars:
                raise PassError(f"Не найдена глобальная переменная {right_raw}")
            right = self.global_vars[right_raw]
            if right is None:
                raise PassError(f"Значение переменной {right_raw} не задано")
        result_cond: bool = IF_OPS[op](left, right)
        self.if_stack.append((IfOperation.IF, result_cond))

    def __process_else(self, line: ParsedLine):
        if line.get_label():
            raise PassError(f"Нельзя указывать метку в ELSE")
        if line.get_args():
            raise PassError("Нельзя использовать операнды в ELSE")
        if len(self.if_stack) == 0:
            raise PassError("Использование ELSE без IF")
        if self.if_stack[-1][0] == IfOperation.ELSE:
            raise PassError("Использование два ELSE подряд")
        old_cond = self.if_stack[-1][1]
        new_cond = not old_cond
        if old_cond is None:
            new_cond = None
        self.if_stack[-1] = (IfOperation.ELSE, new_cond)

    def __process_endif(self, line: ParsedLine):
        if line.get_label():
            raise PassError(f"Нельзя указывать метку в ENDIF")
        if line.get_args():
            raise PassError("Нельзя использовать операнды в ENDIF")
        if len(self.if_stack) == 0:
            raise PassError("Использование ELSE без ENDIF")
        self.if_stack.pop()
    
    def __is_in_if_or_output(self):
        if len(self.if_stack) == 0:
            return True
        if self.if_stack[-1][1] is True:
            return True
        return False
```

## File: macro_table.py
```python
from src.macro import Macro


class MacroTable:
    _data: dict[str, Macro]

    def __init__(self):
        self._data = {}

    def has_macro(self, name: str) -> bool:
        return name in self._data

    def add_macro(self, name: str):
        self._data[name] = Macro(name)

    def get_macro(self, name: str) -> Macro:
        return self._data[name]

    def get_print_data(self) -> list[tuple[str, list[str]]]:
        result = []
        for name, obj in self._data.items():
            result.append((name, [line.get_source() for line in obj.body]))
        return result

    def copy(self) -> 'MacroTable':
        obj = MacroTable()
        for name, value in self._data.items():
            obj._data[name] = value.copy()
        return obj
```

## File: macro.py
```python
from src.parsed_line import ParsedLine


class Macro:
    name: str
    body: list[ParsedLine]

    def __init__(self, name: str):
        self.name = name
        self.body = []

    def add_line(self, line: ParsedLine):
        self.body.append(line)

    def copy(self) -> 'Macro':
        obj = Macro(self.name)
        obj.body = [line.copy() for line in self.body]
        return obj
```

## File: main.py
```python
import sys
import argparse

from src.console import run_console_mode
from src.ui import MainWindow


if __name__ == "__main__":
    if len(sys.argv) == 1:
        app = MainWindow()
        app.run()
    else:
        parser = argparse.ArgumentParser(
            description="Макропроцессор (Консольный режим)",
            add_help=False
        )
        parser.add_argument("-input_file", type=str, help="Имя входного файла")
        parser.add_argument("-output_file", type=str,
                            help="Имя выходного файла")
        parser.add_argument("-help", action="store_true",
                            help="Показать эту справку и выйти")

        args, unknown = parser.parse_known_args()

        if args.help:
            print("Использование макропроцессора:")
            print("  python -m src.main [аргументы]")
            print(
                "\nЕсли запустить без аргументов, откроется графический интерфейс (GUI).")
            print("\nАргументы консольного режима:")
            print(
                "  -input_file <путь>    : Загрузить исходный код из указанного файла.")
            print(
                "                          (Если не указан, ввод будет запрошен в консоли до директивы END)")
            print(
                "  -output_file <путь>   : Сохранить результат ассемблирования в указанный файл.")
            print(
                "                          (Если не указан, результат выведется в консоль)")
            print("  -help                 : Показать эту справку и выйти.")
        else:
            run_console_mode(args.input_file, args.output_file)
```

## File: parsed_line.py
```python
from typing import Optional


class ParsedLine:
    _label: Optional[str]
    _command: str
    _args: list[str]
    _source: str

    def __init__(self, label: Optional[str], command: str, args: list[str], source: str):
        self._label = label
        self._command = command
        self._args = args
        self._source = source

    def __repr__(self) -> str:
        res = self._command
        if self._label:
            res = f"{self._label}: {self._command}"
        for arg in self._args:
            res += f" {arg}"
        return res

    def get_label(self) -> Optional[str]:
        return self._label

    def get_command(self) -> str:
        return self._command

    def get_args(self) -> list[str]:
        return self._args

    def get_source(self) -> str:
        return self._source

    def copy(self) -> 'ParsedLine':
        return ParsedLine(self.get_label(), self.get_command(), self.get_args().copy(), self.get_source())
```

## File: parser.py
```python
import re
from typing import Optional

from src.parsed_line import ParsedLine
from src.exceptions import PassError


class Parser:
    @staticmethod
    def parse_line(line: str) -> Optional[ParsedLine]:
        line = line.strip()
        if not line:
            return None

        label = None
        instruction_part = line

        split_match = re.search(r':(?=(?:[^"]*"[^"]*")*[^"]*$)', line)

        if split_match:
            label_part = line[:split_match.start()].strip()
            instruction_part = line[split_match.end():].strip()

            if label_part:
                Parser._validate_identifier(label_part, "Метка")
                label = label_part
            else:
                raise PassError("Обнаружено двоеточие, но текст метки отсутствует")

        tokens = re.findall(r'(?:[^\s"]+|"[^"]*")+', instruction_part)

        if not tokens:
            if label:
                raise PassError(f"Строка {line} не содержит МКОП")
            return None

        mkop = tokens[0]
        Parser._validate_identifier(mkop, "МКОП")
        args = tokens[1:]
        if args and args[0] == "MACRO":
            if label:
                raise PassError("Нельзя назначать метку макросу")
            return ParsedLine(mkop, args[0], args[1:], line)
        if args and args[0] == "START":
            if label:
                raise PassError("Нельзя назначать метку директиве START")
            return ParsedLine(mkop, args[0], args[1:], line)
        return ParsedLine(label, mkop, args, line)

    @staticmethod
    def _validate_identifier(ident: str, context: str):
        """Проверка: только буквы и цифры, начинается с буквы."""
        if not ident:
            raise PassError(f"{context} не может быть пустой")

        if not re.match(r'^[a-zA-Z][a-zA-Z0-9]*$', ident):
            raise PassError(
                f"{context} '{ident}' некорректна. "
                "Должна начинаться с буквы и содержать только буквы и цифры."
            )
```

## File: repomix.config.json
```json
{
  "$schema": "https://repomix.com/schemas/latest/schema.json",
  "input": {
    "maxFileSize": 52428800
  },
  "output": {
    "filePath": "code-course.md",
    "style": "markdown",
    "parsableStyle": false,
    "fileSummary": true,
    "directoryStructure": true,
    "files": true,
    "removeComments": false,
    "removeEmptyLines": false,
    "compress": false,
    "topFilesLength": 5,
    "showLineNumbers": false,
    "truncateBase64": false,
    "copyToClipboard": false,
    "includeFullDirectoryStructure": false,
    "tokenCountTree": false,
    "git": {
      "sortByChanges": true,
      "sortByChangesMaxCommits": 100,
      "includeDiffs": false,
      "includeLogs": false,
      "includeLogsCount": 50
    }
  },
  "include": [],
  "ignore": {
    "useGitignore": true,
    "useDefaultPatterns": true,
    "customPatterns": []
  },
  "security": {
    "enableSecurityCheck": true
  },
  "tokenCount": {
    "encoding": "o200k_base"
  }
}
```

## File: ui.py
```python
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

from src.exceptions import PassError
from src.macro_processor import MacroProcessor


class MainWindow:
    macro_processor: MacroProcessor

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Макропроцессор")
        self.root.resizable(False, False)
        # Устанавливаем базовый адекватный размер (если пользователь решит свернуть из полноэкранного)
        self.root.geometry("1200x800")

        # Правильный способ развернуть окно (максимизировать)
        try:
            # Для Linux (GNOME, KDE и т.д.)
            self.root.attributes('-zoomed', True)
        except tk.TclError:
            # Для Windows
            self.root.state('zoomed')

        self.setup_ui()

    def setup_ui(self):
        main_frame = tk.Frame(self.root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(2, weight=1)
        main_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=0)

        # --- КОЛОНКА 1: Исходный код ---
        col1 = tk.LabelFrame(main_frame, text="Исходный код")
        col1.grid(row=0, column=0, sticky="nsew", padx=5)

        # Фрейм для кнопок загрузки/сохранения исходника
        source_btns_frame = tk.Frame(col1)
        source_btns_frame.pack(fill=tk.X, padx=5, pady=2)

        self.btn_load_source = tk.Button(source_btns_frame, text="Загрузить",
                                         command=self.load_file)
        self.btn_load_source.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                  padx=(0, 2))

        # 4. Кнопка "Сохранить" для исходного кода
        self.btn_save_source = tk.Button(source_btns_frame, text="Сохранить",
                                         command=self.save_source_file)
        self.btn_save_source.pack(side=tk.LEFT, fill=tk.X, expand=True,
                                  padx=(2, 0))

        self.source_text = scrolledtext.ScrolledText(col1,
                                                     font=("Consolas", 10))
        self.source_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- КОЛОНКА 2: Ассемблерный код ---
        col2 = tk.LabelFrame(main_frame, text="Ассемблерный код")
        col2.grid(row=0, column=1, sticky="nsew", padx=5)

        self.btn_save_asm = tk.Button(col2, text="Сохранить",
                                      command=self.save_asm_file)
        self.btn_save_asm.pack(fill=tk.X, padx=5, pady=2)

        self.asm_text = scrolledtext.ScrolledText(col2, font=("Consolas", 10),
                                                  state=tk.DISABLED,
                                                  bg="#f0f0f0")
        self.asm_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- КОЛОНКА 3: Таблицы ---
        col3 = tk.Frame(main_frame)
        col3.grid(row=0, column=2, sticky="nsew", padx=5)

        tmo_frame = tk.LabelFrame(col3, text="ТМО")
        tmo_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        self.tmo_table = ttk.Treeview(tmo_frame, columns=("Name", "Body"),
                                      show="headings")
        self.tmo_table.heading("Name", text="Имя макроса")
        self.tmo_table.heading("Body", text="Тело макроса")
        self.tmo_table.pack(fill=tk.BOTH, expand=True)

        vars_frame = tk.LabelFrame(col3, text="Таблица глобальных переменных")
        vars_frame.pack(fill=tk.BOTH, expand=True)

        self.vars_table = ttk.Treeview(vars_frame, columns=("Name", "Value"),
                                       show="headings")
        self.vars_table.heading("Name", text="Имя")
        self.vars_table.heading("Value", text="Значение")
        self.vars_table.pack(fill=tk.BOTH, expand=True)

        # --- НИЖНЯЯ ПАНЕЛЬ: Управление и Ошибки ---
        bottom_frame = tk.Frame(main_frame, pady=10)
        bottom_frame.grid(row=1, column=0, columnspan=3, sticky="ew")

        btns_subframe = tk.Frame(bottom_frame)
        btns_subframe.pack(side=tk.LEFT)

        self.first_pass_button = tk.Button(btns_subframe, text="1 проход", width=12, command=self.run_pass1)
        self.first_pass_button.pack(side=tk.LEFT, padx=2)
        self.second_pass_button = (
            tk.Button(btns_subframe, text="2 проход", width=12,
            command=self.run_pass2, state=tk.DISABLED)
        )
        self.second_pass_button.pack(side=tk.LEFT, padx=2)

        # Кнопка для удобной очистки всего (опционально, но полезно)
        self.repeat_button = tk.Button(
            btns_subframe, text="Заново", width=15,
            command=self.repeat, state=tk.DISABLED
        )
        self.repeat_button.pack(side=tk.LEFT, padx=15)

        # 2. Панель ошибок изначально DISABLED (только для чтения)
        self.error_log = tk.Text(bottom_frame, height=4, bg="#fff0f0",
                                 font=("Arial", 9), state=tk.DISABLED)
        self.error_log.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(20, 0))

    def clear_tmo(self):
        for item in self.tmo_table.get_children():
            self.tmo_table.delete(item)

    def fill_tmo(self, macro_proc: MacroProcessor):
        self.clear_tmo()
        for name, body in macro_proc.macro_table.get_print_data():
            if len(body) > 0:
                self.tmo_table.insert("", "end", values=(name, body[0]))
            else:
                self.tmo_table.insert("", "end", values=(name, ))
            for line in body[1:]:
                self.tmo_table.insert("", "end", values=("", line))
    
    def fill_vars(self, macro_proc: MacroProcessor):
        self.clear_vars()
        for name, value in macro_proc.get_global_vars():
            self.vars_table.insert("", "end", values=(name, value))

    def fill_result_code(self, macro_proc: MacroProcessor):
        self.clear_asm()
        self.asm_text.config(state=tk.NORMAL)
        for line in macro_proc.get_result():
            self.asm_text.insert(tk.END, line + "\n")
        self.asm_text.config(state=tk.DISABLED)

    def clear_vars(self):
        for item in self.vars_table.get_children():
            self.vars_table.delete(item)

    def clear_asm(self):
        self.asm_text.config(state=tk.NORMAL)
        self.asm_text.delete(1.0, tk.END)
        self.asm_text.config(state=tk.DISABLED)

    def clear_errors(self):
        self.error_log.config(state=tk.NORMAL)
        self.error_log.delete(1.0, tk.END)
        self.error_log.config(state=tk.DISABLED)

    def clear_all(self):
        self.clear_tmo()
        self.clear_vars()
        self.clear_asm()
        self.clear_errors()

    def repeat(self):
        self.source_text.config(state=tk.NORMAL)
        self.clear_all()
        self.first_pass_button.config(state=tk.NORMAL)
        self.second_pass_button.config(state=tk.DISABLED)
        self.repeat_button.config(state=tk.DISABLED)

    def load_file(self):
        self.source_text.config(state=tk.NORMAL)
        self.repeat()
        path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("Assembly", "*.asm"),
                       ("All files", "*.*")])
        if path:
            with open(path, 'r', encoding='utf-8') as f:
                self.source_text.delete(1.0, tk.END)
                self.source_text.insert(tk.END, f.read())
            self.log_error(f"Файл {path} загружен.")

    def save_source_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt")
        if path:
            content = self.source_text.get(1.0, tk.END)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.log_error(f"Исходный код сохранен в {path}")
            messagebox.showinfo("Успех", "Исходный код сохранен")

    def save_asm_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".asm")
        if path:
            content = self.asm_text.get(1.0, tk.END)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.log_error(f"Ассемблерный код сохранен в {path}")
            messagebox.showinfo("Успех", "Ассемблерный код сохранен")

    def log_error(self, message):
        self.error_log.config(state=tk.NORMAL)
        self.error_log.insert(tk.END, f"> {message}\n")
        self.error_log.see(tk.END)
        self.error_log.config(state=tk.DISABLED)

    def run_pass1(self):
        self.clear_all()
        try:
            self.source_text.config(state=tk.DISABLED)
            self.macro_processor = MacroProcessor(self.source_text.get(1.0, tk.END).split("\n"))
            self.macro_processor.first_pass()
            self.first_pass_button.config(state=tk.DISABLED)
            self.repeat_button.config(state=tk.NORMAL)
            self.second_pass_button.config(state=tk.NORMAL)
        except PassError as ex:
            self.log_error(ex.get_msg())
            self.first_pass_button.config(state=tk.DISABLED)
            self.second_pass_button.config(state=tk.DISABLED)
            self.repeat_button.config(state=tk.NORMAL)
            raise
        except Exception as e:
            self.log_error(f"Неизвестная ошибка {e}")
            self.first_pass_button.config(state=tk.DISABLED)
            self.second_pass_button.config(state=tk.DISABLED)
            self.repeat_button.config(state=tk.NORMAL)
            raise
        finally:
            self.fill_tmo(self.macro_processor)

    def run_pass2(self):
        self.clear_all()
        macro_proc = self.macro_processor.copy()
        try:
            macro_proc.second_pass()
        except PassError as e:
            self.log_error(e.get_msg())
            raise
        except Exception as e:
            self.log_error(f"Неизвестная ошибка {e}")
            raise
        finally:
            self.first_pass_button.config(state=tk.DISABLED)
            self.second_pass_button.config(state=tk.DISABLED)
            self.repeat_button.config(state=tk.NORMAL)
            self.fill_tmo(macro_proc)
            self.fill_vars(macro_proc)
            self.fill_result_code(macro_proc)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = MainWindow()
    app.run()
```
