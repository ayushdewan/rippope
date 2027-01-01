use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let q: usize = it.next().unwrap().parse().unwrap();
    let w = n + 1;
    let mut pref = vec![0i32; w * w];
    for y in 1..=n {
        let row = it.next().unwrap().as_bytes();
        let mut sum = 0;
        for x in 1..=n {
            sum += (row[x - 1] == b'*') as i32;
            pref[y * w + x] = pref[(y - 1) * w + x] + sum;
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut next = || it.next().unwrap().parse::<usize>().unwrap();
        let (a, b, c, d) = (next() - 1, next() - 1, next(), next());
        out += &(pref[c * w + d] - pref[a * w + d] - pref[c * w + b] + pref[a * w + b]).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
