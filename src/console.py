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

