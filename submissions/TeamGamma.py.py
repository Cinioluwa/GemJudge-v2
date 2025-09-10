nums =[0.0,1.0]

def modified_fibonacci(n: int) -> list[float]:
    for num in range(n):

        if num == 0 or num == 1:
            continue

        if (nums[-1])  % 9 == 0:
            nums[-1] = (nums[-1]*2.5)/1.5
        nums.append(nums[-1] + nums[-2])
        print(num)
        print(nums)

modified_fibonacci(10)