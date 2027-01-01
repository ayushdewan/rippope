use std::io::*;
use std::collections::BTreeSet;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut p: Vec<(i64, i64)> = (0..n).map(|_| (it.next().unwrap(), it.next().unwrap())).collect();
    p.sort();
    let mut best = i64::MAX;
    let mut d: i64 = 4_000_000_000;
    let mut near = BTreeSet::new();
    let mut left = 0;
    for i in 0..n {
        let (x, y) = p[i];
        while left < i && x - p[left].0 > d {
            near.remove(&(p[left].1, p[left].0));
            left += 1;
        }
        for &(v, u) in near.range((y - d, i64::MIN)..=(y + d, i64::MAX)) {
            let (dx, dy): (i64, i64) = (x - u, y - v);
            if dx.abs() <= d && dy.abs() <= d {
                let s = (dx as i128) * (dx as i128) + (dy as i128) * (dy as i128);
                if s < best as i128 {
                    best = s as i64;
                    d = (best as f64).sqrt() as i64 + 1;
                }
            }
        }
        near.insert((y, x));
    }
    println!("{}", best);
}
