use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u64>().unwrap());
    let n = it.next().unwrap();
    let mut k = it.next().unwrap();
    let (mut low, mut high) = (1u64, n);
    let mut out = String::new();
    for rest in (0..n).rev() {
        if k >= rest {
            out += &high.to_string();
            high -= 1;
            k -= rest;
        } else {
            out += &low.to_string();
            low += 1;
        }
        out.push(' ');
    }
    println!("{}", out);
}
