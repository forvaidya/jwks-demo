nums = [1, 2, 3, 4, 5, 6]

# map: double every number
doubled = list(map(lambda x: x * 2, nums))
print(doubled)    # [2, 4, 6, 8, 10, 12]

# filter: keep only the even numbers
evens = list(filter(lambda x: x % 2 == 0, nums))
print(evens)      # [2, 4, 6]

# Both together: square only the even numbers
sq_evens = list(map(lambda x: x * x, filter(lambda x: x % 2 == 0, nums)))
print(sq_evens)   # [4, 16, 36]