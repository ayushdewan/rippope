use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut next = || it.next().unwrap();
    let (n, m, k) = (next(), next(), next());
    let shops: Vec<usize> = (0..k).map(|_| next()).collect();
    let mut adj = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let (a, b) = (next(), next());
        adj[a].push(b);
        adj[b].push(a);
    }
    let mut first = vec![0usize; n + 1];
    let mut second = vec![0usize; n + 1];
    let mut d1 = vec![-1i64; n + 1];
    let mut d2 = vec![-1i64; n + 1];
    let mut queue: Vec<(usize, usize, i64)> = Vec::new();
    for &s in &shops {
        first[s] = s;
        d1[s] = 0;
        queue.push((s, s, 0));
    }
    let mut head = 0;
    while head < queue.len() {
        let (u, src, d) = queue[head];
        head += 1;
        for &v in &adj[u] {
            if first[v] == 0 {
                first[v] = src;
                d1[v] = d + 1;
                queue.push((v, src, d + 1));
            } else if second[v] == 0 && first[v] != src {
                second[v] = src;
                d2[v] = d + 1;
                queue.push((v, src, d + 1));
            }
        }
    }
    let mut out = String::new();
    for i in 1..=n {
        let a = if first[i] != 0 && first[i] != i { d1[i] } else { d2[i] };
        out += &a.to_string();
        out.push(' ');
    }
    println!("{}", out);
}
