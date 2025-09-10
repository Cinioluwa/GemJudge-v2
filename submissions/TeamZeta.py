def modified_fibonacci(n:int) -> list[float]:
    seq = [0.0, 1.0]
    if n== 1: return [0.0]
    elif n==2: return [1.0]
    else:
        for i in range(2,n-1):
            print(i)
            if i % 9 == 0:
                term = seq[i-1] + seq[i-2]
                term *= 2.5
                term /= 1.5
            else:
                seq.append(seq[i-1] + seq[i-2])
    return seq

print(modified_fibonacci(10))