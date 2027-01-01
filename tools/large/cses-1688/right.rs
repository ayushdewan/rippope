use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut up = vec![[1usize; 19]; n + 1];
    let mut depth = vec![0usize; n + 1];
    for i in 2..=n {
        let p = it.next().unwrap();
        up[i][0] = p;
        depth[i] = depth[p] + 1;
        for k in 1..19 {
            up[i][k] = up[up[i][k - 1]][k - 1];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut a = it.next().unwrap();
        let mut b = it.next().unwrap();
        if depth[a] < depth[b] {
            std::mem::swap(&mut a, &mut b);
        }
        let diff = depth[a] - depth[b];
        for k in 0..19 {
            if diff >> k & 1 == 1 {
                a = up[a][k];
            }
        }
        if a != b {
            for k in (0..19).rev() {
                if up[a][k] != up[b][k] {
                    a = up[a][k];
                    b = up[b][k];
                }
            }
            a = up[a][0];
        }
        out.push_str(&a.to_string());
        out.push('\n');
    }
    print!("{}", out);
}
