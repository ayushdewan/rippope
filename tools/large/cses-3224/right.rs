use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap();
    let a: Vec<usize> = it.collect();
    let mut vals = a.clone();
    vals.sort_unstable();
    vals.dedup();
    let id: Vec<usize> = a.iter().map(|v| vals.binary_search(v).unwrap()).collect();
    let mut cnt = vec![0usize; vals.len()];
    let mut heap = BinaryHeap::new();
    let mut out = String::new();
    for i in 0..n {
        let u = id[i];
        cnt[u] += 1;
        heap.push((cnt[u], Reverse(u)));
        if i >= k {
            let v = id[i - k];
            cnt[v] -= 1;
            if cnt[v] > 0 {
                heap.push((cnt[v], Reverse(v)));
            }
        }
        if i + 1 >= k {
            loop {
                let &(c, Reverse(w)) = heap.peek().unwrap();
                if cnt[w] == c {
                    out += &vals[w].to_string();
                    out.push(' ');
                    break;
                }
                heap.pop();
            }
        }
    }
    println!("{}", out);
}
