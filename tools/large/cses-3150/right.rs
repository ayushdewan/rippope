use std::collections::HashMap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let mut last = HashMap::new();
    let mut ans = 0u64;
    for (i, v) in it.enumerate() {
        let before = last.insert(v, i + 1).unwrap_or(0);
        ans += (i + 1 - before) as u64 * (n - i) as u64;
    }
    println!("{}", ans);
}
