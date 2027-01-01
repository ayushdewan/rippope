use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let m = it.next().unwrap() as usize;
    let pts: Vec<(i64, i64)> = (0..n + m).map(|_| (it.next().unwrap(), it.next().unwrap())).collect();
    let mut heights: Vec<i64> = pts.iter().map(|p| p.1).collect();
    heights.sort_unstable();
    heights.dedup();
    let size = heights.len();
    let rank: Vec<usize> = pts.iter().map(|p| heights.binary_search(&p.1).unwrap() + 1).collect();
    let mut best = vec![i64::MAX; n + m];
    let none = -(1i64 << 40);
    for side in [1i64, -1] {
        let mut order: Vec<(i64, bool, usize)> = (0..n + m).map(|i| (side * pts[i].0, i >= n, i)).collect();
        order.sort_unstable();
        let mut below = vec![none; size + 1];
        let mut above = vec![none; size + 1];
        for &(x, free, i) in &order {
            let y = pts[i].1;
            if !free {
                let mut k = rank[i];
                while k <= size {
                    below[k] = below[k].max(x + y);
                    k += k & k.wrapping_neg();
                }
                k = size + 1 - rank[i];
                while k <= size {
                    above[k] = above[k].max(x - y);
                    k += k & k.wrapping_neg();
                }
            } else {
                let mut top = none;
                let mut k = rank[i];
                while k > 0 {
                    top = top.max(below[k]);
                    k &= k - 1;
                }
                let mut distance = x + y - top;
                top = none;
                k = size + 1 - rank[i];
                while k > 0 {
                    top = top.max(above[k]);
                    k &= k - 1;
                }
                distance = distance.min(x - y - top);
                best[i] = best[i].min(distance);
            }
        }
    }
    println!("{}", best[n..].iter().max().unwrap());
}
