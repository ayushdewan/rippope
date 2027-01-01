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
    let bfs = |start: usize| {
        let mut dist = vec![usize::MAX; n + 1];
        dist[start] = 0;
        let mut order = vec![start];
        let mut i = 0;
        while i < order.len() {
            let u = order[i];
            i += 1;
            for &v in &adj[u] {
                if dist[v] == usize::MAX {
                    dist[v] = dist[u] + 1;
                    order.push(v);
                }
            }
        }
        (order[i - 1], dist)
    };
    let (u, _) = bfs(1);
    let (v, _) = bfs(u);
    let (w, from_v) = bfs(v);
    let (_, from_w) = bfs(w);
    let answer: Vec<usize> = (0..=n).map(|i| if i == 0 { 0 } else { from_v[i].max(from_w[i]) }).collect();
    let words: Vec<String> = answer[1..].iter().map(|x| x.to_string()).collect();
    println!("{}", words.join(" "));
}
