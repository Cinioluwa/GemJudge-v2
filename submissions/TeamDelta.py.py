# print("Hello Anscensioners")

def modified_fibonacci(n):

    seq = []
    count = 0
    def help_f(n):
        if n == 1:
            return 0

        if n <= 2:
            return 1

        else:
            return help_f(n - 1) + help_f(n -2)
    for i in range(1,n+1):
        count += 1
        if count == 9:
            seq.append(float(help_f(i) *2.5 /1.5))
        else:
            seq.append(float(help_f(i)))

    return(seq)

print(modified_fibonacci(10))