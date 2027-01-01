use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let x = it.next().unwrap();
    let mut p: Vec<i64> = (0..n).map(|_| it.next().unwrap()).collect();
    p.sort_unstable();
    let (mut l, mut r, mut ans) = (0, n, 0);
    while l < r {
        r -= 1;
        if l < r && p[l] + p[r] <= x {
            l += 1;
        }
        ans += 1;
    }
    println!("{}", ans);
}
