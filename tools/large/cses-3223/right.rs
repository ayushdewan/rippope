use std::io::*;

fn sum(f: &[i64], mut i: usize) -> i64 {
    let mut s = 0;
    while i > 0 {
        s += f[i];
        i &= i - 1;
    }
    s
}

fn add(f: &mut [i64], mut i: usize, d: i64) {
    while i < f.len() {
        f[i] += d;
        i += i & i.wrapping_neg();
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap();
    let x: Vec<usize> = it.collect();
    let mut vals = x.clone();
    vals.sort_unstable();
    vals.dedup();
    let r: Vec<usize> = x.iter().map(|v| vals.binary_search(v).unwrap() + 1).collect();
    let mut f = vec![0i64; vals.len() + 1];
    let mut inv = 0i64;
    let mut out = String::new();
    for i in 0..n {
        if i >= k {
            let old = r[i - k];
            add(&mut f, old, -1);
            inv -= sum(&f, old - 1);
        }
        inv += i.min(k - 1) as i64 - sum(&f, r[i]);
        add(&mut f, r[i], 1);
        if i + 1 >= k {
            out += &inv.to_string();
            out.push(' ');
        }
    }
    println!("{}", out);
}
