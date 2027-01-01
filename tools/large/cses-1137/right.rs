use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut data = text.split_ascii_whitespace().map(|t| t.parse::<i64>().unwrap());
    let mut next = move || data.next().unwrap() as usize;
    let n = next();
    let q = next();
    let mut val = vec![0i64; n + 1];
    for i in 1..=n {
        val[i] = next() as i64;
    }
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..n - 1 {
        let a = next();
        let b = next();
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut parent = vec![0; n + 1];
    let mut pos = vec![0; n + 1];
    let mut order = Vec::with_capacity(n);
    let mut stack = vec![1];
    while let Some(u) = stack.pop() {
        order.push(u);
        pos[u] = order.len();
        for &v in &adj[u] {
            if v != parent[u] {
                parent[v] = u;
                stack.push(v);
            }
        }
    }
    let mut size = vec![1usize; n + 1];
    for &u in order[1..].iter().rev() {
        size[parent[u]] += size[u];
    }
    let mut tree = vec![0i64; n + 1];
    for i in 1..=n {
        tree[i] += val[order[i - 1]];
        let j = i + (i & i.wrapping_neg());
        if j <= n {
            tree[j] += tree[i];
        }
    }
    let sum = |tree: &Vec<i64>, mut i: usize| {
        let mut s = 0;
        while i > 0 {
            s += tree[i];
            i &= i - 1;
        }
        s
    };
    let mut out = String::new();
    for _ in 0..q {
        let kind = next();
        let s = next();
        if kind == 1 {
            let x = next() as i64;
            let d = x - val[s];
            val[s] = x;
            let mut i = pos[s];
            while i <= n {
                tree[i] += d;
                i += i & i.wrapping_neg();
            }
        } else {
            let total = sum(&tree, pos[s] + size[s] - 1) - sum(&tree, pos[s] - 1);
            out.push_str(&total.to_string());
            out.push('\n');
        }
    }
    print!("{}", out);
}
