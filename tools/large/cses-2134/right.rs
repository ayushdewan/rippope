use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut val = vec![0; n + 1];
    for i in 1..=n { val[i] = it.next().unwrap(); }
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 1..n {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut par = vec![0; n + 1];
    let mut dep = vec![0; n + 1];
    let mut order = vec![1];
    for i in 0..n {
        let u = order[i];
        for &v in &adj[u] {
            if v != par[u] {
                par[v] = u;
                dep[v] = dep[u] + 1;
                order.push(v);
            }
        }
    }
    let mut size = vec![1; n + 1];
    let mut heavy = vec![0; n + 1];
    for &u in order.iter().rev() {
        let p = par[u];
        if p != 0 {
            size[p] += size[u];
            if heavy[p] == 0 || size[u] > size[heavy[p]] { heavy[p] = u; }
        }
    }
    let mut head = vec![0; n + 1];
    let mut pos = vec![0; n + 1];
    let mut stack = vec![1];
    let mut count = 0;
    while let Some(h) = stack.pop() {
        let mut u = h;
        while u != 0 {
            head[u] = h;
            pos[u] = count;
            count += 1;
            for &v in &adj[u] {
                if v != par[u] && v != heavy[u] { stack.push(v); }
            }
            u = heavy[u];
        }
    }
    let base = n.next_power_of_two();
    let mut seg = vec![0; 2 * base];
    for u in 1..=n { seg[base + pos[u]] = val[u]; }
    for i in (1..base).rev() { seg[i] = seg[2 * i].max(seg[2 * i + 1]); }
    let largest = |seg: &Vec<usize>, l: usize, r: usize| {
        let (mut l, mut r, mut best) = (l + base, r + base + 1, 0);
        while l < r {
            if l & 1 == 1 { best = best.max(seg[l]); l += 1; }
            if r & 1 == 1 { r -= 1; best = best.max(seg[r]); }
            l >>= 1;
            r >>= 1;
        }
        best
    };
    let mut out = String::new();
    for _ in 0..q {
        let kind = it.next().unwrap();
        let mut a = it.next().unwrap();
        let mut b = it.next().unwrap();
        if kind == 1 {
            let mut i = base + pos[a];
            seg[i] = b;
            i >>= 1;
            while i > 0 {
                seg[i] = seg[2 * i].max(seg[2 * i + 1]);
                i >>= 1;
            }
        } else {
            let mut best = 0;
            while head[a] != head[b] {
                if dep[head[a]] < dep[head[b]] { std::mem::swap(&mut a, &mut b); }
                best = best.max(largest(&seg, pos[head[a]], pos[a]));
                a = par[head[a]];
            }
            if dep[a] > dep[b] { std::mem::swap(&mut a, &mut b); }
            best = best.max(largest(&seg, pos[a], pos[b]));
            out += &best.to_string();
            out.push(' ');
        }
    }
    println!("{}", out);
}
