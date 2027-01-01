use std::io::*;

fn main() {
    let mut input = String::new();
    stdin().read_to_string(&mut input).unwrap();
    let mut it = input.split_ascii_whitespace();
    let s = it.next().unwrap().as_bytes();
    let k: usize = it.next().unwrap().parse().unwrap();
    let mut next: Vec<[usize; 26]> = vec![[0; 26]];
    let mut ends = Vec::with_capacity(k);
    for _ in 0..k {
        let p = it.next().unwrap().as_bytes();
        let mut u = 0;
        for &ch in p {
            let c = (ch - b'a') as usize;
            if next[u][c] == 0 {
                next[u][c] = next.len();
                next.push([0; 26]);
            }
            u = next[u][c];
        }
        ends.push((u, p.len()));
    }
    let size = next.len();
    let mut fail = vec![0usize; size];
    let mut order = vec![0usize];
    let mut head = 0;
    while head < order.len() {
        let u = order[head];
        head += 1;
        let f = fail[u];
        for c in 0..26 {
            let v = next[u][c];
            if v != 0 {
                fail[v] = if u == 0 { 0 } else { next[f][c] };
                order.push(v);
            } else if u != 0 {
                next[u][c] = next[f][c];
            }
        }
    }
    let never = s.len() + 1;
    let mut first = vec![never; size];
    let mut u = 0;
    for (i, &ch) in s.iter().enumerate() {
        u = next[u][(ch - b'a') as usize];
        if first[u] == never {
            first[u] = i + 1;
        }
    }
    for &v in order.iter().rev() {
        let f = fail[v];
        first[f] = first[f].min(first[v]);
    }
    let mut out = String::new();
    for (u, len) in ends {
        if first[u] == never {
            out.push_str("-1\n");
        } else {
            out.push_str(&format!("{}\n", first[u] + 1 - len));
        }
    }
    print!("{}", out);
}
