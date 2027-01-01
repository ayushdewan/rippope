use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace().map(|w| w.parse::<usize>().unwrap());
    let n = words.next().unwrap();
    let k = words.next().unwrap();
    if k >= n {
        println!("0");
        return;
    }
    let mut near = vec![Vec::new(); n + 1];
    for _ in 1..n {
        let a = words.next().unwrap();
        let b = words.next().unwrap();
        near[a].push(b);
        near[b].push(a);
    }
    let mut parent = vec![0; n + 1];
    let mut order = vec![1];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        for &v in &near[u] {
            if v != parent[u] {
                parent[v] = u;
                order.push(v);
            }
        }
        i += 1;
    }
    // depths[u][len - 1 - d] is the number of nodes d edges below u
    let mut depths: Vec<Vec<u32>> = vec![Vec::new(); n + 1];
    let mut found = 0u64;
    for &u in order.iter().rev() {
        let mut mine: Vec<u32> = Vec::new();
        for &c in &near[u] {
            if c == parent[u] {
                continue;
            }
            let mut other = std::mem::take(&mut depths[c]);
            other.push(0);
            if mine.is_empty() {
                mine = other;
                *mine.last_mut().unwrap() = 1;
                if k < mine.len() {
                    found += mine[mine.len() - 1 - k] as u64;
                }
                continue;
            }
            if mine.len() < other.len() {
                std::mem::swap(&mut mine, &mut other);
            }
            let (long, short) = (mine.len(), other.len());
            for d in 0..short.min(k + 1) {
                if k - d < long {
                    found += other[short - 1 - d] as u64 * mine[long - 1 - (k - d)] as u64;
                }
            }
            for d in 0..short {
                mine[long - 1 - d] += other[short - 1 - d];
            }
        }
        if mine.is_empty() {
            mine.push(1);
        }
        depths[u] = mine;
    }
    println!("{}", found);
}
