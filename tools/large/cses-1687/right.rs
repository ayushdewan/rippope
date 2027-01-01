use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut up = vec![vec![0usize; n + 1]; 19];
    for i in 2..=n {
        up[0][i] = it.next().unwrap();
    }
    for j in 1..19 {
        for i in 1..=n {
            up[j][i] = up[j - 1][up[j - 1][i]];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut x = it.next().unwrap();
        let k = it.next().unwrap();
        for j in 0..19 {
            if k >> j & 1 == 1 {
                x = up[j][x];
            }
        }
        if x == 0 {
            out.push_str("-1\n");
        } else {
            out.push_str(&x.to_string());
            out.push('\n');
        }
    }
    print!("{}", out);
}
