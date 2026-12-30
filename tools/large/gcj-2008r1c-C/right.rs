use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut read = || it.next().unwrap();
    const MOD: usize = 1_000_000_007;
    for tc in 1..=read() {
        let (n, m, x, y, z) = (read(), read(), read(), read(), read());
        let mut a: Vec<usize> = (0..m).map(|_| read()).collect();
        let mut signs = Vec::with_capacity(n);
        for i in 0..n {
            signs.push(a[i % m]);
            a[i % m] = (x * a[i % m] + y * (i + 1)) % z;
        }
        let mut v = signs.clone();
        v.sort_unstable();
        v.dedup();
        let mut f = vec![0usize; v.len() + 1]; // Fenwick tree
        let mut total = 0;
        for a in signs {
            let r = v.partition_point(|&b| b < a);
            let (mut c, mut i) = (1, r);
            while i > 0 {
                c += f[i];
                i &= i - 1;
            }
            c %= MOD;
            total += c;
            i = r + 1;
            while i < f.len() {
                f[i] = (f[i] + c) % MOD;
                i += i & i.wrapping_neg();
            }
        }
        println!("Case #{}: {}", tc, total % MOD);
    }
}
