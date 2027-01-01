use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|t| t.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap();
    let a: Vec<usize> = it.collect();
    let mut count = vec![0u32; k + 1];
    for &x in &a[..k] {
        if x <= k {
            count[x] += 1;
        }
    }
    let mut missing: BinaryHeap<Reverse<usize>> = (0..=k).filter(|&v| count[v] == 0).map(Reverse).collect();
    let mut answer = vec![missing.peek().unwrap().0.to_string()];
    for i in k..n {
        let (out, x) = (a[i - k], a[i]);
        if out <= k {
            count[out] -= 1;
            if count[out] == 0 {
                missing.push(Reverse(out));
            }
        }
        if x <= k {
            count[x] += 1;
        }
        while count[missing.peek().unwrap().0] > 0 {
            missing.pop();
        }
        answer.push(missing.peek().unwrap().0.to_string());
    }
    println!("{}", answer.join(" "));
}
