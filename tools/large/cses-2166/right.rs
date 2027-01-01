use std::io::*;

fn join(a: (i64, i64), b: (i64, i64)) -> (i64, i64) {
    (a.0 + b.0, a.1.max(a.0 + b.1))
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let mut next = move || it.next().unwrap();
    let n = next() as usize;
    let q = next();
    let size = n.next_power_of_two();
    let mut t = vec![(0i64, 0i64); 2 * size];
    for i in 0..n {
        let x = next();
        t[size + i] = (x, x.max(0));
    }
    for i in (1..size).rev() {
        t[i] = join(t[2 * i], t[2 * i + 1]);
    }
    let mut out = String::new();
    for _ in 0..q {
        let kind = next();
        let a = next();
        let b = next();
        if kind == 1 {
            let mut i = size + a as usize - 1;
            t[i] = (b, b.max(0));
            i /= 2;
            while i > 0 {
                t[i] = join(t[2 * i], t[2 * i + 1]);
                i /= 2;
            }
        } else {
            let (mut l, mut r) = (size + a as usize - 1, size + b as usize);
            let (mut x, mut y) = ((0, 0), (0, 0));
            while l < r {
                if l & 1 == 1 {
                    x = join(x, t[l]);
                    l += 1;
                }
                if r & 1 == 1 {
                    r -= 1;
                    y = join(t[r], y);
                }
                l /= 2;
                r /= 2;
            }
            out += &join(x, y).1.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
