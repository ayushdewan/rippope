use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut boss = vec![0; n + 1];
    let mut under: Vec<Vec<usize>> = vec![Vec::new(); n + 1];
    for i in 2..=n {
        boss[i] = it.next().unwrap();
        under[boss[i]].push(i);
    }
    let mut order = vec![1];
    let mut at = 0;
    while at < order.len() {
        let u = order[at];
        order.extend_from_slice(&under[u]);
        at += 1;
    }
    let mut sub = vec![0usize; n + 1];
    for &u in order[1..].iter().rev() {
        sub[boss[u]] += sub[u] + 1;
    }
    let out: Vec<String> = sub[1..].iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
