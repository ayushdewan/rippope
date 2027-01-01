use std::io::*;

const X: usize = 100001;

fn push(t: &mut [Option<(i64, i64)>], mut v: usize, mut lo: i64, mut hi: i64, mut f: (i64, i64)) {
    loop {
        let mut g = match t[v] {
            None => {
                t[v] = Some(f);
                return;
            }
            Some(g) => g,
        };
        let mid = (lo + hi) / 2;
        if f.0 * mid + f.1 > g.0 * mid + g.1 {
            std::mem::swap(&mut f, &mut g);
            t[v] = Some(g);
        }
        if lo == hi {
            return;
        }
        if f.0 * lo + f.1 > g.0 * lo + g.1 {
            v *= 2;
            hi = mid;
        } else if f.0 * hi + f.1 > g.0 * hi + g.1 {
            v = 2 * v + 1;
            lo = mid + 1;
        } else {
            return;
        }
    }
}

fn add(t: &mut [Option<(i64, i64)>], v: usize, lo: i64, hi: i64, l: i64, r: i64, f: (i64, i64)) {
    if r < lo || hi < l {
        return;
    }
    if l <= lo && hi <= r {
        push(t, v, lo, hi, f);
        return;
    }
    let mid = (lo + hi) / 2;
    add(t, 2 * v, lo, mid, l, r, f);
    add(t, 2 * v + 1, mid + 1, hi, l, r, f);
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut t: Vec<Option<(i64, i64)>> = vec![None; 4 * X];
    let mut out = String::new();
    for _ in 0..n {
        if it.next().unwrap() == 1 {
            let a = it.next().unwrap();
            let b = it.next().unwrap();
            let l = it.next().unwrap();
            let r = it.next().unwrap();
            add(&mut t, 1, 0, X as i64 - 1, l, r, (a, b));
        } else {
            let x = it.next().unwrap();
            let (mut v, mut lo, mut hi) = (1usize, 0i64, X as i64 - 1);
            let mut best: Option<i64> = None;
            loop {
                if let Some(g) = t[v] {
                    best = best.max(Some(g.0 * x + g.1));
                }
                if lo == hi {
                    break;
                }
                let mid = (lo + hi) / 2;
                if x <= mid {
                    v *= 2;
                    hi = mid;
                } else {
                    v = 2 * v + 1;
                    lo = mid + 1;
                }
            }
            match best {
                Some(y) => out += &y.to_string(),
                None => out += "NO",
            }
            out.push('\n');
        }
    }
    print!("{}", out);
}
