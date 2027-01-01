use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let coins: Vec<u64> = (0..n).map(|_| it.next().unwrap() as u64).collect();
    let mut adj = vec![Vec::new(); n];
    for _ in 0..m {
        let a = it.next().unwrap() - 1;
        let b = it.next().unwrap() - 1;
        adj[a].push(b);
    }
    let mut num = vec![0usize; n];
    let mut low = vec![0usize; n];
    let mut done = vec![false; n];
    let mut best = vec![0u64; n];
    let mut open = Vec::new();
    let mut stack: Vec<(usize, usize)> = Vec::new();
    let mut timer = 0;
    let mut answer = 0u64;
    for s in 0..n {
        if num[s] != 0 {
            continue;
        }
        timer += 1;
        num[s] = timer;
        low[s] = timer;
        open.push(s);
        stack.push((s, 0));
        while let Some(&(u, i)) = stack.last() {
            if i < adj[u].len() {
                stack.last_mut().unwrap().1 += 1;
                let v: usize = adj[u][i];
                if num[v] == 0 {
                    timer += 1;
                    num[v] = timer;
                    low[v] = timer;
                    open.push(v);
                    stack.push((v, 0));
                } else if !done[v] {
                    low[u] = low[u].min(num[v]);
                }
                continue;
            }
            stack.pop();
            if let Some(&(p, _)) = stack.last() {
                low[p] = low[p].min(low[u]);
            }
            if low[u] == num[u] {
                let mut from = open.len() - 1;
                while open[from] != u {
                    from -= 1;
                }
                let mut total = 0;
                let mut after = 0;
                for &v in &open[from..] {
                    total += coins[v];
                    for &w in &adj[v] {
                        if done[w] {
                            after = after.max(best[w]);
                        }
                    }
                }
                total += after;
                for &v in &open[from..] {
                    best[v] = total;
                    done[v] = true;
                }
                open.truncate(from);
                answer = answer.max(total);
            }
        }
    }
    println!("{}", answer);
}
