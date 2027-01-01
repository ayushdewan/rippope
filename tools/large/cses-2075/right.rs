use std::fmt::Write;
use std::io::*;

#[derive(Clone, Copy, Default)]
struct Node {
    l: usize,
    r: usize,
    p: usize,
    size: usize,
    flip: bool,
}

fn down(t: &mut [Node], u: usize) {
    if t[u].flip {
        let (a, b) = (t[u].l, t[u].r);
        t[u].l = b;
        t[u].r = a;
        t[u].flip = false;
        t[a].flip ^= true;
        t[b].flip ^= true;
    }
}

fn rotate(t: &mut [Node], x: usize) {
    let p = t[x].p;
    let g = t[p].p;
    let b;
    if t[p].l == x {
        b = t[x].r;
        t[p].l = b;
        t[x].r = p;
    } else {
        b = t[x].l;
        t[p].r = b;
        t[x].l = p;
    }
    t[b].p = p;
    t[p].p = x;
    t[x].p = g;
    if g != 0 {
        if t[g].l == p {
            t[g].l = x;
        } else {
            t[g].r = x;
        }
    }
    let s = t[p].size;
    t[p].size = s - t[x].size + if b != 0 { t[b].size } else { 0 };
    t[x].size = s;
}

fn splay(t: &mut [Node], x: usize) {
    while t[x].p != 0 {
        let p = t[x].p;
        let g = t[p].p;
        if g != 0 {
            let same = (t[g].l == p) == (t[p].l == x);
            rotate(t, if same { p } else { x });
        }
        rotate(t, x);
    }
}

fn build(t: &mut [Node], a: &[usize]) -> usize {
    if a.is_empty() {
        return 0;
    }
    let mid = a.len() / 2;
    let u = a[mid];
    let l = build(t, &a[..mid]);
    let r = build(t, &a[mid + 1..]);
    t[u] = Node { l, r, p: 0, size: a.len(), flip: false };
    t[l].p = u;
    t[r].p = u;
    u
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let a: Vec<usize> = it.collect();
    let mut t = vec![Node::default(); n + 1];
    build(&mut t, &a);
    t[0] = Node::default();
    let mut out = String::new();
    let mut count = 0;
    let mut path = Vec::new();
    for i in 1..=n {
        path.clear();
        let mut u = i;
        while u != 0 {
            path.push(u);
            u = t[u].p;
        }
        for &u in path.iter().rev() {
            down(&mut t, u);
        }
        splay(&mut t, i);
        let (l, r) = (t[i].l, t[i].r);
        let d = if l != 0 { t[l].size + 1 } else { 1 };
        if d > 1 {
            count += 1;
            writeln!(out, "{} {}", i, i + d - 1).unwrap();
        }
        t[l].p = 0;
        t[r].p = 0;
        if l != 0 {
            let mut u = l;
            loop {
                down(&mut t, u);
                if t[u].l == 0 {
                    break;
                }
                u = t[u].l;
            }
            splay(&mut t, u);
            t[u].flip ^= true;
            down(&mut t, u);
            t[u].r = r;
            t[r].p = u;
            t[u].size += if r != 0 { t[r].size } else { 0 };
        }
    }
    println!("{}", count);
    print!("{}", out);
}
