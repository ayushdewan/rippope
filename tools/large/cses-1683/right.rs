use std::io::Read;

fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m) = (it.next().unwrap(), it.next().unwrap());
    let mut g = vec![Vec::new(); n + 1];
    let mut back = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        g[a].push(b);
        back[b].push(a);
    }
    let mut seen = vec![false; n + 1];
    let mut next = vec![0usize; n + 1];
    let mut order = Vec::with_capacity(n);
    for start in 1..=n {
        if seen[start] {
            continue;
        }
        seen[start] = true;
        let mut path = vec![start];
        while let Some(&u) = path.last() {
            if next[u] < g[u].len() {
                let v = g[u][next[u]];
                next[u] += 1;
                if !seen[v] {
                    seen[v] = true;
                    path.push(v);
                }
            } else {
                order.push(u);
                path.pop();
            }
        }
    }
    let mut comp = vec![0usize; n + 1];
    let mut k = 0;
    for &start in order.iter().rev() {
        if comp[start] != 0 {
            continue;
        }
        k += 1;
        comp[start] = k;
        let mut todo = vec![start];
        while let Some(u) = todo.pop() {
            for &v in &back[u] {
                if comp[v] == 0 {
                    comp[v] = k;
                    todo.push(v);
                }
            }
        }
    }
    let labels: Vec<String> = comp[1..].iter().map(|x| x.to_string()).collect();
    println!("{}\n{}", k, labels.join(" "));
}
