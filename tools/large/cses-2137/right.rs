use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let words = (n + 63) / 64;
    let mut bits = vec![0u64; n * words];
    for i in 0..n {
        for (j, c) in it.next().unwrap().bytes().enumerate() {
            if c == b'1' {
                bits[i * words + j / 64] |= 1 << (j % 64);
            }
        }
    }
    let rows: Vec<&[u64]> = bits.chunks(words).collect();
    let mut total = 0u64;
    for i in 0..n {
        for j in i + 1..n {
            let c: u64 = rows[i].iter().zip(rows[j]).map(|(a, b)| (a & b).count_ones() as u64).sum();
            total += c * c.saturating_sub(1) / 2;
        }
    }
    println!("{}", total);
}
