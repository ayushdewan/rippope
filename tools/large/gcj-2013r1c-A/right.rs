use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let t: usize = it.next().unwrap().parse().unwrap();
    for tc in 1..=t {
        let name = it.next().unwrap();
        let n: usize = it.next().unwrap().parse().unwrap();
        let (mut total, mut run, mut starts) = (0, 0, 0);
        for (i, c) in name.chars().enumerate() {
            run = if "aeiou".contains(c) { 0 } else { run + 1 };
            if run >= n {
                starts = i + 2 - n;
            }
            total += starts;
        }
        println!("Case #{}: {}", tc, total);
    }
}
