use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u64>().unwrap());
    let n = it.next().unwrap() as usize;
    let k = it.next().unwrap();
    let mut a: Vec<u64> = it.collect();
    a.extend_from_within(..);
    let m = 2 * n;
    let mut first = vec![m; m + 1];
    let (mut r, mut sum) = (0, 0);
    for l in 0..m {
        while r < m && r - l < n && sum + a[r] <= k {
            sum += a[r];
            r += 1;
        }
        first[l] = r;
        sum -= a[l];
    }
    let mut up = vec![first];
    for j in 1..18 {
        let next: Vec<usize> = up[j - 1].iter().map(|&x| up[j - 1][x]).collect();
        up.push(next);
    }
    let mut best = n;
    for s in 0..n {
        let (mut cur, mut steps) = (s, 0);
        for j in (0..18).rev() {
            if up[j][cur] < s + n {
                cur = up[j][cur];
                steps += 1 << j;
            }
        }
        best = best.min(steps + 1);
    }
    println!("{}", best);
}
