use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut h: Vec<i64> = it.take(n).collect();
    h.push(0);
    let mut stack: Vec<usize> = Vec::with_capacity(n + 1);
    let mut best = 0;
    for i in 0..=n {
        while let Some(&t) = stack.last() {
            if h[t] <= h[i] {
                break;
            }
            stack.pop();
            let width = match stack.last() {
                Some(&l) => i - l - 1,
                None => i,
            };
            best = best.max(h[t] * width as i64);
        }
        stack.push(i);
    }
    println!("{}", best);
}
