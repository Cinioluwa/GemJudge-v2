def modified_fibonacci(n: int):
    seq = [0,1]
    cn = 0
    while cn < n+1:
        if n == 0:
            return 0
        if n == 1:
            return 1
        seq.append(cn + seq[seq.index(cn-1)] + seq[seq.index(cn-2)] )
        cn+=1
    return seq

print(modified_fibonacci(3))