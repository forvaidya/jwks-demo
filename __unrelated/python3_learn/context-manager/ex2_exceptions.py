# __exit__(exc_type, exc, tb) gets the exception raised in the body (or three Nones).
# Return True: the exception is swallowed. Return False/None: it keeps propagating.
# https://docs.python.org/3/reference/datamodel.html#object.__exit__


from typing import Self


class Report:
    def __init__(self, swallow: bool) -> None:
        self.swallow = swallow
        self.seen: type[BaseException] | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.seen = exc_type
        print(f"__exit__ got: {exc_type.__name__ if exc_type else None}")
        return self.swallow


# 1. No error: __exit__ gets None.
with Report(swallow=False) as r:
    pass
assert r.seen is None

# 2. Error, swallowed: the code after the `with` keeps running.
with Report(swallow=True) as r:
    _ = 1 / 0  # deliberate ZeroDivisionError
assert r.seen is ZeroDivisionError
print("still running after swallowed error")

# 3. Error, not swallowed: __exit__ still runs, then the error reaches the caller.
caught = False
try:
    with Report(swallow=False) as r:
        raise KeyError("missing")
except KeyError:
    caught = True
    print("caller caught KeyError")
assert r.seen is KeyError
assert caught  # fails if swallow=True: the error never reaches the caller
