use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut pref = vec![0usize; n + 1];
    for i in 1..=n {
        pref[i] = pref[i - 1] ^ it.next().unwrap();
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        out += &(pref[b] ^ pref[a - 1]).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
