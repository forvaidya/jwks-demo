def round2(fn):
    def wrapper(*args, **kwargs):
        return round(fn(*args, **kwargs), 2)
    return wrapper

@round2
def my_div(a, b):
    return a / b



@round2
def my_mult(a, b):
    return a * b




