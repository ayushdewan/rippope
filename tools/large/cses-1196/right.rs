use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m, k) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
    let mut g = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        let c = it.next().unwrap() as u64;
        g[a].push((b, c));
    }
    let mut best: Vec<BinaryHeap<u64>> = (0..=n).map(|_| BinaryHeap::new()).collect();
    let mut visits = vec![0; n + 1];
    let mut heap = BinaryHeap::new();
    best[1].push(0);
    heap.push(Reverse((0u64, 1usize)));
    let mut out = String::new();
    let mut found = 0;
    while let Some(Reverse((d, u))) = heap.pop() {
        if visits[u] >= k {
            continue;
        }
        visits[u] += 1;
        if u == n {
            out += &d.to_string();
            out.push(' ');
            found += 1;
            if found == k {
                break;
            }
        }
        for &(v, w) in &g[u] {
            let x = d + w;
            if best[v].len() < k {
                best[v].push(x);
                heap.push(Reverse((x, v)));
            } else if x < *best[v].peek().unwrap() {
                best[v].pop();
                best[v].push(x);
                heap.push(Reverse((x, v)));
            }
        }
    }
    println!("{}", out);
}
