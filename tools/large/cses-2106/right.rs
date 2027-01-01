use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let s = text.trim().as_bytes();
    let n = s.len();
    let mut rank: Vec<usize> = s.iter().map(|&c| c as usize).collect();
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by_key(|&i| rank[i]);
    let mut half = 1;
    loop {
        let key: Vec<(usize, usize)> = (0..n).map(|i| (rank[i], if i + half < n { rank[i + half] + 1 } else { 0 })).collect();
        order.sort_by_key(|&i| key[i]);
        let mut kinds = 0;
        rank[order[0]] = 0;
        for w in 1..n {
            if key[order[w]] != key[order[w - 1]] {
                kinds += 1;
            }
            rank[order[w]] = kinds;
        }
        if kinds == n - 1 {
            break;
        }
        half *= 2;
    }
    let (mut best, mut at, mut k) = (0, 0, 0);
    for i in 0..n {
        if rank[i] == n - 1 {
            k = 0;
            continue;
        }
        let j = order[rank[i] + 1];
        while i + k < n && j + k < n && s[i + k] == s[j + k] {
            k += 1;
        }
        if k > best {
            best = k;
            at = i;
        }
        if k > 0 {
            k -= 1;
        }
    }
    if best == 0 {
        println!("-1");
    } else {
        println!("{}", &text.trim()[at..at + best]);
    }
}
