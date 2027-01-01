use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn dijkstra(source: usize, g: &[Vec<(usize, u64)>]) -> Vec<u64> {
    let mut dist = vec![u64::MAX >> 2; g.len()];
    dist[source] = 0;
    let mut heap = BinaryHeap::new();
    heap.push(Reverse((0u64, source)));
    while let Some(Reverse((d, u))) = heap.pop() {
        if d != dist[u] {
            continue;
        }
        for &(v, w) in &g[u] {
            if d + w < dist[v] {
                dist[v] = d + w;
                heap.push(Reverse((d + w, v)));
            }
        }
    }
    dist
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m) = (it.next().unwrap(), it.next().unwrap());
    let mut g = vec![Vec::new(); n + 1];
    let mut back = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        let c = it.next().unwrap() as u64;
        g[a].push((b, c));
        back[b].push((a, c));
    }
    let d1 = dijkstra(1, &g);
    let dn = dijkstra(n, &back);
    let best = d1[n];
    let mut nodes: Vec<usize> = (1..=n).filter(|&u| d1[u] + dn[u] == best).collect();
    nodes.sort_by_key(|&u| d1[u]);
    let mut pos = vec![0; n + 1];
    for (i, &u) in nodes.iter().enumerate() {
        pos[u] = i;
    }
    let mut chosen = Vec::new();
    let mut reach = 0;
    for (i, &u) in nodes.iter().enumerate() {
        if reach <= i {
            chosen.push(u);
        }
        for &(v, w) in &g[u] {
            if d1[u] + w + dn[v] == best {
                reach = reach.max(pos[v]);
            }
        }
    }
    chosen.sort();
    let mut out = String::new();
    for u in &chosen {
        out += &u.to_string();
        out.push(' ');
    }
    println!("{}\n{}", chosen.len(), out);
}
