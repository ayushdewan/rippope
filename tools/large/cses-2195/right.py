import sys


def chain(points):
    hull = []
    for p in points:
        x, y = p
        while len(hull) > 1:
            ax, ay = hull[-2]
            bx, by = hull[-1]
            if (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= 0:
                break
            hull.pop()
        hull.append(p)
    return hull


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    points = sorted(zip(data[1::2], data[2::2]))
    found = sorted(set(chain(points)) | set(chain(points[::-1])))
    print(len(found))
    print("\n".join(f"{x} {y}" for x, y in found))


main()
