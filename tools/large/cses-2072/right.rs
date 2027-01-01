use std::io::*;

#[derive(Clone, Copy)]
struct Node {
    ch: u8,
    prio: u32,
    size: u32,
    l: u32,
    r: u32,
}

fn pull(t: &mut [Node], x: u32) {
    let n = t[x as usize];
    t[x as usize].size = 1 + t[n.l as usize].size + t[n.r as usize].size;
}

fn split(t: &mut [Node], x: u32, k: u32) -> (u32, u32) {
    if x == 0 {
        return (0, 0);
    }
    let n = t[x as usize];
    let left = t[n.l as usize].size;
    if left >= k {
        let (a, b) = split(t, n.l, k);
        t[x as usize].l = b;
        pull(t, x);
        (a, x)
    } else {
        let (a, b) = split(t, n.r, k - left - 1);
        t[x as usize].r = a;
        pull(t, x);
        (x, b)
    }
}

fn merge(t: &mut [Node], a: u32, b: u32) -> u32 {
    if a == 0 || b == 0 {
        return a + b;
    }
    if t[a as usize].prio > t[b as usize].prio {
        let m = merge(t, t[a as usize].r, b);
        t[a as usize].r = m;
        pull(t, a);
        a
    } else {
        let m = merge(t, a, t[b as usize].l);
        t[b as usize].l = m;
        pull(t, b);
        b
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace();
    let n: usize = words.next().unwrap().parse().unwrap();
    let m: usize = words.next().unwrap().parse().unwrap();
    let s = words.next().unwrap().as_bytes();
    let mut t = vec![Node { ch: 0, prio: 0, size: 0, l: 0, r: 0 }; n + 1];
    let mut seed = 0x9e3779b97f4a7c15u64;
    let mut root = 0;
    for i in 0..n {
        seed ^= seed >> 12;
        seed ^= seed << 25;
        seed ^= seed >> 27;
        let prio = (seed.wrapping_mul(2685821657736338717) >> 32) as u32;
        t[i + 1] = Node { ch: s[i], prio, size: 1, l: 0, r: 0 };
        root = merge(&mut t, root, i as u32 + 1);
    }
    for _ in 0..m {
        let a: u32 = words.next().unwrap().parse().unwrap();
        let b: u32 = words.next().unwrap().parse().unwrap();
        let (first, rest) = split(&mut t, root, a - 1);
        let (cut, last) = split(&mut t, rest, b - a + 1);
        let joined = merge(&mut t, first, last);
        root = merge(&mut t, joined, cut);
    }
    let mut out = String::with_capacity(n + 1);
    let mut stack = Vec::new();
    let mut x = root;
    while x != 0 || !stack.is_empty() {
        while x != 0 {
            stack.push(x);
            x = t[x as usize].l;
        }
        let y = stack.pop().unwrap() as usize;
        out.push(t[y].ch as char);
        x = t[y].r;
    }
    println!("{}", out);
}
