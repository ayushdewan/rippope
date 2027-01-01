use std::io::Read;

fn find(par: &mut [usize], mut x: usize) -> usize {
    while par[x] != x {
        par[x] = par[par[x]];
        x = par[x];
    }
    x
}

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|w| w.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let mut par: Vec<usize> = (0..=n).collect();
    let mut size = vec![1usize; n + 1];
    for _ in 0..m {
        let mut a = find(&mut par, it.next().unwrap());
        let mut b = find(&mut par, it.next().unwrap());
        if a == b {
            continue;
        }
        if size[a] < size[b] {
            std::mem::swap(&mut a, &mut b);
        }
        par[b] = a;
        size[a] += size[b];
    }
    let mut cnt = vec![0usize; n + 1];
    for i in 1..=n {
        if find(&mut par, i) == i {
            cnt[size[i]] += 1;
        }
    }
    let words = n / 64 + 1;
    let mut can = vec![0u64; words];
    can[0] = 1;
    for s in 1..=n {
        let mut c = cnt[s];
        let mut p = 1;
        while c > 0 {
            let take = p.min(c);
            c -= take;
            p *= 2;
            let shift = take * s;
            let (w, b) = (shift / 64, shift % 64);
            for i in (w..words).rev() {
                let mut v = can[i - w] << b;
                if b > 0 && i > w {
                    v |= can[i - w - 1] >> (64 - b);
                }
                can[i] |= v;
            }
        }
    }
    let mut out = String::with_capacity(n + 1);
    for i in 1..=n {
        out.push(if can[i / 64] >> (i % 64) & 1 == 1 { '1' } else { '0' });
    }
    println!("{}", out);
}
