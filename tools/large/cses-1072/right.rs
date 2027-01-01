use std::fmt::Write;
use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let n: i64 = text.trim().parse().unwrap();
    let mut out = String::new();
    for k in 1..=n {
        writeln!(out, "{}", k * k * (k * k - 1) / 2 - 4 * (k - 1) * (k - 2)).unwrap();
    }
    print!("{}", out);
}
