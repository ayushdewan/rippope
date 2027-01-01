use std::collections::HashMap;
use std::io::*;

fn walk(adj: &[Vec<usize>], root: usize) -> (Vec<usize>, Vec<usize>) {
    let mut par = vec![0; adj.len()];
    let mut order = vec![root];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        for &v in &adj[u] {
            if v != par[u] {
                par[v] = u;
                order.push(v);
            }
        }
        i += 1;
    }
    (order, par)
}

fn centres(adj: &[Vec<usize>]) -> Vec<usize> {
    let n = adj.len() - 1;
    let (order, par) = walk(adj, 1);
    let mut size = vec![1; n + 1];
    let mut heavy = vec![0; n + 1];
    let mut found = Vec::new();
    for &u in order.iter().rev() {
        if heavy[u] <= n / 2 && n - size[u] <= n / 2 {
            found.push(u);
        }
        let p = par[u];
        size[p] += size[u];
        heavy[p] = heavy[p].max(size[u]);
    }
    found
}

fn shape(adj: &[Vec<usize>], root: usize, ids: &mut HashMap<Vec<usize>, usize>) -> usize {
    let (order, par) = walk(adj, root);
    let mut kids = vec![Vec::new(); adj.len()];
    for &u in order.iter().rev() {
        let mut k = std::mem::take(&mut kids[u]);
        k.sort_unstable();
        let next = ids.len();
        let i = *ids.entry(k).or_insert(next);
        kids[par[u]].push(i);
    }
    kids[0][0]
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let t = it.next().unwrap();
    let mut out = String::new();
    for _ in 0..t {
        let n = it.next().unwrap();
        let mut trees = [vec![Vec::new(); n + 1], vec![Vec::new(); n + 1]];
        for adj in trees.iter_mut() {
            for _ in 1..n {
                let a = it.next().unwrap();
                let b = it.next().unwrap();
                adj[a].push(b);
                adj[b].push(a);
            }
        }
        let first = centres(&trees[0]);
        let second = centres(&trees[1]);
        let mut same = false;
        if first.len() == second.len() {
            let mut ids = HashMap::new();
            let want = shape(&trees[0], first[0], &mut ids);
            same = second.iter().any(|&r| shape(&trees[1], r, &mut ids) == want);
        }
        out.push_str(if same { "YES\n" } else { "NO\n" });
    }
    print!("{}", out);
}
