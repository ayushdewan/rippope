use std::collections::HashMap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let x = it.next().unwrap();
    let mut seen: HashMap<i64, i64> = HashMap::with_capacity(n + 1);
    seen.insert(0, 1);
    let (mut total, mut found) = (0i64, 0i64);
    for a in it {
        total += a;
        if let Some(c) = seen.get(&(total - x)) {
            found += c;
        }
        *seen.entry(total).or_insert(0) += 1;
    }
    println!("{}", found);
}
