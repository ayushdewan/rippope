use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u64>().unwrap());
    let n = it.next().unwrap() as usize;
    let k = it.next().unwrap().min(n as u64) as usize;
    let a: Vec<u64> = it.collect();
    let mut heap: BinaryHeap<Reverse<u64>> = a[..k].iter().map(|&v| Reverse(v)).collect();
    let mut out = String::new();
    for i in 0..n {
        if i + k < n {
            heap.push(Reverse(a[i + k]));
        }
        out.push_str(&heap.pop().unwrap().0.to_string());
        out.push(' ');
    }
    println!("{}", out.trim_end());
}
