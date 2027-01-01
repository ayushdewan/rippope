import sys

def main():
    s = sys.stdin.buffer.read().strip()
    letters = sorted(set(s))
    k = len(letters)
    if k == 1:
        print(len(s) * (len(s) + 1) // 2)
        return
    # The differences to the first letter's count, as digits of one large number.
    step = [0] * 128
    for i in range(1, k):
        step[letters[i]] = 1000003 ** (i - 1)
    step[letters[0]] = -sum(step)
    seen = {0: 1}
    get = seen.get
    key = total = 0
    for c in s:
        key += step[c]
        old = get(key, 0)
        total += old
        seen[key] = old + 1
    print(total)

main()
