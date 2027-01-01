use std::io::*;

#[derive(Clone, Copy, Default)]
struct Node {
    sum: i64,
    pref: i64,
    suff: i64,
    best: i64,
}

fn merge(a: Node, b: Node) -> Node {
    Node {
        sum: a.sum + b.sum,
        pref: a.pref.max(a.sum + b.pref),
        suff: b.suff.max(b.sum + a.suff),
        best: a.best.max(b.best).max(a.suff + b.pref),
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap() as usize;
    let size = n.next_power_of_two();
    let mut t = vec![Node::default(); 2 * size];
    for i in 0..n {
        let x = it.next().unwrap();
        let p = x.max(0);
        t[size + i] = Node { sum: x, pref: p, suff: p, best: p };
    }
    for i in (1..size).rev() {
        t[i] = merge(t[2 * i], t[2 * i + 1]);
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut l = it.next().unwrap() as usize - 1 + size;
        let mut r = it.next().unwrap() as usize + size;
        let mut left = Node::default();
        let mut right = Node::default();
        while l < r {
            if l & 1 == 1 {
                left = merge(left, t[l]);
                l += 1;
            }
            if r & 1 == 1 {
                r -= 1;
                right = merge(t[r], right);
            }
            l >>= 1;
            r >>= 1;
        }
        out += &merge(left, right).best.to_string();
        out.push('\n');
    }
    print!("{}", out);
}
