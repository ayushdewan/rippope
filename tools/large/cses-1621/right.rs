use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut a: Vec<u32> = text.split_ascii_whitespace().skip(1).map(|x| x.parse().unwrap()).collect();
    a.sort();
    a.dedup();
    println!("{}", a.len());
}
