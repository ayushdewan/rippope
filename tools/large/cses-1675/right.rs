use std::io::*;

fn find(p: &mut [usize], mut x: usize) -> usize {
    while p[x] != x {
        p[x] = p[p[x]];
        x = p[x];
    }
    x
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let mut roads: Vec<(usize, usize, usize)> = (0..m)
        .map(|_| {
            let a = it.next().unwrap();
            let b = it.next().unwrap();
            (it.next().unwrap(), a, b)
        })
        .collect();
    roads.sort_unstable();
    let mut parent: Vec<usize> = (0..=n).collect();
    let (mut total, mut used) = (0usize, 0);
    for (c, a, b) in roads {
        let x = find(&mut parent, a);
        let y = find(&mut parent, b);
        if x != y {
            parent[x] = y;
            total += c;
            used += 1;
        }
    }
    if used == n - 1 {
        println!("{}", total);
    } else {
        println!("IMPOSSIBLE");
    }
}
