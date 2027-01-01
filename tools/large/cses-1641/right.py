import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, x = data[0], data[1]
    values = data[2:n + 2]
    order = sorted(range(n), key=values.__getitem__)
    a = [values[i] for i in order]
    for i in range(n - 2):
        l, r = i + 1, n - 1
        need = x - a[i]
        while l < r:
            s = a[l] + a[r]
            if s < need:
                l += 1
            elif s > need:
                r -= 1
            else:
                print(order[i] + 1, order[l] + 1, order[r] + 1)
                return
    print("IMPOSSIBLE")

main()
