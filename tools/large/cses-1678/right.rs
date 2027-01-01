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
    }
    let mut color = vec![0u8; n + 1];
    let mut next = vec![0usize; n + 1];
    for start in 1..=n {
        if color[start] != 0 {
            continue;
        }
        color[start] = 1;
        let mut path = vec![start];
        while let Some(&u) = path.last() {
            if next[u] < g[u].len() {
                let v = g[u][next[u]];
                next[u] += 1;
                if color[v] == 0 {
                    color[v] = 1;
                    path.push(v);
                } else if color[v] == 1 {
                    let from = path.iter().position(|&x| x == v).unwrap();
                    let mut cycle: Vec<String> = path[from..].iter().map(|x| x.to_string()).collect();
                    cycle.push(v.to_string());
                    println!("{}\n{}", cycle.len(), cycle.join(" "));
                    return;
                }
            } else {
                color[u] = 2;
                path.pop();
            }
        }
    }
    println!("IMPOSSIBLE");
}
