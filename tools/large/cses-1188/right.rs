use std::collections::{BTreeSet, BinaryHeap};
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let s = it.next().unwrap().as_bytes();
    let n = s.len();
    let m: usize = it.next().unwrap().parse().unwrap();
    let mut cuts: BTreeSet<usize> = (1..n).filter(|&i| s[i] != s[i - 1]).collect();
    cuts.insert(0);
    cuts.insert(n);
    let mut cnt = vec![0i32; n + 1];
    let mut heap = BinaryHeap::new();
    let mut last = 0;
    for &c in cuts.iter().skip(1) {
        cnt[c - last] += 1;
        heap.push(c - last);
        last = c;
    }
    let mut out = String::new();
    for _ in 0..m {
        let x: usize = it.next().unwrap().parse().unwrap();
        for p in [x - 1, x] {
            if p == 0 || p >= n {
                continue;
            }
            let was = cuts.remove(&p);
            let l = *cuts.range(..p).next_back().unwrap();
            let r = *cuts.range(p + 1..).next().unwrap();
            if was {
                cnt[p - l] -= 1;
                cnt[r - p] -= 1;
                cnt[r - l] += 1;
                heap.push(r - l);
            } else {
                cuts.insert(p);
                cnt[r - l] -= 1;
                cnt[p - l] += 1;
                cnt[r - p] += 1;
                heap.push(p - l);
                heap.push(r - p);
            }
        }
        while cnt[*heap.peek().unwrap()] == 0 {
            heap.pop();
        }
        out.push_str(&heap.peek().unwrap().to_string());
        out.push(' ');
    }
    println!("{}", out);
}
