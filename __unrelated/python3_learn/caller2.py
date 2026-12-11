import functools
import funcs as namma_utils

def logged(fn):
    @functools.wraps(fn)                  # keeps the original name and docstring
    def wrapper(*args, **kwargs):
        print(f"calling {fn.__name__}{args}")
        result = fn(*args, **kwargs)
        print(f"-> {result}")
        return result
    return wrapper

# Option 1: wrap a local copy; namma_utils.add stays unchanged
w_add = logged(namma_utils.add)
print(w_add(11, 23))

# Option 2: replace it in the module, so every caller through namma_utils gets the logging
namma_utils.add = logged(namma_utils.add)
print(namma_utils.add(11, 23))