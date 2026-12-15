# `with X() as v:` calls X().__enter__() first, binds its return value to v,
# runs the body, then always calls __exit__(), even if the body raises.

from typing import Self

calls: list[str] = []


class Door:
    def __enter__(self) -> Self:
        calls.append("enter")
        return self  # `as` gets this; return self so the body can call methods on it

    def __exit__(self, exc_type, exc, tb) -> None:
        calls.append("exit")

    def greet(self) -> None:
        print("hello mahesh")
        calls.append("greet")


with Door() as foobar:
    foobar.greet()

print(calls)
assert calls == ["enter", "greet", "exit"]
