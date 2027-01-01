use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let a: Vec<usize> = text.split_ascii_whitespace().skip(1).map(|w| w.parse().unwrap()).collect();
    let top = *a.iter().max().unwrap();
    let mut count = vec![0u32; top + 1];
    for &x in &a {
        count[x] += 1;
    }
    for g in (1..=top).rev() {
        let mut found = 0;
        let mut m = g;
        while m <= top && found < 2 {
            found += count[m];
            m += g;
        }
        if found >= 2 {
            println!("{}", g);
            return;
        }
    }
}
