import sys

# Every array is a list of blocks and a list of their sums. A copy shares both until one of the two is changed.
SIZE = 400


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, q = next(data), next(data)
    values = [next(data) for _ in range(n)]
    blocks = [values[i:i + SIZE] for i in range(0, n, SIZE)]
    arrays = [(blocks, [sum(b) for b in blocks])]
    out = []
    for _ in range(q):
        kind = next(data)
        k = next(data) - 1
        if kind == 1:
            a, x = next(data) - 1, next(data)
            blocks, sums = arrays[k]
            blocks, sums = blocks[:], sums[:]
            i, j = divmod(a, SIZE)
            block = blocks[i][:]
            sums[i] += x - block[j]
            block[j] = x
            blocks[i] = block
            arrays[k] = (blocks, sums)
        elif kind == 2:
            a, b = next(data) - 1, next(data)
            blocks, sums = arrays[k]
            i, s = divmod(a, SIZE)
            j, t = divmod(b, SIZE)
            total = sum(sums[i:j]) - sum(blocks[i][:s])
            if t:
                total += sum(blocks[j][:t])
            out.append(total)
        else:
            arrays.append(arrays[k])
    print("\n".join(map(str, out)))


main()
