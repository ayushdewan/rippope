use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let mut read = || it.next().unwrap();
    for tc in 1..=read() {
        let (a, b) = (read(), read());
        let mut top = 1;
        while top * 10 <= a {
            top *= 10;
        }
        let mut pairs = 0u64;
        for n in a..=b {
            let mut m = n / 10 + n % 10 * top;
            while m != n {
                if m > n && m <= b {
                    pairs += 1;
                }
                m = m / 10 + m % 10 * top;
            }
        }
        println!("Case #{}: {}", tc, pairs);
    }
}
