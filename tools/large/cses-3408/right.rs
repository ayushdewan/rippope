use std::io::*;

fn find(par: &[usize], mut x: usize) -> usize {
    while par[x] != x {
        x = par[x];
    }
    x
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut get = || it.next().unwrap();
    let (n, m, q) = (get(), get(), get());
    let edges: Vec<(usize, usize, usize)> = (0..m)
        .map(|_| {
            let (a, b, w) = (get(), get(), get());
            (w, a, b)
        })
        .collect();
    let mut asked = Vec::new();
    for i in 0..q {
        for _ in 0..get() {
            let id = get() - 1;
            asked.push((edges[id].0, i, id));
        }
    }
    asked.sort_unstable();
    let mut sorted = edges.clone();
    sorted.sort_unstable_by_key(|e| e.0);
    let mut par: Vec<usize> = (0..=n).collect();
    let mut size = vec![1; n + 1];
    let mut joined: Vec<usize> = Vec::new();
    let mut ok = vec![true; q];
    let mut next = 0;
    let mut before = (0, 0);
    for &(w, set, id) in &asked {
        if (w, set) != before {
            while let Some(b) = joined.pop() {
                size[par[b]] -= size[b];
                par[b] = b;
            }
            while next < m && sorted[next].0 < w {
                let mut a = find(&par, sorted[next].1);
                let mut b = find(&par, sorted[next].2);
                if a != b {
                    if size[a] < size[b] {
                        std::mem::swap(&mut a, &mut b);
                    }
                    par[b] = a;
                    size[a] += size[b];
                }
                next += 1;
            }
            before = (w, set);
        }
        let mut a = find(&par, edges[id].1);
        let mut b = find(&par, edges[id].2);
        if a == b {
            ok[set] = false;
        } else {
            if size[a] < size[b] {
                std::mem::swap(&mut a, &mut b);
            }
            par[b] = a;
            size[a] += size[b];
            joined.push(b);
        }
    }
    let mut out = String::new();
    for x in ok {
        out += if x { "YES\n" } else { "NO\n" };
    }
    print!("{}", out);
}
