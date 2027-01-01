use std::io::*;

fn main() {
    let mut input = String::new();
    stdin().read_to_string(&mut input).unwrap();
    let mut it = input.split_ascii_whitespace();
    let s = it.next().unwrap().as_bytes();
    let k: usize = it.next().unwrap().parse().unwrap();
    let n = s.len();
    let cap = 2 * n + 1;
    let mut next = vec![[0usize; 26]; cap];
    let mut link = vec![usize::MAX; cap];
    let mut len = vec![0usize; cap];
    let mut occ = vec![0usize; cap];
    let (mut size, mut last) = (1, 0);
    for &ch in s {
        let c = (ch - b'a') as usize;
        let cur = size;
        size += 1;
        len[cur] = len[last] + 1;
        occ[cur] = 1;
        let mut p = last;
        while p != usize::MAX && next[p][c] == 0 {
            next[p][c] = cur;
            p = link[p];
        }
        if p == usize::MAX {
            link[cur] = 0;
        } else {
            let q = next[p][c];
            if len[p] + 1 == len[q] {
                link[cur] = q;
            } else {
                let clone = size;
                size += 1;
                next[clone] = next[q];
                link[clone] = link[q];
                len[clone] = len[p] + 1;
                while p != usize::MAX && next[p][c] == q {
                    next[p][c] = clone;
                    p = link[p];
                }
                link[q] = clone;
                link[cur] = clone;
            }
        }
        last = cur;
    }
    let mut cnt = vec![0usize; n + 1];
    let mut order = vec![0usize; size];
    for i in 0..size {
        cnt[len[i]] += 1;
    }
    for i in 1..=n {
        cnt[i] += cnt[i - 1];
    }
    for i in (0..size).rev() {
        cnt[len[i]] -= 1;
        order[cnt[len[i]]] = i;
    }
    for i in (1..size).rev() {
        let u = order[i];
        occ[link[u]] += occ[u];
    }
    let mut out = String::new();
    for _ in 0..k {
        let mut u = 0;
        for &ch in it.next().unwrap().as_bytes() {
            u = next[u][(ch - b'a') as usize];
            if u == 0 {
                break;
            }
        }
        out.push_str(&format!("{}\n", if u == 0 { 0 } else { occ[u] }));
    }
    print!("{}", out);
}
