use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let (mut best, mut current) = (i64::MIN, 0i64);
    for x in text.split_ascii_whitespace().skip(1) {
        let x: i64 = x.parse().unwrap();
        current = x.max(current + x);
        best = best.max(current);
    }
    println!("{}", best);
}
