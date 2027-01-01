use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let data: Vec<i64> = text.split_ascii_whitespace().map(|w| w.parse().unwrap()).collect();
    let n = data[0] as usize;
    let k = data[1] as usize;
    let mut prefix = vec![0i64; n + 1];
    for i in 0..n {
        prefix[i + 1] = prefix[i] + data[i + 2];
    }
    let mut before: Vec<i64> = prefix.iter().map(|p| p * p).collect();
    let mut now = vec![0i64; n + 1];
    let mut hull: Vec<(i64, i64)> = Vec::with_capacity(n + 1);
    for parts in 2..=k {
        hull.clear();
        let mut head = 0;
        for i in parts..=n - (k - parts) {
            let p = prefix[i - 1];
            let (m, b) = (-2 * p, before[i - 1] + p * p);
            while hull.len() >= head + 2 {
                let (m1, b1) = hull[hull.len() - 2];
                let (m2, b2) = hull[hull.len() - 1];
                if ((b - b1) as i128) * ((m1 - m2) as i128) > ((b2 - b1) as i128) * ((m1 - m) as i128) {
                    break;
                }
                hull.pop();
            }
            hull.push((m, b));
            if head >= hull.len() {
                head = hull.len() - 1;
            }
            let x = prefix[i];
            let mut value = hull[head].0 * x + hull[head].1;
            while head + 1 < hull.len() {
                let after = hull[head + 1].0 * x + hull[head + 1].1;
                if after > value {
                    break;
                }
                value = after;
                head += 1;
            }
            now[i] = x * x + value;
        }
        std::mem::swap(&mut before, &mut now);
    }
    println!("{}", before[n]);
}
