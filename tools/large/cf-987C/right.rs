use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let v: Vec<i64> = text.split_ascii_whitespace().map(|x| x.parse().unwrap()).collect();
    let n = v[0] as usize;
    let s = &v[1..=n];
    let c = &v[n + 1..];
    let mut best: Option<i64> = None;
    for j in 0..n {
        let left = (0..j).filter(|&i| s[i] < s[j]).map(|i| c[i]).min();
        let right = (j + 1..n).filter(|&k| s[k] > s[j]).map(|k| c[k]).min();
        if let (Some(l), Some(r)) = (left, right) {
            let cost = l + c[j] + r;
            best = Some(best.map_or(cost, |b| b.min(cost)));
        }
    }
    println!("{}", best.unwrap_or(-1));
}
