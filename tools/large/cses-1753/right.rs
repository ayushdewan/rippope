use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace();
    let s = words.next().unwrap().as_bytes();
    let p = words.next().unwrap().as_bytes();
    let m = p.len();
    let mut pi = vec![0usize; m];
    let mut j = 0;
    for i in 1..m {
        while j > 0 && p[i] != p[j] {
            j = pi[j - 1];
        }
        if p[i] == p[j] {
            j += 1;
        }
        pi[i] = j;
    }
    let mut found = 0u64;
    j = 0;
    for &c in s {
        while j > 0 && c != p[j] {
            j = pi[j - 1];
        }
        if c == p[j] {
            j += 1;
            if j == m {
                found += 1;
                j = pi[j - 1];
            }
        }
    }
    println!("{}", found);
}
