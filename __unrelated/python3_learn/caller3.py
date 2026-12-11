#from  funcs3 import round2, my_div, my_mult
import funcs3



#print(funcs3.my_mult(1.111,2.111))

@funcs3.round2
def new_mult(a, b):
    return a * b

print(new_mult(1.111,2.111))

print(dir(funcs3.my_mult))
