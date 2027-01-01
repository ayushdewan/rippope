use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap();
    let mut x = vec![0i64; n + 1];
    for i in 1..=n {
        x[i] = it.next().unwrap();
    }
    let mut tree = vec![0i64; n + 1];
    let mut out = String::new();
    for _ in 0..q {
        if it.next().unwrap() == 1 {
            let mut a = it.next().unwrap() as usize;
            let mut b = it.next().unwrap() as usize + 1;
            let u = it.next().unwrap();
            while a <= n {
                tree[a] += u;
                a += a & a.wrapping_neg();
            }
            while b <= n {
                tree[b] -= u;
                b += b & b.wrapping_neg();
            }
        } else {
            let mut k = it.next().unwrap() as usize;
            let mut total = x[k];
            while k > 0 {
                total += tree[k];
                k &= k - 1;
            }
            out += &total.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
