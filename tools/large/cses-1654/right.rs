use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let values: Vec<usize> = it.take(n).collect();
    const BITS: usize = 20;
    const SIZE: usize = 1 << BITS;
    let mut sub = vec![0u32; SIZE];
    for &v in &values {
        sub[v] += 1;
    }
    let mut sup = sub.clone();
    for b in 0..BITS {
        let bit = 1 << b;
        for m in 0..SIZE {
            if m & bit != 0 {
                sub[m] += sub[m ^ bit];
            } else {
                sup[m] += sup[m | bit];
            }
        }
    }
    let mut out = String::new();
    for &v in &values {
        out += &format!("{} {} {}\n", sub[v], sup[v], n as u32 - sub[(SIZE - 1) ^ v]);
    }
    print!("{}", out);
}
