use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let data: Vec<i64> = text.split_ascii_whitespace().map(|w| w.parse().unwrap()).collect();
    let n = data[0] as usize;
    let x = data[1];
    let strengths = &data[2..n + 2];
    let factors = &data[n + 2..];
    // (slope, value at 0): slopes fall, the query points rise
    let mut hull: Vec<(i64, i64)> = vec![(x, 0)];
    let mut head = 0;
    let mut cost = 0;
    for i in 0..n {
        let s = strengths[i];
        cost = hull[head].0 * s + hull[head].1;
        while head + 1 < hull.len() {
            let after = hull[head + 1].0 * s + hull[head + 1].1;
            if after > cost {
                break;
            }
            cost = after;
            head += 1;
        }
        if i == n - 1 {
            break;
        }
        let m = factors[i];
        if hull.len() > head && hull[hull.len() - 1].0 == m {
            if hull[hull.len() - 1].1 <= cost {
                continue;
            }
            hull.pop();
        }
        while hull.len() >= head + 2 {
            let (m1, b1) = hull[hull.len() - 2];
            let (m2, b2) = hull[hull.len() - 1];
            if ((cost - b1) as i128) * ((m1 - m2) as i128) > ((b2 - b1) as i128) * ((m1 - m) as i128) {
                break;
            }
            hull.pop();
        }
        hull.push((m, cost));
        if head >= hull.len() {
            head = hull.len() - 1;
        }
    }
    println!("{}", cost);
}
