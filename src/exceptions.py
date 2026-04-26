class PassError(Exception):
    msg: str

    def __init__(self, msg: str) -> None:
        super().__init__(msg)
        self.msg = msg

    def get_msg(self) -> str:
        return self.msg
