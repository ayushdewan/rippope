use std::io::Read;

fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m) = (it.next().unwrap(), it.next().unwrap());
    let mut g = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        g[a].push(b);
        g[b].push(a);
    }
    let mut parent = vec![usize::MAX; n + 1];
    parent[1] = 0;
    let mut queue = vec![1];
    let mut h = 0;
    while h < queue.len() {
        let u = queue[h];
        h += 1;
        for &v in &g[u] {
            if parent[v] == usize::MAX {
                parent[v] = u;
                queue.push(v);
            }
        }
    }
    if parent[n] == usize::MAX {
        println!("IMPOSSIBLE");
        return;
    }
    let mut path = Vec::new();
    let mut u = n;
    while u != 0 {
        path.push(u.to_string());
        u = parent[u];
    }
    path.reverse();
    println!("{}\n{}", path.len(), path.join(" "));
}
