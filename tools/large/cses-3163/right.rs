use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|t| t.parse::<usize>().unwrap());
    let mut next = || it.next().unwrap();
    let n = next();
    let q = next();
    let x: Vec<usize> = (0..n).map(|_| next()).collect();
    let mut vals = x.clone();
    vals.sort_unstable();
    vals.dedup();
    let m = vals.len();
    let mut at: Vec<Vec<(usize, usize, usize, i32)>> = vec![Vec::new(); n + 1];
    for i in 0..q {
        let (a, b, c, d) = (next(), next(), next(), next());
        let low = vals.partition_point(|&v| v < c);
        let high = vals.partition_point(|&v| v <= d);
        at[b].push((low, high, i, 1));
        at[a - 1].push((low, high, i, -1));
    }
    let mut tree = vec![0i32; m + 1];
    let mut answer = vec![0i32; q];
    for p in 1..=n {
        let mut r = vals.partition_point(|&v| v < x[p - 1]) + 1;
        while r <= m {
            tree[r] += 1;
            r += r & r.wrapping_neg();
        }
        for &(low, high, i, sign) in &at[p] {
            let sum = |mut k: usize| {
                let mut t = 0;
                while k > 0 {
                    t += tree[k];
                    k &= k - 1;
                }
                t
            };
            answer[i] += sign * (sum(high) - sum(low));
        }
    }
    let mut out = String::new();
    for v in answer {
        out.push_str(&v.to_string());
        out.push('\n');
    }
    print!("{}", out);
}
