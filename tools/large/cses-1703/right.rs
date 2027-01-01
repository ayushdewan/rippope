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
    }
    let mut par = vec![0usize; n + 1];
    par[1] = n + 1;
    let mut q = vec![1];
    let mut h = 0;
    while h < q.len() {
        let u = q[h];
        h += 1;
        for &v in &adj[u] {
            if par[v] == 0 {
                par[v] = u;
                q.push(v);
            }
        }
    }
    let mut route = vec![n];
    while *route.last().unwrap() != 1 {
        route.push(par[*route.last().unwrap()]);
    }
    route.reverse();
    let mut at = vec![None; n + 1];
    for (i, &u) in route.iter().enumerate() {
        at[u] = Some(i);
    }
    let mut seen = vec![false; n + 1];
    let mut far = 0;
    let mut ans = Vec::new();
    let mut stack = Vec::new();
    for (i, &u) in route.iter().enumerate() {
        if far <= i {
            ans.push(u);
        }
        stack.push(u);
        while let Some(x) = stack.pop() {
            for &v in &adj[x] {
                match at[v] {
                    Some(j) => far = far.max(j),
                    None => {
                        if !seen[v] {
                            seen[v] = true;
                            stack.push(v);
                        }
                    }
                }
            }
        }
    }
    ans.sort_unstable();
    let mut out = format!("{}\n", ans.len());
    for v in ans {
        out.push_str(&v.to_string());
        out.push(' ');
    }
    println!("{}", out);
}
