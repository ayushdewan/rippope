use std::collections::BTreeMap;
use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let mut left: BTreeMap<i64, u32> = BTreeMap::new();
    for _ in 0..n {
        *left.entry(it.next().unwrap()).or_insert(0) += 1;
    }
    let mut out = String::new();
    for _ in 0..m {
        let t = it.next().unwrap();
        if let Some((&h, c)) = left.range_mut(..=t).next_back() {
            *c -= 1;
            if *c == 0 {
                left.remove(&h);
            }
            out.push_str(&h.to_string());
        } else {
            out.push_str("-1");
        }
        out.push('\n');
    }
    print!("{}", out);
}
