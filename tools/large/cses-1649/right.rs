use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let size = n.next_power_of_two();
    let mut low = vec![usize::MAX; 2 * size];
    for i in 0..n {
        low[size + i] = it.next().unwrap();
    }
    for i in (1..size).rev() {
        low[i] = low[2 * i].min(low[2 * i + 1]);
    }
    let mut out = String::new();
    for _ in 0..q {
        let kind = it.next().unwrap();
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        if kind == 1 {
            let mut i = size + a - 1;
            low[i] = b;
            while i > 1 {
                i /= 2;
                low[i] = low[2 * i].min(low[2 * i + 1]);
            }
        } else {
            let (mut l, mut r) = (size + a - 1, size + b);
            let mut best = usize::MAX;
            while l < r {
                if l & 1 == 1 {
                    best = best.min(low[l]);
                    l += 1;
                }
                if r & 1 == 1 {
                    r -= 1;
                    best = best.min(low[r]);
                }
                l /= 2;
                r /= 2;
            }
            out += &best.to_string();
            out.push('\n');
        }
    }
    print!("{}", out);
}
