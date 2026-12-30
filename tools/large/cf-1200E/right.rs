use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace().skip(1).map(|w| w.as_bytes());
    let mut res = words.next().unwrap().to_vec();
    for w in words {
        let m = w.len();
        let mut fail = vec![0; m];
        let mut k = 0;
        for i in 1..m {
            while k > 0 && w[i] != w[k] {
                k = fail[k - 1];
            }
            if w[i] == w[k] {
                k += 1;
            }
            fail[i] = k;
        }
        k = 0;
        for &c in &res[res.len() - m.min(res.len())..] {
            while k > 0 && (k == m || c != w[k]) {
                k = fail[k - 1];
            }
            if c == w[k] {
                k += 1;
            }
        }
        res.extend_from_slice(&w[k..]);
    }
    println!("{}", String::from_utf8(res).unwrap());
}
