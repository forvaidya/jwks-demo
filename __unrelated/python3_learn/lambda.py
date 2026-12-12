add = lambda a, b: a + b
area = lambda length, width: length * width
bigger = lambda x, y: x if x > y else y
full_name = lambda first, last: first + " " + last
mystring = lambda a,b: a + "::" + b
print(add(3, 4))                     # 7
print(area(5, 3))                    # 15
print(bigger(8, 12))                 # 12
print(full_name("Riya", "Sharma"))   # Riya Sharma
print(mystring("aa","bb"))