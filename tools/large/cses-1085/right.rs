use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let k = it.next().unwrap();
    let x: Vec<i64> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut lo = *x.iter().max().unwrap();
    let mut hi: i64 = x.iter().sum();
    while lo < hi {
        let cap = lo + (hi - lo) / 2;
        let (mut parts, mut cur) = (1i64, 0i64);
        for &v in &x {
            if cur + v > cap {
                parts += 1;
                cur = 0;
            }
            cur += v;
        }
        if parts <= k {
            hi = cap;
        } else {
            lo = cap + 1;
        }
    }
    println!("{}", lo);
}
