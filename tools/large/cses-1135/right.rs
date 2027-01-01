use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut data = text.split_ascii_whitespace().map(|t| t.parse::<i64>().unwrap());
    let mut next = move || data.next().unwrap() as usize;
    let n = next();
    let q = next();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..n - 1 {
        let a = next();
        let b = next();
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
    let mut depth = vec![0usize; n + 1];
    let mut size = vec![1usize; n + 1];
    let mut heavy = vec![0usize; n + 1];
    for &u in &order[1..] {
        depth[u] = depth[parent[u]] + 1;
    }
    for &u in order[1..].iter().rev() {
        let p = parent[u];
        size[p] += size[u];
        if heavy[p] == 0 || size[u] > size[heavy[p]] {
            heavy[p] = u;
        }
    }
    let mut head = vec![0usize; n + 1];
    for &u in &order {
        if head[u] == 0 {
            head[u] = u;
        }
        if heavy[u] != 0 {
            head[heavy[u]] = head[u];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut a = next();
        let mut b = next();
        let total = depth[a] + depth[b];
        while head[a] != head[b] {
            if depth[head[a]] < depth[head[b]] {
                b = parent[head[b]];
            } else {
                a = parent[head[a]];
            }
        }
        out.push_str(&(total - 2 * depth[a].min(depth[b])).to_string());
        out.push('\n');
    }
    print!("{}", out);
}
