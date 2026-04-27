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