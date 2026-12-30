use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let t = it.next().unwrap();
    let mut p = vec![0i64];
    for x in it.take(n) {
        p.push(p[p.len() - 1] + x);
    }
    let mut s = p.clone();
    s.sort();
    s.dedup();
    let m = s.len();
    let mut bit = vec![0u32; m + 1];
    let mut ans = 0i64;
    for (r, &x) in p.iter().enumerate() {
        ans += r as i64;
        let mut i = s.partition_point(|&y| y <= x - t);
        while i > 0 {
            ans -= bit[i] as i64;
            i &= i - 1;
        }
        i = s.partition_point(|&y| y < x) + 1;
        while i <= m {
            bit[i] += 1;
            i += i & i.wrapping_neg();
        }
    }
    println!("{}", ans);
}
