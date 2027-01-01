use std::io::*;
use std::collections::HashMap;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut last: HashMap<u32, usize> = HashMap::with_capacity(n);
    let (mut left, mut best) = (0, 0);
    for (i, x) in it.enumerate() {
        if let Some(j) = last.insert(x, i) {
            left = left.max(j + 1);
        }
        best = best.max(i + 1 - left);
    }
    println!("{}", best);
}
