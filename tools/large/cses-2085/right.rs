use std::io::*;

const FAR: i64 = 4_000_000_000_000_000_000;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let data: Vec<i64> = text.split_ascii_whitespace().map(|w| w.parse().unwrap()).collect();
    let n = data[0] as usize;
    let x = data[1];
    let strengths = &data[2..n + 2];
    let factors = &data[n + 2..];
    let mut xs = strengths.to_vec();
    xs.sort();
    xs.dedup();
    let size = xs.len();
    let mut tree: Vec<(i64, i64)> = vec![(0, FAR); 4 * size];
    let add = |tree: &mut Vec<(i64, i64)>, mut m: i64, mut b: i64| {
        let (mut node, mut low, mut high) = (1, 0, size - 1);
        loop {
            let mid = (low + high) / 2;
            let (old_m, old_b) = tree[node];
            let left = m.saturating_mul(xs[low]).saturating_add(b) < old_m * xs[low] + old_b;
            let middle = m * xs[mid] + b < old_m * xs[mid] + old_b;
            if middle {
                tree[node] = (m, b);
                m = old_m;
                b = old_b;
            }
            if low == high || b == FAR {
                return;
            }
            if left != middle {
                node *= 2;
                high = mid;
            } else {
                node = node * 2 + 1;
                low = mid + 1;
            }
        }
    };
    add(&mut tree, x, 0);
    let mut cost = 0;
    for i in 0..n {
        let s = strengths[i];
        let at = xs.binary_search(&s).unwrap();
        let (mut node, mut low, mut high) = (1, 0, size - 1);
        cost = FAR;
        loop {
            let (m, b) = tree[node];
            cost = cost.min(m * s + b);
            if low == high {
                break;
            }
            let mid = (low + high) / 2;
            if at <= mid {
                node *= 2;
                high = mid;
            } else {
                node = node * 2 + 1;
                low = mid + 1;
            }
        }
        if i + 1 < n {
            add(&mut tree, factors[i], cost);
        }
    }
    println!("{}", cost);
}
