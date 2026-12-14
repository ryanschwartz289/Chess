"""The exception every unfinished rule raises."""


class EngineTodo(NotImplementedError):
    """Raised until you replace a stub in engine/rules.py or engine/search.py."""

    def __init__(self, function: str, hint: str):
        self.function = function
        self.hint = hint
        where = "engine.search" if function == "choose_move" else "engine.rules"
        super().__init__(f"Implement {where}.{function} — {hint}")


def unfinished(function: str, hint: str) -> None:
    __tracebackhide__ = True
    raise EngineTodo(function, hint)
