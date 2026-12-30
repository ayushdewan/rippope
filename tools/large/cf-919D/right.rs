use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let m: usize = it.next().unwrap().parse().unwrap();
    let s = it.next().unwrap().as_bytes();
    let mut g = vec![vec![]; n];
    let mut into = vec![0; n];
    for _ in 0..m {
        let x: usize = it.next().unwrap().parse().unwrap();
        let y: usize = it.next().unwrap().parse().unwrap();
        g[x - 1].push(y - 1);
        into[y - 1] += 1;
    }
    let mut dp = vec![[0i32; 26]; n];
    let mut order: Vec<usize> = (0..n).filter(|&i| into[i] == 0).collect();
    let mut best = 0;
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        i += 1;
        let c = (s[u] - b'a') as usize;
        dp[u][c] += 1;
        best = best.max(dp[u][c]);
        let d = dp[u];
        for &v in &g[u] {
            for c in 0..26 {
                dp[v][c] = dp[v][c].max(d[c]);
            }
            into[v] -= 1;
            if into[v] == 0 {
                order.push(v);
            }
        }
    }
    println!("{}", if order.len() < n { -1 } else { best });
}
