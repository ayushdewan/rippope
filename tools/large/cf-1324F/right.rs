use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut best = vec![0i32; n + 1];
    for i in 1..=n {
        best[i] = if it.next().unwrap() == 1 { 1 } else { -1 };
    }
    let mut g = vec![vec![]; n + 1];
    for _ in 1..n {
        let u = it.next().unwrap();
        let v = it.next().unwrap();
        g[u].push(v);
        g[v].push(u);
    }
    let mut par = vec![0; n + 1];
    let mut order = vec![1];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        for &v in &g[u] {
            if v != par[u] {
                par[v] = u;
                order.push(v);
            }
        }
        i += 1;
    }
    for &u in order.iter().rev() {
        best[par[u]] += best[u].max(0);
    }
    let mut res = best.clone();
    for &u in &order[1..] {
        let up = res[par[u]] - best[u].max(0);
        res[u] = best[u] + up.max(0);
    }
    let out: Vec<String> = res[1..].iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
