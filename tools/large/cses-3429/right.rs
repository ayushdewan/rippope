use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut t: Vec<Option<(i64, i64)>> = vec![None; 1 << 19];
    let mut out = String::new();
    for _ in 0..n {
        if it.next().unwrap() == 1 {
            let mut f = (it.next().unwrap(), it.next().unwrap());
            let (mut v, mut l, mut r) = (1usize, 0i64, 100000i64);
            loop {
                let mut g = match t[v] {
                    None => {
                        t[v] = Some(f);
                        break;
                    }
                    Some(g) => g,
                };
                let m = (l + r) / 2;
                if f.0 * m + f.1 > g.0 * m + g.1 {
                    std::mem::swap(&mut f, &mut g);
                    t[v] = Some(g);
                }
                if l == r {
                    break;
                }
                if f.0 * l + f.1 > g.0 * l + g.1 {
                    v *= 2;
                    r = m;
                } else if f.0 * r + f.1 > g.0 * r + g.1 {
                    v = 2 * v + 1;
                    l = m + 1;
                } else {
                    break;
                }
            }
        } else {
            let x = it.next().unwrap();
            let (mut v, mut l, mut r) = (1usize, 0i64, 100000i64);
            let mut best = i64::MIN;
            while let Some(g) = t[v] {
                best = best.max(g.0 * x + g.1);
                if l == r {
                    break;
                }
                let m = (l + r) / 2;
                if x <= m {
                    v *= 2;
                    r = m;
                } else {
                    v = 2 * v + 1;
                    l = m + 1;
                }
            }
            out += &best.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
