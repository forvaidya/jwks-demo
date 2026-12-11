from functools import reduce

nums = [1, 2, 3, 4, 5]

# Sum
total = reduce(lambda a, b: a + b, nums)
print(total)    # 15, worked out as ((((1+2)+3)+4)+5)

# Product
prod = reduce(lambda a, b: a * b, nums)
print(prod)     # 120

# Biggest number
biggest = reduce(lambda a, b: a if a > b else b, nums)
print(biggest)  # 5

# Join words into a sentence
words = ["I", "love", "Python"]
print(reduce(lambda a, b: a + " " + b, words))   # I love Python