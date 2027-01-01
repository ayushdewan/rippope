use std::collections::HashMap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut last: HashMap<u32, usize> = HashMap::with_capacity(n);
    let (mut start, mut total) = (0usize, 0u64);
    for r in 0..n {
        if let Some(p) = last.insert(it.next().unwrap(), r) {
            if p >= start {
                start = p + 1;
            }
        }
        total += (r - start + 1) as u64;
    }
    println!("{}", total);
}
