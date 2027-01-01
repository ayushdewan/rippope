use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut near = vec![usize::MAX; n + 1];
    let mut todo = Vec::new();
    for i in 1..=n {
        if it.next().unwrap() == 1 {
            near[i] = 0;
            todo.push(i);
        }
    }
    let mut g = vec![Vec::new(); n + 1];
    for _ in 1..n {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        g[a].push(b);
        g[b].push(a);
    }
    let mut i = 0;
    while i < todo.len() {
        let u = todo[i];
        for &v in &g[u] {
            if near[v] == usize::MAX {
                near[v] = near[u] + 1;
                todo.push(v);
            }
        }
        i += 1;
    }
    let mut par = vec![0; n + 1];
    let mut dep = vec![0; n + 1];
    let mut order = vec![1];
    let mut i = 0;
    while i < order.len() {
        let u = order[i];
        for &v in &g[u] {
            if v != par[u] {
                par[v] = u;
                dep[v] = dep[u] + 1;
                order.push(v);
            }
        }
        i += 1;
    }
    let mut size = vec![1; n + 1];
    let mut heavy = vec![0; n + 1];
    size[0] = 0;
    for &u in order.iter().skip(1).rev() {
        let p = par[u];
        size[p] += size[u];
        if size[u] > size[heavy[p]] {
            heavy[p] = u;
        }
    }
    let mut head = vec![0; n + 1];
    let mut pos = vec![0; n + 1];
    let mut line = Vec::with_capacity(n);
    for &u in &order {
        if heavy[par[u]] != u || u == 1 {
            let mut v = u;
            while v != 0 {
                head[v] = u;
                pos[v] = line.len();
                line.push(near[v]);
                v = heavy[v];
            }
        }
    }
    let mut table = vec![line];
    let mut step = 1;
    while 2 * step <= n {
        let row = table.last().unwrap();
        let next: Vec<usize> = (0..row.len() - step).map(|j| row[j].min(row[j + step])).collect();
        table.push(next);
        step *= 2;
    }
    let low = |l: usize, r: usize| {
        let k = (usize::BITS - 1 - (r - l).leading_zeros()) as usize;
        table[k][l].min(table[k][r - (1 << k)])
    };
    let mut out = String::new();
    for _ in 0..q {
        let mut a = it.next().unwrap();
        let mut b = it.next().unwrap();
        let length = dep[a] + dep[b];
        let mut best = n;
        while head[a] != head[b] {
            if dep[head[a]] < dep[head[b]] {
                std::mem::swap(&mut a, &mut b);
            }
            best = best.min(low(pos[head[a]], pos[a] + 1));
            a = par[head[a]];
        }
        if dep[a] > dep[b] {
            std::mem::swap(&mut a, &mut b);
        }
        best = best.min(low(pos[a], pos[b] + 1));
        out.push_str(&(length - 2 * dep[a] + 2 * best).to_string());
        out.push('\n');
    }
    print!("{}", out);
}
