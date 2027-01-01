use std::collections::BinaryHeap;
use std::fmt::Write;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut heap = BinaryHeap::new();
    let mut sum = 0;
    for i in 1..=n {
        let x = it.next().unwrap();
        sum += x;
        if x > 0 {
            heap.push((x, i));
        }
    }
    if sum % 2 != 0 {
        println!("IMPOSSIBLE");
        return;
    }
    let mut out = String::new();
    writeln!(out, "{}", sum / 2).unwrap();
    let mut later = Vec::new();
    while let Some((d, u)) = heap.pop() {
        if heap.len() < d {
            println!("IMPOSSIBLE");
            return;
        }
        later.clear();
        for _ in 0..d {
            let (e, v) = heap.pop().unwrap();
            writeln!(out, "{} {}", u, v).unwrap();
            if e > 1 {
                later.push((e - 1, v));
            }
        }
        heap.extend(later.iter().cloned());
    }
    print!("{}", out);
}
