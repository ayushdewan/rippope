import sys

def main():
    data = sys.stdin.buffer.read().split()
    heights = list(map(int, data[1:]))
    heights.append(0)
    stack = [-1]
    best = 0
    for i, h in enumerate(heights):
        while len(stack) > 1 and heights[stack[-1]] > h:
            top = heights[stack.pop()]
            area = top * (i - stack[-1] - 1)
            if area > best:
                best = area
        stack.append(i)
    print(best)

main()
