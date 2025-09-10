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
    out = [0.0,1.0]
    if n<= 0:
        return []
    for i in range(2,n):
        if i == 8:
            out.append((float(out[i-1]+float(out[i-2]))*float(2.5))/float(1.5))
        else:
            out.append(float(out[i-2]+out[i-1]))
    return out

print(modified_fibonacci(10))
