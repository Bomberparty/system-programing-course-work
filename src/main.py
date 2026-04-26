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
