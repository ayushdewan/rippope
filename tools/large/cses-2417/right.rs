use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    const M: usize = 1_000_000;
    let mut count = vec![0i64; M + 1];
    for _ in 0..n {
        count[it.next().unwrap()] += 1;
    }
    let mut mu = vec![0i64; M + 1];
    mu[1] = 1;
    let mut total = 0i64;
    for d in 1..=M {
        let mut c = 0;
        for m in (d..=M).step_by(d) {
            c += count[m];
            if m > d {
                mu[m] -= mu[d];
            }
        }
        total += mu[d] * (c * (c - 1) / 2);
    }
    println!("{}", total);
}
