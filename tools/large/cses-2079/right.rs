use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 1..n {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut parent = vec![0; n + 1];
    let mut order = vec![1];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        i += 1;
        for &v in &adj[u] {
            if v != parent[u] {
                parent[v] = u;
                order.push(v);
            }
        }
    }
    let mut size = vec![1; n + 1];
    let mut heavy = vec![0; n + 1];
    for &u in order.iter().rev() {
        let p = parent[u];
        size[p] += size[u];
        heavy[p] = heavy[p].max(size[u]);
    }
    for u in 1..=n {
        if heavy[u] <= n / 2 && n - size[u] <= n / 2 {
            println!("{}", u);
            return;
        }
    }
}
