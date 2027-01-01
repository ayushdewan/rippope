import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    rows = data[2:]
    # For every letter, the columns where it stands in every row.
    places = [[[] for _ in range(n)] for _ in range(26)]
    for r, row in enumerate(rows):
        for j, c in enumerate(row):
            places[c - 65][r].append(j)
    bit = [1 << j for j in range(n)]
    out = []
    for letter in range(k):
        later = [0] * n  # later[a]: the columns b > a that already had the letter in one row with column a
        answer = "NO"
        for cols in places[letter]:
            mask = 0
            for j in reversed(cols):
                if later[j] & mask:
                    answer = "YES"
                    break
                later[j] |= mask
                mask |= bit[j]
            if answer == "YES":
                break
        out.append(answer)
    print("\n".join(out))


main()
