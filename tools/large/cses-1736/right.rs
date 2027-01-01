use std::fmt::Write;
use std::io::Read;

fn add(tree: &mut [[i64; 3]], mut i: usize, v: [i64; 3]) {
    while i < tree.len() {
        for k in 0..3 {
            tree[i][k] += v[k];
        }
        i += i & i.wrapping_neg();
    }
}

// Twice what was added to the first x positions.
fn prefix(tree: &[[i64; 3]], x: usize) -> i64 {
    let mut sum = [0i64; 3];
    let mut i = x;
    while i > 0 {
        for k in 0..3 {
            sum[k] += tree[i][k];
        }
        i &= i - 1;
    }
    let x = x as i64;
    (sum[0] * x + sum[1]) * x + sum[2]
}

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|w| w.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap();
    let mut begin = vec![0i64; n + 1];
    for i in 1..=n {
        begin[i] = begin[i - 1] + it.next().unwrap();
    }
    let mut tree = vec![[0i64; 3]; n + 1];
    let mut out = String::new();
    for _ in 0..q {
        let kind = it.next().unwrap();
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        let (l, r) = (a as usize, b as usize);
        if kind == 1 {
            let u = 3 - 2 * a;
            let v = (a - 1) * (a - 2);
            let len = b - a + 1;
            add(&mut tree, l, [1, u, v]);
            add(&mut tree, r + 1, [-1, -u, len * (len + 1) - v]);
        } else {
            let added = (prefix(&tree, r) - prefix(&tree, l - 1)) / 2;
            writeln!(out, "{}", begin[r] - begin[l - 1] + added).unwrap();
        }
    }
    print!("{}", out);
}
