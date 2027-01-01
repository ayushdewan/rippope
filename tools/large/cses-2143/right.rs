use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut next = move || it.next().unwrap();
    let (n, m, q) = (next(), next(), next());
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let a = next();
        adj[a].push(next());
    }
    let none = usize::MAX;
    let mut order = vec![0; n + 1];
    let mut low = vec![0; n + 1];
    let mut comp = vec![none; n + 1];
    let mut stack = Vec::new();
    let mut calls: Vec<(usize, usize)> = Vec::new();
    let (mut timer, mut count) = (0, 0);
    for start in 1..=n {
        if order[start] != 0 {
            continue;
        }
        timer += 1;
        order[start] = timer;
        low[start] = timer;
        stack.push(start);
        calls.push((start, 0));
        while let Some(&(u, i)) = calls.last() {
            if i < adj[u].len() {
                calls.last_mut().unwrap().1 += 1;
                let v: usize = adj[u][i];
                if order[v] == 0 {
                    timer += 1;
                    order[v] = timer;
                    low[v] = timer;
                    stack.push(v);
                    calls.push((v, 0));
                } else if comp[v] == none {
                    low[u] = low[u].min(order[v]);
                }
            } else {
                calls.pop();
                if let Some(&(p, _)) = calls.last() {
                    low[p] = low[p].min(low[u]);
                }
                if low[u] == order[u] {
                    loop {
                        let x = stack.pop().unwrap();
                        comp[x] = count;
                        if x == u {
                            break;
                        }
                    }
                    count += 1;
                }
            }
        }
    }
    let mut dag = vec![Vec::new(); count];
    for u in 1..=n {
        for &v in &adj[u] {
            if comp[u] != comp[v] {
                dag[comp[u]].push(comp[v]);
            }
        }
    }
    const W: usize = 8;
    const B: usize = W * 64;
    let mut blocks = vec![Vec::new(); count / B + 1];
    for i in 0..q {
        let a = comp[next()];
        let b = comp[next()];
        blocks[b / B].push((a, b % B, i));
    }
    let mut answer = vec![false; q];
    let mut reach = vec![[0u64; W]; count];
    for (block, asked) in blocks.iter().enumerate() {
        if asked.is_empty() {
            continue;
        }
        let first = block * B;
        for c in first..count {
            let mut bits = [0u64; W];
            if c < first + B {
                bits[(c - first) / 64] |= 1 << ((c - first) % 64);
            }
            for &d in &dag[c] {
                if d >= first {
                    for w in 0..W {
                        bits[w] |= reach[d][w];
                    }
                }
            }
            reach[c] = bits;
        }
        for &(a, bit, i) in asked {
            answer[i] = a >= first && reach[a][bit / 64] >> (bit % 64) & 1 == 1;
        }
    }
    let mut out = String::new();
    for yes in answer {
        out += if yes { "YES\n" } else { "NO\n" };
    }
    print!("{}", out);
}
