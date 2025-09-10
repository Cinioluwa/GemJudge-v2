def mod_fib(n: int):
    if n == 1:
        return float(0)
    if n == 2:
        return float(1)

    else:
        base_term =mod_fib(n - 1) + mod_fib(n - 2)
        if n % 9  == 0:
            return float((base_term * 2.5) / 1.5)
        return float(base_term)

def modified_fibonacci(n: int) -> list[float]:
    list_nums = []
    for i in range(n):
        list_nums.append(mod_fib(i + 1))

    return  list_nums
# print(mod_fib(10))
n = int(input("Enter the number of terms: "))

print(modified_fibonacci(9))
