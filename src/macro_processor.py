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
        self.current_macro_args = None
        self.call_stack = []

        self.used_labels = []

        self.level = 0
        self.defined_labels = {}

    def copy(self):
        obj = MacroProcessor(self.source_code)
        obj.macro_table = self.macro_table.copy()
        return obj

    # ------------------------------------------------------------------
    # Вспомогательные методы для подстановки параметров
    # ------------------------------------------------------------------
    def _substitute_string(self, s: Optional[str]) -> Optional[str]:
        """Заменяет в строке s имя параметра на его значение,
        если строка целиком является именем параметра,
        или для формата 'ключ=значение' заменяет значение.
        """
        if s is None or not self.current_macro_args:
            return s

        # Полная замена строки как параметра
        if s in self.current_macro_args:
            return str(self.current_macro_args[s])

        # Обработка ключевого аргумента вида key=value
        if '=' in s:
            key, val = s.split('=', 1)
            if val in self.current_macro_args:
                val = str(self.current_macro_args[val])
            return f"{key}={val}"

        return s

    def _substitute_line(self, line: ParsedLine) -> ParsedLine:
        """Возвращает новую строку, в которой произведена подстановка параметров
        в метке, команде и аргументах.
        """
        new_label = self._substitute_string(line.get_label())
        new_cmd = self._substitute_string(line.get_command())
        new_args = [self._substitute_string(arg) for arg in line.get_args()]
        return ParsedLine(new_label, new_cmd, new_args, line.get_source())

    # ------------------------------------------------------------------
    # Разбор условия для AIF
    # ------------------------------------------------------------------
    def _parse_condition(self, tokens: list[str]) -> tuple[str, str, str]:
        if not tokens:
            raise PassError("Условие AIF не может быть пустым")
        if len(tokens) == 1:
            token = tokens[0]
            for op in IF_OPS.keys():
                if op in token:
                    parts = token.split(op, 1)
                    if len(parts) == 2:
                        return parts[0].strip(), op, parts[1].strip()
            raise PassError(f"Не удалось распознать условие: '{token}'")
        if len(tokens) == 3:
            left, op, right = tokens
            if op in IF_OPS:
                return left, op, right
            raise PassError(f"Неизвестный оператор: {op}")
        raise PassError(f"Неверный формат условия AIF: {' '.join(tokens)}")

    # ------------------------------------------------------------------
    # Обработка строки внутри макроса (второй проход, поддержка AGO/AIF)
    # ------------------------------------------------------------------
    def _process_inner_macro_line(self, line: ParsedLine, current_idx: int,
                                  body_list: list[ParsedLine],
                                  label_index_map: dict[str, int]) -> int | None:
        # Подстановка параметров в текущей строке
        line = self._substitute_line(line)

        cmd = line.get_command()
        # Обработка AGO
        if cmd == "AGO":
            if not self.level == 0:
                raise PassError("AGO допустим только внутри макроса (уровень 0)")
            args = line.get_args()
            if len(args) != 1:
                raise PassError("AGO требует один операнд - метку")
            label = args[0]
            if label not in label_index_map:
                raise PassError(f"Метка '{label}' не найдена в макросе")
            target = label_index_map[label]
            if target <= current_idx:
                raise PassError(f"Переход назад на метку '{label}' запрещён")
            return target

        # Обработка AIF
        if cmd == "AIF":
            if not self.level == 0:
                raise PassError("AIF допустим только внутри макроса (уровень 0)")
            args = line.get_args()
            if line.get_label():
                raise PassError("Нельзя указывать метку в AIF")
            if len(line.get_args()) < 4:
                raise PassError("Не хватает операндов в AIF")
            if len(line.get_args()) > 4:
                raise PassError("Слишком много операндов в AIF")
            left_raw, op, right_raw, label = line.get_args()
            if op not in IF_OPS:
                raise PassError(f"Неизвестный логический оператор {op}")

            # Вычисление левой части
            if FormatChecker.is_number(left_raw):
                left_val = int(left_raw)
            else:
                if left_raw not in self.global_vars:
                    raise PassError(f"Переменная '{left_raw}' не определена")
                left_val = self.global_vars[left_raw]
                if left_val is None:
                    raise PassError(f"Переменная '{left_raw}' не инициализирована")

            # Вычисление правой части
            if FormatChecker.is_number(right_raw):
                right_val = int(right_raw)
            else:
                if right_raw not in self.global_vars:
                    raise PassError(f"Переменная '{right_raw}' не определена")
                right_val = self.global_vars[right_raw]
                if right_val is None:
                    raise PassError(f"Переменная '{right_raw}' не инициализирована")

            condition = IF_OPS[op](left_val, right_val)
            if condition:
                if label not in label_index_map:
                    raise PassError(f"Метка '{label}' не найдена в макросе")
                target = label_index_map[label]
                if target <= current_idx:
                    raise PassError(f"Переход назад на метку '{label}' запрещён")
                return target
            return None

        # Обычная команда – передаём дальше
        self.__second_pass_process_row(line, is_inner=True)
        return None

    # ------------------------------------------------------------------
    # Первый проход
    # ------------------------------------------------------------------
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
        if self.macro_table.has_macro(line.get_label()):
            raise PassError(f"Невозможно объявить макрос: найден макрос с именем {line.get_label()}")

        self.macro_table.add_macro(line.get_label())
        macro = self.macro_table.get_macro(line.get_label())

        raw_args = line.get_args()
        cleaned_args = []
        for arg in raw_args:
            clean = arg.strip().strip(',')
            if clean:
                cleaned_args.append(clean)

        positional = []
        keyword = {}
        kw_section = False

        for arg in cleaned_args:
            if '=' in arg:
                kw_section = True
                parts = arg.split('=', 1)
                param_name = parts[0].strip()
                if len(parts) == 1 or not parts[1].strip():
                    raise PassError(f"Отсутствует значение для ключевого параметра '{param_name}'")
                default_value = parts[1].strip()
                if not FormatChecker.is_name(param_name):
                    raise PassError(f"Некорректное имя параметра макроса: '{param_name}'")
                if FormatChecker.is_keyword(param_name):
                    raise PassError(f"Имя параметра макроса зарезервировано: '{param_name}'")
                if param_name in positional:
                    raise PassError(f"Параметр '{param_name}' уже определён как позиционный")
                if param_name in keyword:
                    raise PassError(f"Параметр '{param_name}' указан несколько раз")
                keyword[param_name] = default_value
            else:
                if kw_section:
                    raise PassError("Позиционный параметр не может следовать за ключевым")
                param_name = arg
                if not FormatChecker.is_name(param_name):
                    raise PassError(f"Некорректное имя параметра макроса: '{param_name}'")
                if FormatChecker.is_keyword(param_name):
                    raise PassError(f"Имя параметра макроса зарезервировано: '{param_name}'")
                if param_name in positional:
                    raise PassError(f"Параметр '{param_name}' указан несколько раз")
                if param_name in keyword:
                    raise PassError(f"Параметр '{param_name}' уже определён как ключевой")
                positional.append(param_name)

        macro.positional_params = positional
        macro.keyword_defaults = keyword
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
        cmd = line.get_command()
        if cmd == "END":
            self.__process_end_first(line)
        elif cmd == "MACRO":
            self.__process_macro_first(line)
        elif cmd == "MEND":
            self.__process_mend_first(line)
        elif cmd in ("AIF", "AGO") and self.level == 0:
            raise PassError(f"Нельзя использовать {cmd} вне макроса")
        elif not is_inner and cmd and self.level == 0 and cmd in ('IF', 'ELSE', 'ENDIF'):
            raise PassError(f"Нельзя использовать директивы условной макрогенериции не внутри макроса")
        else:
            self.__process_other_first(line)

    # ------------------------------------------------------------------
    # Второй проход
    # ------------------------------------------------------------------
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
        cmd = line.get_command()
        if cmd == "MACRO":
            if self.if_stack:
                raise PassError("Не разрешается объявления макроса внутри IF-ELSE-ENDIF")
            self.level += 1
            return
        if cmd == 'MEND':
            self.level -= 1
            return
        if cmd == 'END':
            self.__process_end_first(line)
            self.result.append(line)
            return
        if self.level > 0:
            return

        if cmd in ("AIF", "AGO"):
            if is_inner:
                return
            else:
                raise PassError(f"Директива {cmd} допустима только внутри макроса")

        if cmd == "IF":
            return self.__process_if_second(line)
        if cmd == "ELSE":
            return self.__process_else(line)
        if cmd == "ENDIF":
            return self.__process_endif(line)
        if not self.__is_in_if_or_output():
            return

        if cmd == 'GLOBAL':
            return self.__process_global_second(line)
        if cmd == 'SET':
            return self.__process_set_second(line)
        if cmd == 'INC':
            return self.__process_inc_second(line)
        if self.macro_table.has_macro(cmd):
            return self.__process_call_second(line)
        self.__process_other_second(line)

    # ------------------------------------------------------------------
    # Обработка глобальных переменных
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Обработка вызова макроса (второй проход)
    # ------------------------------------------------------------------
    def __process_call_second(self, line: ParsedLine):
        if line.get_label():
            raise PassError("Нельзя использовать метки при макровызове")

        macro = self.macro_table.get_macro(line.get_command())
        if macro.name in self.call_stack:
            raise PassError("Обнаружена рекурсия")
        self.call_stack.append(macro.name)

        # 1. Получаем сырые аргументы вызова
        raw_args = line.get_args()
        cleaned_args = []
        for arg in raw_args:
            clean = arg.strip().strip(',')
            if clean:
                cleaned_args.append(clean)

        # 2. Подстановка параметров в аргументах (с учётом текущего контекста)
        substituted_args = []
        for arg in cleaned_args:
            substituted_args.append(self._substitute_string(arg))

        # 3. Разбор на позиционные и ключевые
        pos_call_args = []
        kw_call_args = {}
        kw_section = False

        for arg in substituted_args:
            if '=' in arg:
                kw_section = True
                parts = arg.split('=', 1)
                key = parts[0].strip()
                value = parts[1].strip() if len(parts) > 1 else ''
                if not value:
                    raise PassError(f"Некорректное значение ключевого параметра '{key}'")
                if not FormatChecker.is_name(key):
                    raise PassError(f"Некорректное имя ключевого параметра: '{key}'")
                if key in kw_call_args:
                    raise PassError(f"Параметр '{key}' указан несколько раз")
                kw_call_args[key] = value
            else:
                if kw_section:
                    raise PassError("Позиционный аргумент не может следовать за ключевым")
                pos_call_args.append(arg)

        # Проверка количества позиционных аргументов
        if len(pos_call_args) != len(macro.positional_params):
            raise PassError(f"Неверное количество позиционных аргументов: ожидалось {len(macro.positional_params)}, получено {len(pos_call_args)}")

        # 4. Формирование словаря значений параметров
        arg_values = {}
        for idx, param_name in enumerate(macro.positional_params):
            arg_values[param_name] = pos_call_args[idx]

        for kw_name, kw_val in kw_call_args.items():
            if kw_name not in macro.keyword_defaults:
                raise PassError(f"Неизвестный ключевой параметр: '{kw_name}'")
            if kw_name in arg_values:
                raise PassError(f"Параметр '{kw_name}' уже задан")
            arg_values[kw_name] = kw_val

        for kw_name, default_val in macro.keyword_defaults.items():
            if kw_name not in arg_values:
                arg_values[kw_name] = default_val

        # 5. Сохраняем контекст и устанавливаем новый
        old_macro_args = getattr(self, 'current_macro_args', None)
        self.current_macro_args = arg_values

        # 6. Работа с телом макроса (без предварительной подстановки)
        body = macro.body

        old_level = self.level
        old_current_labels = self.current_labels
        old_defined_labels = self.defined_labels.copy()
        old_used_labels = self.used_labels.copy()
        old_if_stack = self.if_stack.copy()

        self.current_labels = {}
        self.defined_labels = []
        self.used_labels = []
        self.level = 0
        self.if_stack = []

        # 6a. Первый проход: обработка вложенных макросов (MACRO/MEND)
        for inner_line in body:
            self.__preprocess_inner_line_second(inner_line)

        # 6b. Второй проход: сбор меток (с подстановкой) и генерация уникальных имён
        for inner_line in body:
            self.__preprocess_collect_label(inner_line)

        # 6c. Построение карты меток для переходов (AGO/AIF) – с подстановкой
        label_index_map = {}
        for idx, inner_line in enumerate(body):
            sub_line = self._substitute_line(inner_line)
            orig_label = sub_line.get_label()
            if orig_label and sub_line.get_command() not in ('AIF', 'AGO'):
                label_index_map[orig_label] = idx

        # 6d. Основной цикл выполнения с поддержкой переходов
        idx = 0
        while idx < len(body):
            line_to_exec = body[idx]
            new_idx = self._process_inner_macro_line(line_to_exec, idx, body, label_index_map)
            if new_idx is not None:
                idx = new_idx
            else:
                idx += 1

        # Проверка сбалансированности условных блоков
        if len(self.if_stack):
            raise PassError("Не найден ENDIF")
        for used_label in self.used_labels:
            if used_label not in self.defined_labels:
                raise PassError(f"Обнаружено использование необъявленной метки {used_label}")

        # 7. Восстановление контекста
        self.used_labels = old_used_labels
        self.if_stack = old_if_stack
        self.level = old_level
        self.current_labels = old_current_labels
        self.defined_labels = old_defined_labels
        self.used_labels = old_used_labels
        self.current_macro_args = old_macro_args
        self.call_stack.pop()

    # ------------------------------------------------------------------
    # Вспомогательные методы для обработки тела макроса
    # ------------------------------------------------------------------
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
        # Подставляем параметры в метку, чтобы правильно генерировать уникальное имя
        sub_line = self._substitute_line(line)
        label = sub_line.get_label()
        if not label:
            return
        if label in self.current_labels:
            return
        count = self.label_counters.get(label, 0) + 1
        self.label_counters[label] = count
        self.current_labels[label] = f"{label}_GENERATED_{count}"

    # ------------------------------------------------------------------
    # Обработка обычных (нема́кросных) инструкций
    # ------------------------------------------------------------------
    def __process_other_second(self, line: ParsedLine):
        # Перед обработкой применяем подстановку параметров
        line = self._substitute_line(line)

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
            if arg.startswith('"') and arg.endswith('"'):
                args.append(arg)
                continue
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
                # ---- ИСПРАВЛЕНИЕ: проверка, что операнд является числом ----
                if not FormatChecker.is_number(arg):
                    raise PassError(f"Недопустимый операнд: '{arg}' (не число, не переменная, не метка)")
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

    # ------------------------------------------------------------------
    # Получение результата
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Обработка IF-ELSE-ENDIF
    # ------------------------------------------------------------------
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
        return self.if_stack[-1][1] is True