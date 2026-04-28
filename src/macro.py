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