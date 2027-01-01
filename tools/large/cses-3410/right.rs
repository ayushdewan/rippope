use std::io::Read;
use std::fmt::Write;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let (mut a, mut b, mut c, mut d) = (i64::MAX, i64::MIN, i64::MAX, i64::MIN);
    let mut out = String::new();
    for _ in 0..n {
        let x = it.next().unwrap();
        let y = it.next().unwrap();
        a = a.min(x + y); b = b.max(x + y); c = c.min(x - y); d = d.max(x - y);
        writeln!(out, "{}", (b - a).max(d - c)).unwrap();
    }
    print!("{}", out);
}
