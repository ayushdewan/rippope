use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap() as usize;
    let mut pref = vec![0i64; n + 1];
    for i in 1..=n {
        pref[i] = pref[i - 1] + it.next().unwrap();
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = it.next().unwrap() as usize;
        let b = it.next().unwrap() as usize;
        out += &(pref[b] - pref[a - 1]).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
