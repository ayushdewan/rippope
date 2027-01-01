use std::io::*;

const P: u64 = 998244353;
const Q: u64 = 469762049;

fn power(mut b: u64, mut e: u64, m: u64) -> u64 {
    let mut r = 1;
    while e > 0 {
        if e & 1 == 1 {
            r = r * b % m;
        }
        b = b * b % m;
        e >>= 1;
    }
    r
}

fn ntt(a: &mut [u64], invert: bool, m: u64) {
    let n = a.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j ^= bit;
        if i < j {
            a.swap(i, j);
        }
    }
    let mut len = 2;
    while len <= n {
        let mut step = power(3, (m - 1) / len as u64, m);
        if invert {
            step = power(step, m - 2, m);
        }
        let half = len / 2;
        let mut roots = vec![1u64; half];
        for i in 1..half {
            roots[i] = roots[i - 1] * step % m;
        }
        for part in a.chunks_mut(len) {
            let (low, high) = part.split_at_mut(half);
            for ((x, y), &w) in low.iter_mut().zip(high).zip(&roots) {
                let (u, v) = (*x, *y * w % m);
                *x = if u + v >= m { u + v - m } else { u + v };
                *y = if u >= v { u - v } else { u + m - v };
            }
        }
        len *= 2;
    }
    if invert {
        let inv = power(n as u64, m - 2, m);
        for x in a.iter_mut() {
            *x = *x * inv % m;
        }
    }
}

fn convolve(a: &[u64], b: &[u64], size: usize, m: u64) -> Vec<u64> {
    let mut x = a.to_vec();
    let mut y = b.to_vec();
    x.resize(size, 0);
    y.resize(size, 0);
    ntt(&mut x, false, m);
    ntt(&mut y, false, m);
    for (u, v) in x.iter_mut().zip(&y) {
        *u = *u * v % m;
    }
    ntt(&mut x, true, m);
    x
}

fn main() {
    let mut input = String::new();
    stdin().read_to_string(&mut input).unwrap();
    let mut it = input.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (k, n, m) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
    let mut a = vec![0u64; k + 1];
    let mut b = vec![0u64; k + 1];
    for _ in 0..n {
        a[it.next().unwrap()] += 1;
    }
    for _ in 0..m {
        b[it.next().unwrap()] += 1;
    }
    let size = (2 * k + 1).next_power_of_two();
    let first = convolve(&a, &b, size, P);
    let second = convolve(&a, &b, size, Q);
    let inverse = power(P % Q, Q - 2, Q);
    let mut out = String::new();
    for w in 2..=2 * k {
        let (r1, r2) = (first[w], second[w]);
        let t = (r2 + Q - r1 % Q) % Q * inverse % Q;
        if w > 2 {
            out.push(' ');
        }
        out.push_str(&(r1 + t * P).to_string());
    }
    out.push('\n');
    print!("{}", out);
}
