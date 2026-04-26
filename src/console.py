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
