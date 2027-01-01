use std::io::Read;

const MOD: u64 = 1_000_000_007;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let s = text.trim().as_bytes();
    let n = s.len();
    let mut cnt = [0usize; 26];
    for &c in s {
        cnt[(c - b'a') as usize] += 1;
    }
    let mut fact = vec![1u64; n + 1];
    for i in 2..=n {
        fact[i] = fact[i - 1] * i as u64 % MOD;
    }
    let mut bottom = 1u64;
    for &c in cnt.iter() {
        bottom = bottom * fact[c] % MOD;
    }
    let (mut base, mut e, mut inv) = (bottom, MOD - 2, 1u64);
    while e > 0 {
        if e & 1 == 1 {
            inv = inv * base % MOD;
        }
        base = base * base % MOD;
        e >>= 1;
    }
    println!("{}", fact[n] * inv % MOD);
}
