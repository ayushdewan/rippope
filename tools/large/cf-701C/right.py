def main():
    n = int(input())
    s = input().strip()
    kinds = len(set(s))
    count = dict.fromkeys(s, 0)
    have = left = 0
    best = n
    for r, c in enumerate(s):
        if count[c] == 0:
            have += 1
        count[c] += 1
        while have == kinds:
            best = min(best, r - left + 1)
            d = s[left]
            count[d] -= 1
            if count[d] == 0:
                have -= 1
            left += 1
    print(best)

main()
