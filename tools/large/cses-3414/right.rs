use std::io::Read;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: usize = it.next().unwrap().parse().unwrap();
    let mut total = [0i64; 26];
    let mut prv: &[u8] = &[];
    let mut h = vec![0i64; n];
    let mut st = vec![0usize; n];
    let mut sum = vec![0i64; n];
    for i in 0..n {
        let row = it.next().unwrap().as_bytes();
        for j in 0..n {
            h[j] = if i > 0 && row[j] == prv[j] { h[j] + 1 } else { 1 };
        }
        let (mut top, mut start) = (0, 0);
        for j in 0..n {
            if j > 0 && row[j] != row[j - 1] {
                top = 0;
                start = j;
            }
            while top > 0 && h[st[top - 1]] >= h[j] {
                top -= 1;
            }
            sum[j] = if top > 0 {
                sum[st[top - 1]] + h[j] * (j - st[top - 1]) as i64
            } else {
                h[j] * (j - start + 1) as i64
            };
            st[top] = j;
            top += 1;
            total[(row[j] - b'A') as usize] += sum[j];
        }
        prv = row;
    }
    for c in 0..k {
        println!("{}", total[c]);
    }
}
