def make_counter():
    count = 0                 # lives inside make_counter
    def inc():
        nonlocal count        # needed so inc can change count, not just read it
        count += 1
        return count
    return inc                # make_counter returns here, but count survives

c1 = make_counter()
c2 = make_counter()

print(c1(), c1(), c1())   # 1 2 3
print(c1(), c1(), c1())   # 1 2 3


print(c2())               # 1, because each closure has its own count

#assert c1() == 4
#assert c1.__closure__[0].cell_contents == 4   # the remembered variable, visible here