use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut x: Vec<i64> = (0..n).map(|_| it.next().unwrap()).collect();
    x.sort_unstable();
    let m = n - 1;
    let mut d = vec![0i64; m + 2];
    let mut left = vec![0usize; m + 2];
    let mut right = vec![0usize; m + 2];
    let mut gone = vec![false; m + 2];
    let mut heap = BinaryHeap::new();
    for i in 1..=m {
        d[i] = x[i] - x[i - 1];
        left[i] = i - 1;
        right[i] = i + 1;
        heap.push(Reverse((d[i], i)));
    }
    let mut total = 0;
    let mut k = 0;
    let mut out = String::new();
    while k < n / 2 {
        let Reverse((v, i)) = heap.pop().unwrap();
        if gone[i] || v != d[i] {
            continue;
        }
        total += v;
        k += 1;
        out += &total.to_string();
        out.push(' ');
        let (l, r) = (left[i], right[i]);
        let edge = l == 0 || r == m + 1;
        if !edge {
            d[i] = d[l] + d[r] - d[i];
        }
        for j in [l, r, if edge { i } else { 0 }] {
            if j >= 1 && j <= m {
                gone[j] = true;
                let (a, b) = (left[j], right[j]);
                right[a] = b;
                left[b] = a;
            }
        }
        if !edge {
            heap.push(Reverse((d[i], i)));
        }
    }
    println!("{}", out);
}
