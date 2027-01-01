use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut data = text.split_ascii_whitespace().map(|t| t.parse::<i64>().unwrap());
    let mut next = move || data.next().unwrap() as usize;
    let n = next();
    let mut color = vec![0; n + 1];
    for i in 1..=n {
        color[i] = next();
    }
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
    // Small to large: the smaller set of colors is poured into the larger one.
    let mut sets = vec![std::collections::HashSet::new(); n + 1];
    let mut answer = vec![0usize; n + 1];
    for &u in order.iter().rev() {
        sets[u].insert(color[u]);
        answer[u] = sets[u].len();
        let p = parent[u];
        if p != 0 {
            let mut mine = std::mem::take(&mut sets[u]);
            if sets[p].len() < mine.len() {
                std::mem::swap(&mut sets[p], &mut mine);
            }
            sets[p].extend(mine);
        }
    }
    let words: Vec<String> = answer[1..].iter().map(|x| x.to_string()).collect();
    println!("{}", words.join(" "));
}
