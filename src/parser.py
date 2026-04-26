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
