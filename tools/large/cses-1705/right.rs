use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|w| w.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let q = it.next().unwrap();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        if a != b {
            adj[a].push(b);
            adj[b].push(a);
        }
    }
    let mut tin = vec![0usize; n + 1];
    let mut low = vec![0usize; n + 1];
    let mut tree = vec![Vec::new(); 2 * n + 1];
    let mut timer = 1;
    let mut tot = n;
    tin[1] = 1;
    low[1] = 1;
    let mut stack = vec![1];
    let mut calls = vec![(1usize, 0usize)];
    while let Some(&(u, i)) = calls.last() {
        if i < adj[u].len() {
            calls.last_mut().unwrap().1 += 1;
            let v: usize = adj[u][i];
            if tin[v] == 0 {
                timer += 1;
                tin[v] = timer;
                low[v] = timer;
                stack.push(v);
                calls.push((v, 0));
            } else {
                low[u] = low[u].min(tin[v]);
            }
        } else {
            calls.pop();
            if let Some(&(p, _)) = calls.last() {
                low[p] = low[p].min(low[u]);
                if low[u] >= tin[p] {
                    tot += 1;
                    tree[p].push(tot);
                    while let Some(x) = stack.pop() {
                        tree[tot].push(x);
                        if x == u {
                            break;
                        }
                    }
                }
            }
        }
    }
    let mut par = vec![0usize; tot + 1];
    let mut depth = vec![0usize; tot + 1];
    let mut order = vec![1usize];
    let mut at = 0;
    while at < order.len() {
        let u = order[at];
        at += 1;
        for &v in &tree[u] {
            par[v] = u;
            depth[v] = depth[u] + 1;
            order.push(v);
        }
    }
    let mut size = vec![1usize; tot + 1];
    let mut heavy = vec![0usize; tot + 1];
    for &u in order.iter().skip(1).rev() {
        let p = par[u];
        size[p] += size[u];
        if heavy[p] == 0 || size[u] > size[heavy[p]] {
            heavy[p] = u;
        }
    }
    let mut head = vec![1usize; tot + 1];
    let mut pos = vec![0usize; tot + 1];
    let mut todo = vec![1usize];
    let mut next = 0;
    while let Some(top) = todo.pop() {
        let mut u = top;
        while u != 0 {
            head[u] = top;
            pos[u] = next;
            next += 1;
            for &v in &tree[u] {
                if v != heavy[u] {
                    todo.push(v);
                }
            }
            u = heavy[u];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        let c = it.next().unwrap();
        if a == c || b == c {
            out.push_str("NO\n");
            continue;
        }
        let (mut x, mut y) = (a, b);
        while head[x] != head[y] {
            if depth[head[x]] > depth[head[y]] {
                x = par[head[x]];
            } else {
                y = par[head[y]];
            }
        }
        let top = if depth[x] < depth[y] { x } else { y };
        let under = |v: usize, r: usize| pos[r] <= pos[v] && pos[v] < pos[r] + size[r];
        let blocked = under(c, top) && (under(a, c) || under(b, c));
        out.push_str(if blocked { "NO\n" } else { "YES\n" });
    }
    print!("{}", out);
}
