use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let q: usize = it.next().unwrap().parse().unwrap();
    let w = n + 1;
    let mut grid = vec![0u8; w * w];
    let mut tree = vec![0i32; w * w];
    for y in 1..=n {
        for (j, c) in it.next().unwrap().bytes().enumerate() {
            if c == b'*' {
                grid[y * w + j + 1] = 1;
                tree[y * w + j + 1] = 1;
            }
        }
    }
    for y in 1..=n {
        for x in 1..=n {
            let k = x + (x & x.wrapping_neg());
            if k <= n {
                tree[y * w + k] += tree[y * w + x];
            }
        }
    }
    for y in 1..=n {
        let k = y + (y & y.wrapping_neg());
        if k <= n {
            for x in 1..=n {
                tree[k * w + x] += tree[y * w + x];
            }
        }
    }
    let mut next = || -> usize { it.next().unwrap().parse().unwrap() };
    let mut out = String::new();
    for _ in 0..q {
        if next() == 1 {
            let (mut y, x) = (next(), next());
            let d = if grid[y * w + x] == 1 { -1 } else { 1 };
            grid[y * w + x] ^= 1;
            while y <= n {
                let mut j = x;
                while j <= n {
                    tree[y * w + j] += d;
                    j += j & j.wrapping_neg();
                }
                y += y & y.wrapping_neg();
            }
        } else {
            let (y1, x1, y2, x2) = (next(), next(), next(), next());
            let pref = |mut y: usize, x: usize| {
                let mut s = 0;
                while y > 0 {
                    let mut j = x;
                    while j > 0 {
                        s += tree[y * w + j];
                        j &= j - 1;
                    }
                    y &= y - 1;
                }
                s
            };
            let total = pref(y2, x2) - pref(y1 - 1, x2) - pref(y2, x1 - 1) + pref(y1 - 1, x1 - 1);
            out += &total.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
