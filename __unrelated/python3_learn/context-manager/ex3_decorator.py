# @contextmanager writes __enter__ / __exit__ for you from a generator:
#   code before yield = __enter__, the yielded value = `as`, code after yield = __exit__.
import contextlib
import time


@contextlib.contextmanager
def timer(label: str):
    start = time.perf_counter()
    try:
        yield start
    finally:
        # finally: without it, an error in the body would skip this line (no __exit__ cleanup)
        print(f"{label}: {time.perf_counter() - start:.3f}s")


with timer("sleep") as t0:
    time.sleep(0.1)
assert t0 > 0

# The cleanup still runs when the body raises.
try:
    with timer("failing"):
        raise ValueError("boom")
except ValueError:
    print("caller caught ValueError")
