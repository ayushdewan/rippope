import sys

SIZE = 600


def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    s = data[2].decode()
    parts = [s[i:i + SIZE] for i in range(0, n, SIZE)]
    most = 3 * len(parts) + 10

    def cut(at):
        """The index of the part that starts after `at` letters, splitting one if needed."""
        i = 0
        for part in parts:
            k = len(part)
            if at < k:
                if at:
                    parts[i] = part[:at]
                    i += 1
                    parts.insert(i, part[at:])
                return i
            at -= k
            i += 1
        return i

    it = iter(map(int, data[3:]))
    for a, b in zip(it, it):
        i = cut(a - 1)
        j = cut(b)
        moved = "".join(parts[i:j])
        del parts[i:j]
        if parts and len(parts[-1]) + len(moved) <= SIZE:
            parts[-1] += moved
        else:
            parts.append(moved)
        # small neighbours in front are joined again
        if 0 < i < len(parts) and len(parts[i - 1]) + len(parts[i]) <= SIZE:
            parts[i - 1:i + 1] = [parts[i - 1] + parts[i]]
        if len(parts) > most:
            s = "".join(parts)
            parts[:] = [s[k:k + SIZE] for k in range(0, n, SIZE)]
    print("".join(parts))


main()
