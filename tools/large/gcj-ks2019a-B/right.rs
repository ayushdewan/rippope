use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let t: usize = it.next().unwrap().parse().unwrap();
    for tc in 1..=t {
        let rows: i32 = it.next().unwrap().parse().unwrap();
        let cols: i32 = it.next().unwrap().parse().unwrap();
        let g: Vec<&[u8]> = (0..rows).map(|_| it.next().unwrap().as_bytes()).collect();
        let at = |r: i32, c: i32| (r * cols + c) as usize;
        let mut dist = vec![-1; (rows * cols) as usize];
        let mut q = Vec::new();
        for r in 0..rows {
            for c in 0..cols {
                if g[r as usize][c as usize] == b'1' {
                    dist[at(r, c)] = 0;
                    q.push((r, c));
                }
            }
        }
        let mut h = 0;
        while h < q.len() {
            let (r, c) = q[h];
            h += 1;
            for (u, v) in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)] {
                if u >= 0 && u < rows && v >= 0 && v < cols && dist[at(u, v)] < 0 {
                    dist[at(u, v)] = dist[at(r, c)] + 1;
                    q.push((u, v));
                }
            }
        }
        let fits = |k: i32| {
            let far: Vec<(i32, i32)> = q.iter().copied().filter(|&(r, c)| dist[at(r, c)] > k).collect();
            if far.is_empty() {
                return true;
            }
            let hs = far.iter().map(|p| p.0 + p.1).max().unwrap();
            let ls = far.iter().map(|p| p.0 + p.1).min().unwrap();
            let hd = far.iter().map(|p| p.0 - p.1).max().unwrap();
            let ld = far.iter().map(|p| p.0 - p.1).min().unwrap();
            q.iter().any(|&(r, c)| hs - r - c <= k && r + c - ls <= k && hd - r + c <= k && r - c - ld <= k)
        };
        let (mut lo, mut hi) = (0, rows + cols);
        while lo < hi {
            let mid = (lo + hi) / 2;
            if fits(mid) {
                hi = mid;
            } else {
                lo = mid + 1;
            }
        }
        println!("Case #{}: {}", tc, lo);
    }
}
