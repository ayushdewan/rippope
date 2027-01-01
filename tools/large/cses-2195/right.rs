use std::io::*;

type P = (i64, i64);

fn turn(o: P, a: P, b: P) -> i128 {
    (a.0 - o.0) as i128 * (b.1 - o.1) as i128 - (a.1 - o.1) as i128 * (b.0 - o.0) as i128
}

fn chain(points: impl Iterator<Item = P>, out: &mut Vec<P>) {
    let mut h: Vec<P> = Vec::new();
    for p in points {
        while h.len() > 1 && turn(h[h.len() - 2], h[h.len() - 1], p) < 0 {
            h.pop();
        }
        h.push(p);
    }
    out.extend(h);
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut p: Vec<P> = (0..n).map(|_| (it.next().unwrap(), it.next().unwrap())).collect();
    p.sort();
    let mut found = Vec::new();
    chain(p.iter().copied(), &mut found);
    chain(p.iter().rev().copied(), &mut found);
    found.sort();
    found.dedup();
    let mut out = format!("{}\n", found.len());
    for (x, y) in found {
        out += &format!("{} {}\n", x, y);
    }
    print!("{}", out);
}
