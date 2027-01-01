use std::io::*;

fn power(mut a: u64, mut e: u64, p: u64) -> u64 {
    let mut r = 1;
    while e > 0 {
        if e & 1 == 1 { r = r * a % p; }
        a = a * a % p;
        e >>= 1;
    }
    r
}

fn ntt<const P: u64>(a: &mut [u64], invert: bool) {
    let n = a.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 { j ^= bit; bit >>= 1; }
        j ^= bit;
        if i < j { a.swap(i, j); }
    }
    let mut len = 2;
    while len <= n {
        let mut step = power(3, (P - 1) / len as u64, P);
        if invert { step = power(step, P - 2, P); }
        let half = len / 2;
        let mut w = vec![1u64; half];
        for i in 1..half { w[i] = w[i - 1] * step % P; }
        for block in a.chunks_mut(len) {
            let (low, high) = block.split_at_mut(half);
            for ((x, y), &t) in low.iter_mut().zip(high.iter_mut()).zip(&w) {
                let v = *y * t % P;
                let s = *x + v;
                let d = *x + P - v;
                *x = if s >= P { s - P } else { s };
                *y = if d >= P { d - P } else { d };
            }
        }
        len <<= 1;
    }
    if invert {
        let inv = power(n as u64, P - 2, P);
        for x in a.iter_mut() { *x = *x * inv % P; }
    }
}

fn multiply<const P: u64>(a: &[u64], b: &[u64]) -> Vec<u64> {
    let need = a.len() + b.len() - 1;
    let size = need.next_power_of_two();
    let mut x = a.to_vec();
    let mut y = b.to_vec();
    x.resize(size, 0);
    y.resize(size, 0);
    ntt::<P>(&mut x, false);
    ntt::<P>(&mut y, false);
    for i in 0..size { x[i] = x[i] * y[i] % P; }
    ntt::<P>(&mut x, true);
    x.truncate(need);
    x
}

const M1: u64 = 998244353;
const M2: u64 = 469762049;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let s = text.trim().as_bytes();
    let n = s.len();
    let mut c: Vec<u64> = vec![1];
    for &ch in s {
        if ch == b'1' { c.push(0); }
        *c.last_mut().unwrap() += 1;
    }
    let m = c.len() - 1;
    let mut back = c.clone();
    back.reverse();
    let r1 = multiply::<M1>(&c, &back);
    let r2 = multiply::<M2>(&c, &back);
    let inv = power(M1 % M2, M2 - 2, M2);
    let zero: u64 = c.iter().map(|&v| v * (v - 1) / 2).sum();
    let mut out = zero.to_string();
    for k in 1..=n {
        let mut value = 0;
        if k <= m {
            let x1 = r1[m + k];
            let x2 = r2[m + k];
            let t = (x2 + M2 - x1 % M2) % M2 * inv % M2;
            value = x1 + t * M1;
        }
        out.push(' ');
        out += &value.to_string();
    }
    println!("{}", out);
}
