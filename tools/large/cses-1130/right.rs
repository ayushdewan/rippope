use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 1..n {
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut order = vec![1];
    let mut parent = vec![0; n + 1];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        for &v in &adj[u] {
            if v != parent[u] {
                parent[v] = u;
                order.push(v);
            }
        }
        i += 1;
    }
    let mut used = vec![false; n + 1];
    let mut ans = 0;
    for &u in order[1..].iter().rev() {
        let p = parent[u];
        if !used[u] && !used[p] {
            used[u] = true;
            used[p] = true;
            ans += 1;
        }
    }
    println!("{}", ans);
}
