use std::io::Read;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: usize = it.next().unwrap().parse().unwrap();
    let g: Vec<&[u8]> = (0..n).map(|_| it.next().unwrap().as_bytes()).collect();
    let mut down = vec![1usize; n * n];
    for i in (0..n.saturating_sub(1)).rev() {
        for j in 0..n {
            if g[i][j] == g[i + 1][j] {
                down[i * n + j] = down[(i + 1) * n + j] + 1;
            }
        }
    }
    let mut res = [0i64; 26];
    for a in 0..n {
        let d = &down[a * n..a * n + n];
        for b in a..n {
            let h = b - a + 1;
            let mut run = 0u8;
            let mut sides = 0i64;
            for j in 0..n {
                let c = if g[a][j] == g[b][j] { g[a][j] } else { 0 };
                if c != run {
                    run = c;
                    sides = 0;
                }
                if c != 0 && d[j] >= h {
                    sides += 1;
                    res[(c - b'A') as usize] += sides;
                }
            }
        }
    }
    for i in 0..k {
        println!("{}", res[i]);
    }
}
