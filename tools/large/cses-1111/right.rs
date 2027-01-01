use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let s = text.trim();
    let mut t = vec![b'^'];
    for c in s.bytes() {
        t.push(b'#');
        t.push(c);
    }
    t.push(b'#');
    t.push(b'$');
    let m = t.len();
    let mut p = vec![0usize; m];
    let (mut center, mut right, mut best, mut best_center) = (0, 0, 0, 2);
    for i in 1..m - 1 {
        if i < right {
            p[i] = (right - i).min(p[2 * center - i]);
        }
        while t[i + 1 + p[i]] == t[i - 1 - p[i]] {
            p[i] += 1;
        }
        if i + p[i] > right {
            center = i;
            right = i + p[i];
        }
        if p[i] > best {
            best = p[i];
            best_center = i;
        }
    }
    let start = (best_center - best) / 2;
    println!("{}", &s[start..start + best]);
}
