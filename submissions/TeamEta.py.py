"""
Modified Fibonacci Sequence Generator

Write a function modified_fibonacci(n: int) -> list[float] that returns the first n terms
of a Fibonacci sequence modified as follows:

- Start with 0 and 1.
- Each term after is the sum of the previous two terms.
- Every 9th term (1-based) is multiplied by 2.5 and then divided by 1.5.
- The modified 9th term is used in the calculation of subsequent terms.
- Return all terms as floats.
- If n <= 0, return an empty list.

Examples:
n=10 => [0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0, 48.0]
"""

def modified_fibonacci(n: int) -> list[float]:
    to = 2
    number = [0.0, 1.0]
    for i in range(n-1):
           new_number = number[i-1] + number[i]
           number.append(new_number)
        if i == 9:
            new = (number[i-1] * 2.5) / 1.5
    return number

print(modified_fibonacci(10))