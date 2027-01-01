use std::fmt::Write;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut tin = vec![0; n + 1];
    let mut low = vec![0; n + 1];
    let mut necessary = vec![false; n + 1];
    let mut timer = 1;
    let mut children = 0;
    tin[1] = 1;
    low[1] = 1;
    let mut stack = vec![(1usize, 0usize, 0usize)];
    while let Some(top) = stack.last_mut() {
        let (u, p, at) = *top;
        if at < adj[u].len() {
            top.2 += 1;
            let v = adj[u][at];
            if v == p {
                continue;
            }
            if tin[v] != 0 {
                low[u] = low[u].min(tin[v]);
            } else {
                timer += 1;
                tin[v] = timer;
                low[v] = timer;
                stack.push((v, u, 0));
            }
        } else {
            stack.pop();
            if p != 0 {
                low[p] = low[p].min(low[u]);
                if p == 1 {
                    children += 1;
                } else if low[u] >= tin[p] {
                    necessary[p] = true;
                }
            }
        }
    }
    necessary[1] = children > 1;
    let found: Vec<usize> = (1..=n).filter(|&u| necessary[u]).collect();
    println!("{}", found.len());
    let mut out = String::new();
    for u in found {
        write!(out, "{} ", u).unwrap();
    }
    println!("{}", out);
}
