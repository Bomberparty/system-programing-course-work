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
