use std::io::Read;

fn reached(g: &[Vec<usize>]) -> Vec<bool> {
    let mut seen = vec![false; g.len()];
    seen[1] = true;
    let mut queue = vec![1];
    let mut h = 0;
    while h < queue.len() {
        let u = queue[h];
        h += 1;
        for &v in &g[u] {
            if !seen[v] {
                seen[v] = true;
                queue.push(v);
            }
        }
    }
    seen
}

fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m) = (it.next().unwrap(), it.next().unwrap());
    let mut g = vec![Vec::new(); n + 1];
    let mut back = vec![Vec::new(); n + 1];
    for _ in 0..m {
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        g[a].push(b);
        back[b].push(a);
    }
    let seen = reached(&g);
    if let Some(i) = (1..=n).find(|&i| !seen[i]) {
        println!("NO\n1 {}", i);
        return;
    }
    let seen = reached(&back);
    if let Some(i) = (1..=n).find(|&i| !seen[i]) {
        println!("NO\n{} 1", i);
        return;
    }
    println!("YES");
}
