use std::io::Read;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: usize = it.next().unwrap().parse().unwrap();
    let mut total = [0i64; 26];
    let mut prev: &[u8] = &[];
    let mut pd = vec![0u32; n];
    let mut cd = vec![0u32; n];
    for r in 0..n {
        let row = it.next().unwrap().as_bytes();
        for c in 0..n {
            let mut v = 1;
            if r > 0 && c > 0 && row[c] == prev[c] && row[c] == row[c - 1] && row[c] == prev[c - 1] {
                v = 1 + pd[c].min(cd[c - 1]).min(pd[c - 1]);
            }
            cd[c] = v;
            total[(row[c] - b'A') as usize] += v as i64;
        }
        prev = row;
        std::mem::swap(&mut pd, &mut cd);
    }
    for i in 0..k {
        println!("{}", total[i]);
    }
}
