import sys

def main():
    data = sys.stdin.buffer.read().split()
    movies = sorted(zip(map(int, data[2::2]), map(int, data[1::2])))
    count = last = 0
    for end, start in movies:
        if start >= last:
            count += 1
            last = end
    print(count)

main()
