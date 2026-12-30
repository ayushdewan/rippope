use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let mut read = || it.next().unwrap();
    for tc in 1..=read() {
        let (b, n) = (read(), read());
        let m: Vec<i64> = (0..b).map(|_| read()).collect();
        let begun = |time: i64| -> i64 { if time < 0 { 0 } else { m.iter().map(|x| time / x + 1).sum() } };
        let (mut lo, mut hi) = (0, n * 100_000);
        while lo < hi {
            let mid = (lo + hi) / 2;
            if begun(mid) >= n {
                hi = mid;
            } else {
                lo = mid + 1;
            }
        }
        let left = n - begun(lo - 1);
        let who = (0..m.len()).filter(|&i| lo % m[i] == 0).nth(left as usize - 1).unwrap();
        println!("Case #{}: {}", tc, who + 1);
    }
}
