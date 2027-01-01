import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    pre = data[1:n + 1]
    pos = [0] * (n + 1)
    for i, v in enumerate(data[n + 1:]):
        pos[v] = i
    # node before the left part comes in preorder: it is its child there, otherwise the right child of the last one passed in inorder
    left = [0] * (n + 1)
    right = [0] * (n + 1)
    stack = [pre[0]]
    for v in pre[1:]:
        p = pos[v]
        if p < pos[stack[-1]]:
            left[stack[-1]] = v
        else:
            u = stack.pop()
            while stack and pos[stack[-1]] < p:
                u = stack.pop()
            right[u] = v
        stack.append(v)
    out = []
    todo = [pre[0]]
    while todo:
        u = todo.pop()
        out.append(u)
        if left[u]:
            todo.append(left[u])
        if right[u]:
            todo.append(right[u])
    out.reverse()
    print(" ".join(map(str, out)))

main()
