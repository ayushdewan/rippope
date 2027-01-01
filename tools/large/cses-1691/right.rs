use std::io::Read;

fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m) = (it.next().unwrap(), it.next().unwrap());
    let mut g: Vec<Vec<(usize, usize)>> = vec![Vec::new(); n + 1];
    for i in 0..m {
        let (a, b) = (it.next().unwrap(), it.next().unwrap());
        g[a].push((b, i));
        g[b].push((a, i));
    }
    if g.iter().any(|x| x.len() % 2 == 1) {
        println!("IMPOSSIBLE");
        return;
    }
    let mut used = vec![false; m];
    let mut stack = vec![1];
    let mut tour = Vec::with_capacity(m + 1);
    while let Some(&u) = stack.last() {
        match g[u].pop() {
            Some((v, i)) => {
                if !used[i] {
                    used[i] = true;
                    stack.push(v);
                }
            }
            None => {
                tour.push(u.to_string());
                stack.pop();
            }
        }
    }
    if tour.len() != m + 1 {
        println!("IMPOSSIBLE");
        return;
    }
    println!("{}", tour.join(" "));
}
