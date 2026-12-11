from functools import partial

def multiply(a, b):
    return a * b

# Fix the first number to make each "table"
table_of_2 = partial(multiply, 2)
table_of_5 = partial(multiply, 5)

print(table_of_2(3))    # 2 × 3 = 6
print(table_of_5(4))    # 5 × 4 = 20

# Recite the whole table of 2
for i in range(1, 11):
    print(f"2 x {i} = {table_of_2(i)}")

assert table_of_2(7) == 14
assert table_of_5(10) == 50