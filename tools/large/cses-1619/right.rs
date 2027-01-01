use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut events = Vec::with_capacity(2 * n);
    for _ in 0..n {
        events.push((it.next().unwrap(), 1i32));
        events.push((it.next().unwrap(), -1));
    }
    events.sort();
    let (mut now, mut best) = (0, 0);
    for (_, d) in events {
        now += d;
        best = best.max(now);
    }
    println!("{}", best);
}
