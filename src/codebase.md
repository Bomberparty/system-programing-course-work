## File: macro.py
```python
from src.parsed_line import ParsedLine
from typing import Optional

class Macro:
    name: str
    body: list[ParsedLine]
    positional_params: list[str]
    keyword_defaults: dict[str, Optional[str]]

    def __init__(self, name: str):
        self.name = name
        self.body = []
        self.positional_params = []
        self.keyword_defaults = {}

    def add_line(self, line: ParsedLine):
        self.body.append(line)

    def copy(self) -> 'Macro':
        obj = Macro(self.name)
        obj.body = [line.copy() for line in self.body]
        obj.positional_params = self.positional_params.copy()
        obj.keyword_defaults = self.keyword_defaults.copy()
        return obj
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
        # self.root.resizable(False, False)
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

## File: __init__.py
```python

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
                param_val = parts[1].strip()
                if len(parts) == 1 or not param_val:
                    raise PassError(f"Отсутствует значение по умолчанию для ключевого параметра '{param_name}'")
                if not FormatChecker.is_number(param_val):
                    raise PassError(
                        f"Некорректное значение '{param_val}' ключевого параметра '{param_name}'. Можно только числа!"
                    )
                default_value = str(int(param_val))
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
    "filePath": "code-course-aftercle.md",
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

## File: console.py
```python
from src.exceptions import PassError
from src.macro_processor import MacroProcessor

import sys
import argparse
from src.exceptions import PassError
from src.macro_processor import MacroProcessor


def run_console_mode(input_file, output_file):
    # Установка значений по умолчанию
    input_file = input_file or "in.txt"
    output_file = output_file or "out.txt"

    lines = []
    macro_proc = None
    first_pass_done = False
    second_pass_done = False

    def load_lines():
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                return f.read().splitlines()
        except Exception as e:
            print(f"!!! Ошибка при чтении файла '{input_file}': {e}")
            return None

    menu = """
    === Меню управления макропроцессором ===
    1. Выполнить первый проход (Пересоздать процессор)
    2. Выполнить второй проход
    3. Распечатать исходный код
    4. Распечатать ТМО (Таблица Макроопределений)
    5. Распечатать таблицу глобальных переменных
    6. Распечатать итоговый ассемблерный код
    7. Сохранить результат в файл
    8. Выйти
    """

    while True:
        print(menu)
        choice = input("Выберите действие: ").strip()

        try:
            if choice == '1':
                # Пересоздаем объект при каждом первом проходе
                current_lines = load_lines()
                if current_lines is None: continue

                lines = current_lines
                macro_proc = MacroProcessor(lines)
                macro_proc.first_pass()

                first_pass_done = True
                second_pass_done = False  # Сбрасываем флаг второго прохода
                print(
                    f">>> [OK] Первый проход завершен. Объект MacroProcessor обновлен.")

            elif choice == '2':
                if not first_pass_done:
                    print(
                        "!!! Ошибка: Нельзя выполнить второй проход без первого.")
                    continue
                if second_pass_done:
                    print(
                        ">>> Сообщение: Второй проход уже был проведен ранее.")
                    continue

                macro_proc.second_pass()
                second_pass_done = True
                print(">>> [OK] Второй проход успешно завершен.")

            elif choice == '3':
                if not lines:
                    lines = load_lines()
                if lines:
                    print("\n--- Исходный код ---")
                    for idx, line in enumerate(lines, 1):
                        print(f"{idx:03} | {line}")

            elif choice == '4':
                if not first_pass_done:
                    print(
                        "!!! Ошибка: ТМО доступна только после первого прохода.")
                    continue
                print("\n--- ТМО (Таблица Макроопределений) ---")
                tmo = macro_proc.macro_table.get_print_data()
                for name, content in tmo:
                    print(f"Макрос: {name}\n{"\n".join(content)}\n{'-' * 20}")

            elif choice == '5':
                if not second_pass_done:
                    print(
                        "!!! Ошибка: Глобальные переменные доступны только после второго прохода.")
                    continue
                print("\n--- Таблица глобальных переменных ---")
                globals_table = getattr(macro_proc, 'global_vars', {})
                if not globals_table:
                    print("Таблица пуста.")
                for var, val in globals_table.items():
                    print(f"{var} = {val}")

            elif choice == '6':
                if not second_pass_done:
                    print(
                        "!!! Ошибка: Ассемблерный код доступен только после второго прохода.")
                    continue
                print("\n--- Итоговый ассемблерный код ---")
                for line in macro_proc.get_result():
                    print(line)

            elif choice == '7':
                if not second_pass_done:
                    print(
                        "!!! Ошибка: Нечего сохранять. Выполните второй проход.")
                    continue
                with open(output_file, 'w', encoding='utf-8') as f:
                    for line in macro_proc.get_result():
                        f.write(line + "\n")
                print(f">>> [УСПЕХ] Результат сохранен в '{output_file}'")

            elif choice == '8':
                print("Завершение работы.")
                break
            else:
                print("Неверный ввод. Выберите число от 1 до 8.")

        except PassError as e:
            print(f"\n[ОШИБКА ПРОХОДА]: {e.get_msg()}")
            # При ошибке сбрасываем флаги, так как состояние объекта невалидно
            first_pass_done = False
            second_pass_done = False
        except Exception as e:
            print(f"\n[КРИТИЧЕСКАЯ ОШИБКА]: {e}")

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
            print("\nЕсли запустить без аргументов, откроется графический интерфейс (GUI).")
            print("\nАргументы консольного режима:")
            print(
                "  -input_file <путь>    : Загрузить исходный код из указанного файла.")
            print(
                "                          (Если не указан, ввод будет запрошен из файла in.txt)")
            print(
                "  -output_file <путь>   : Сохранить результат ассемблирования в указанный файл.")
            print(
                "                          (Если не указан, результат выведется в файл out.txt)")
            print("  -help                 : Показать эту справку и выйти.")
        else:
            run_console_mode(args.input_file, args.output_file)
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
    "ENDIF",
    "AIF",
    "AGO"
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

