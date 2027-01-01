use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut next = move || it.next().unwrap();
    let n = next();
    let q = next();
    let mut t = vec![0; n + 1];
    let mut indeg = vec![0; n + 1];
    for i in 1..=n {
        t[i] = next();
        indeg[t[i]] += 1;
    }
    let mut order: Vec<usize> = (1..=n).filter(|&i| indeg[i] == 0).collect();
    let mut at = 0;
    while at < order.len() {
        let v = t[order[at]];
        at += 1;
        indeg[v] -= 1;
        if indeg[v] == 0 {
            order.push(v);
        }
    }
    let mut on_cycle = vec![true; n + 1];
    for &u in &order {
        on_cycle[u] = false;
    }
    let none = usize::MAX;
    let (mut comp, mut pos, mut root, mut depth) = (vec![none; n + 1], vec![0; n + 1], vec![0; n + 1], vec![0usize; n + 1]);
    let mut length = Vec::new();
    let mut children = vec![Vec::new(); n + 1];
    for i in 1..=n {
        if !on_cycle[i] {
            children[t[i]].push(i);
        } else if comp[i] == none {
            let (c, mut cur, mut k) = (length.len(), i, 0);
            while comp[cur] == none {
                comp[cur] = c;
                pos[cur] = k;
                k += 1;
                cur = t[cur];
            }
            length.push(k);
        }
    }
    let (mut tin, mut size) = (vec![0; n + 1], vec![1usize; n + 1]);
    let mut walk = Vec::with_capacity(n);
    for i in 1..=n {
        if !on_cycle[i] {
            continue;
        }
        root[i] = i;
        let mut stack = vec![i];
        while let Some(u) = stack.pop() {
            tin[u] = walk.len();
            walk.push(u);
            for &v in &children[u] {
                comp[v] = comp[i];
                root[v] = i;
                depth[v] = depth[u] + 1;
                stack.push(v);
            }
        }
    }
    for &u in walk.iter().rev() {
        if !on_cycle[u] {
            size[t[u]] += size[u];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = next();
        let b = next();
        let ans: i64 = if comp[a] != comp[b] {
            -1
        } else if depth[b] > 0 {
            if tin[b] <= tin[a] && tin[a] < tin[b] + size[b] {
                (depth[a] - depth[b]) as i64
            } else {
                -1
            }
        } else {
            let len = length[comp[a]];
            (depth[a] + (pos[b] + len - pos[root[a]]) % len) as i64
        };
        out.push_str(&ans.to_string());
        out.push('\n');
    }
    print!("{}", out);
}
