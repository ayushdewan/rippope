use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap() as usize;
    let mut value = vec![0i64; n + 1];
    let mut tree = vec![0i64; n + 1];
    for i in 1..=n {
        value[i] = it.next().unwrap();
        tree[i] += value[i];
        let j = i + (i & i.wrapping_neg());
        if j <= n {
            tree[j] += tree[i];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let kind = it.next().unwrap();
        let mut a = it.next().unwrap() as usize;
        let b = it.next().unwrap();
        if kind == 1 {
            let change = b - value[a];
            value[a] = b;
            while a <= n {
                tree[a] += change;
                a += a & a.wrapping_neg();
            }
        } else {
            let mut total = 0;
            let mut i = b as usize;
            while i > 0 {
                total += tree[i];
                i &= i - 1;
            }
            i = a - 1;
            while i > 0 {
                total -= tree[i];
                i &= i - 1;
            }
            out += &total.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
