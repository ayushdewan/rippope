use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: u32 = it.next().unwrap().parse().unwrap();
    let mut a: Vec<u32> = (0..n).map(|_| u32::from_str_radix(it.next().unwrap(), 2).unwrap()).collect();
    a.sort_unstable();
    if a.windows(2).any(|w| w[0] == w[1]) {
        println!("0");
        return;
    }
    let mut best = k;
    for i in 0..n {
        let x = a[i];
        for &y in &a[i + 1..] {
            best = best.min((x ^ y).count_ones());
        }
    }
    println!("{}", best);
}
