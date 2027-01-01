use std::fmt::Write;
use std::io::Read;

fn add(tree: &mut [(i64, i64)], mut j: usize, count: i64, sum: i64) {
    while j < tree.len() {
        tree[j].0 += count;
        tree[j].1 += sum;
        j += j & j.wrapping_neg();
    }
}

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace().map(|w| w.parse::<i64>().unwrap());
    let n = words.next().unwrap() as usize;
    let k = words.next().unwrap() as usize;
    let a: Vec<i64> = words.collect();
    let mut values = a.clone();
    values.sort_unstable();
    values.dedup();
    let m = values.len();
    let place: Vec<usize> = a.iter().map(|&x| values.partition_point(|&v| v < x) + 1).collect();
    let mut tree = vec![(0i64, 0i64); m + 1];
    let mut start = 1;
    while start * 2 <= m {
        start *= 2;
    }
    let half = ((k + 1) / 2) as i64;
    let mut total = 0;
    let mut out = String::new();
    for i in 0..n {
        add(&mut tree, place[i], 1, a[i]);
        total += a[i];
        if i >= k {
            add(&mut tree, place[i - k], -1, -a[i - k]);
            total -= a[i - k];
        }
        if i + 1 >= k {
            // Walk down to the last place with fewer than `half` numbers up to it, adding up on the way.
            let (mut pos, mut count, mut sum, mut step) = (0, 0, 0, start);
            while step > 0 {
                if pos + step <= m && count + tree[pos + step].0 < half {
                    pos += step;
                    count += tree[pos].0;
                    sum += tree[pos].1;
                }
                step /= 2;
            }
            let median = values[pos];
            // The copies of the median cost nothing, so they may be counted with the larger numbers.
            let cost = median * count - sum + (total - sum) - median * (k as i64 - count);
            write!(out, "{} ", cost).unwrap();
        }
    }
    println!("{}", out);
}
