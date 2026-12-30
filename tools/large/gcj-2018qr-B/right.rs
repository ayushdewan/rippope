use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let t = it.next().unwrap();
    for tc in 1..=t {
        let n = it.next().unwrap();
        let mut v = [Vec::new(), Vec::new()];
        for i in 0..n {
            v[i % 2].push(it.next().unwrap());
        }
        v[0].sort();
        v[1].sort();
        match (0..n - 1).find(|&i| v[i % 2][i / 2] > v[(i + 1) % 2][(i + 1) / 2]) {
            Some(i) => println!("Case #{}: {}", tc, i),
            None => println!("Case #{}: OK", tc),
        }
    }
}
