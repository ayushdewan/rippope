use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let (n, m, k) = (it.next().unwrap() as usize, it.next().unwrap() as usize, it.next().unwrap());
    let mut a: Vec<i64> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut b: Vec<i64> = (0..m).map(|_| it.next().unwrap()).collect();
    a.sort_unstable();
    b.sort_unstable();
    let (mut i, mut j, mut ans) = (0, 0, 0);
    while i < n && j < m {
        if b[j] < a[i] - k {
            j += 1;
        } else if b[j] > a[i] + k {
            i += 1;
        } else {
            ans += 1;
            i += 1;
            j += 1;
        }
    }
    println!("{}", ans);
}
