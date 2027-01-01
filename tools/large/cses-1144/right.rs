use std::io::*;

fn add(tree: &mut [i32], mut i: usize, v: i32) {
    while i < tree.len() {
        tree[i] += v;
        i += i & i.wrapping_neg();
    }
}

fn sum(tree: &[i32], mut i: usize) -> i32 {
    let mut s = 0;
    while i > 0 {
        s += tree[i];
        i &= i - 1;
    }
    s
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let mut next = || it.next().unwrap();
    let n: usize = next().parse().unwrap();
    let q: usize = next().parse().unwrap();
    let mut p: Vec<u32> = (0..n).map(|_| next().parse().unwrap()).collect();
    let queries: Vec<(bool, u32, u32)> = (0..q)
        .map(|_| {
            let kind = next() == "!";
            let a = next().parse().unwrap();
            (kind, a, next().parse().unwrap())
        })
        .collect();
    let mut values = p.clone();
    values.extend(queries.iter().filter(|x| x.0).map(|x| x.2));
    values.sort_unstable();
    values.dedup();
    let id = |x: u32| values.partition_point(|&v| v < x) + 1;
    let mut tree = vec![0i32; values.len() + 1];
    for &x in &p {
        add(&mut tree, id(x), 1);
    }
    let mut out = String::new();
    for &(kind, a, b) in &queries {
        if kind {
            let k = a as usize - 1;
            add(&mut tree, id(p[k]), -1);
            p[k] = b;
            add(&mut tree, id(b), 1);
        } else {
            let r = values.partition_point(|&v| v <= b);
            let l = values.partition_point(|&v| v < a);
            out += &(sum(&tree, r) - sum(&tree, l)).to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
