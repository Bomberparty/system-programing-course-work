from src.parsed_line import ParsedLine


class Macro:
    name: str
    body: list[ParsedLine]
    args: list[str]

    def __init__(self, name: str):
        self.name = name
        self.body = []
        self.args = []

    def add_line(self, line: ParsedLine):
        self.body.append(line)

    def copy(self) -> 'Macro':
        obj = Macro(self.name)
        obj.body = [line.copy() for line in self.body]
        return obj

