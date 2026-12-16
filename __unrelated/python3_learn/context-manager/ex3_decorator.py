# @contextmanager writes __enter__ / __exit__ for you from a generator:
#   code before yield = __enter__, the yielded value = `as`, code after yield = __exit__.
import contextlib
import time


@contextlib.contextmanager
def timer(label: str):
    result: dict[str, float] = {}
    start = time.perf_counter()
    try:
        yield result  # filled in on exit, so the caller can read it after the with block
    finally:
        # finally: without it, an error in the body would skip this line (no __exit__ cleanup)
        result["elapsed"] = time.perf_counter() - start
        print(f"{label}: {result['elapsed']:.3f}s")


with timer("sleep") as t:
    time.sleep(0.1)
assert t["elapsed"] >= 0.1

# The cleanup still runs when the body raises.
try:
    with timer("failing"):
        raise ValueError("boom")
except ValueError:
    print("caller caught ValueError")
