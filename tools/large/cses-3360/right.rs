use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: u8 = it.next().unwrap().parse().unwrap();
    let g: Vec<&[u8]> = (0..n).map(|_| it.next().unwrap().as_bytes()).collect();
    let mut seen = vec![0u8; n * n];
    let mut cols = Vec::new();
    let mut out = String::new();
    for letter in b'A'..b'A' + k {
        let mut found = false;
        for row in &g {
            cols.clear();
            cols.extend((0..n).filter(|&j| row[j] == letter));
            'pairs: for i in 0..cols.len() {
                for j in i + 1..cols.len() {
                    let cell = &mut seen[cols[i] * n + cols[j]];
                    if *cell == letter {
                        found = true;
                        break 'pairs;
                    }
                    *cell = letter;
                }
            }
            if found {
                break;
            }
        }
        out += if found { "YES\n" } else { "NO\n" };
    }
    print!("{}", out);
}
