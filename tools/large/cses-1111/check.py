import sys

def fail():
    sys.exit(1)

def main():
    try:
        s_tokens = open(sys.argv[1]).read().split()
        exp_tokens = open(sys.argv[2]).read().split()
        act_tokens = open(sys.argv[3]).read().split()
    except Exception:
        fail()
    if len(s_tokens) != 1 or len(exp_tokens) != 1 or len(act_tokens) != 1:
        fail()
    s = s_tokens[0]
    exp = exp_tokens[0]
    act = act_tokens[0]
    if len(act) != len(exp):
        fail()
    if act != act[::-1]:
        fail()
    if act not in s:
        fail()
    sys.exit(0)

if __name__ == "__main__":
    main()
