from src.macro import Macro


class MacroTable:
    _data: dict[str, Macro]

    def __init__(self):
        self._data = {}

    def has_macro(self, name: str) -> bool:
        return name in self._data

    def add_macro(self, name: str):
        self._data[name] = Macro(name)

    def get_macro(self, name: str) -> Macro:
        return self._data[name]

    def get_print_data(self) -> list[tuple[str, list[str]]]:
        result = []
        for name, obj in self._data.items():
            result.append((name, [line.get_source() for line in obj.body]))
        return result

    def copy(self) -> 'MacroTable':
        obj = MacroTable()
        for name, value in self._data.items():
            obj._data[name] = value.copy()
        return obj