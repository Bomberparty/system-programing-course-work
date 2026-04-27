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

