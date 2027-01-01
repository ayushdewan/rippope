from shared import Dice, line

ID = "cses/1702"
SIZE = "100,000 nodes"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Slow: looking for every root in the inorder line by walking along it. One path 100,000 long that goes left seven times
    # out of eight, so the root is at the far end of its stretch, and right the eighth time, which catches a search from the back.
    # Every hundredth node of it also has a leaf on the other side.
    n, dice = 100000 // divisor, Dice(1702)
    pre, before, after = [], [], []
    used, step = 0, 0
    while used < n:
        right = step % 8 == 7
        leaf = step % 100 == 50 and used + 2 < n
        node = used
        used += 1
        pre.append(node)
        if right:
            if leaf:
                before.append([used, node])
                pre.append(used)
                used += 1
            else:
                before.append([node])
        elif leaf:
            # a right leaf comes after the whole left subtree in preorder
            after.append([node, used])
            used += 1
        else:
            after.append([node])
        step += 1
    pre += [a[1] for a in reversed(after) if len(a) > 1]
    inorder = [v for part in before for v in part] + [v for part in reversed(after) for v in part]
    shift = n * 3 // 7
    rank = {v: i for i, v in enumerate(pre)}
    name = lambda v: (rank[v] + shift) % n + 1
    return "\n".join([str(n), line(map(name, pre)), line(map(name, inorder))]) + "\n"
