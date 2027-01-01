use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut sums = |n: usize| {
        let mut s = 0i64;
        (0..n).map(|_| { s += it.next().unwrap(); s }).collect::<Vec<i64>>()
    };
    let a = sums(n);
    let b = sums(n);
    let (mut total, mut count) = (a[0] + b[0], 2i64);
    let (mut p, mut q) = (1usize, 1usize);
    loop {
        let top = |s: &[i64]| {
            let mut best = (i64::MIN, 0usize);
            for (i, &x) in s.iter().enumerate() {
                let y = x * count - total * (i as i64 + 1);
                if y > best.0 {
                    best = (y, i + 1);
                }
            }
            best
        };
        let (u, i) = top(&a);
        let (v, j) = top(&b);
        if u + v <= 0 {
            break;
        }
        p = i;
        q = j;
        total = a[p - 1] + b[q - 1];
        count = (p + q) as i64;
    }
    println!("{} {}", p, q);
}
