from src.parsed_line import ParsedLine


class Macro:
    name: str
    body: list[ParsedLine]
    params: dict[str, None | int | str]

    def __init__(self, name: str):
        self.name = name
        self.body = []
        self.params = {}

    def add_line(self, line: ParsedLine):
        self.body.append(line)

    def copy(self) -> 'Macro':
        obj = Macro(self.name)
        obj.body = [line.copy() for line in self.body]
        obj.params = self.params.copy()
        return obj