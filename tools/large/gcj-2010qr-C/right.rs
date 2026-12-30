use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<u64>().unwrap());
    let mut read = || it.next().unwrap();
    for tc in 1..=read() {
        let (rides, k, n) = (read(), read(), read() as usize);
        let g: Vec<u64> = (0..n).map(|_| read()).collect();
        let mut next = vec![0; n];
        let mut load = vec![0; n];
        for i in 0..n {
            let (mut j, mut c) = (i, 0);
            while c < n && load[i] + g[j] <= k {
                load[i] += g[j];
                j = (j + 1) % n;
                c += 1;
            }
            next[i] = j;
        }
        let mut seen: Vec<Option<(u64, u64)>> = vec![None; n]; // ride number and money so far
        let (mut total, mut at, mut r) = (0, 0, 0);
        while r < rides {
            if let Some((first, money)) = seen[at] {
                let times = (rides - r) / (r - first);
                total += times * (total - money);
                r += times * (r - first);
                while r < rides {
                    total += load[at];
                    at = next[at];
                    r += 1;
                }
                break;
            }
            seen[at] = Some((r, total));
            total += load[at];
            at = next[at];
            r += 1;
        }
        println!("Case #{}: {}", tc, total);
    }
}
