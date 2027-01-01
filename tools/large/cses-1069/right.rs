use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let s = text.split_ascii_whitespace().next().unwrap().as_bytes();
    let (mut best, mut cur) = (1, 1);
    for i in 1..s.len() {
        cur = if s[i] == s[i - 1] { cur + 1 } else { 1 };
        if cur > best {
            best = cur;
        }
    }
    println!("{}", best);
}
