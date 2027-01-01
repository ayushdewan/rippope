use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut data = text.split_ascii_whitespace().map(|t| t.parse::<i64>().unwrap());
    let mut next = move || data.next().unwrap() as usize;
    let n = next();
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
    let mut size = vec![1usize; n + 1];
    let mut total = 0;
    for &u in order[1..].iter().rev() {
        size[parent[u]] += size[u];
        total += size[u];
    }
    let mut answer = vec![0usize; n + 1];
    answer[1] = total;
    for &u in &order[1..] {
        answer[u] = answer[parent[u]] + n - 2 * size[u];
    }
    let words: Vec<String> = answer[1..].iter().map(|x| x.to_string()).collect();
    println!("{}", words.join(" "));
}
