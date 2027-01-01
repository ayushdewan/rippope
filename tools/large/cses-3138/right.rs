use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let s = text.trim().as_bytes();
    let n = s.len();
    let mut next = vec![[0usize; 26]; n + 3];
    let mut len = vec![0i64; n + 3];
    let mut link = vec![0usize; n + 3];
    link[0] = 1;
    link[1] = 1;
    len[1] = -1;
    let mut size = 2;
    let mut last = 0;
    let mut out = String::new();
    for i in 0..n {
        let c = (s[i] - b'a') as usize;
        let fits = |v: usize, len: &Vec<i64>| {
            let j = i as i64 - 1 - len[v];
            j >= 0 && s[j as usize] == s[i]
        };
        let mut cur = last;
        while !fits(cur, &len) {
            cur = link[cur];
        }
        if next[cur][c] == 0 {
            let now = size;
            size += 1;
            len[now] = len[cur] + 2;
            if cur != 1 {
                let mut t = link[cur];
                while !fits(t, &len) {
                    t = link[t];
                }
                link[now] = next[t][c];
            }
            next[cur][c] = now;
        }
        last = next[cur][c];
        out.push_str(&len[last].to_string());
        out.push(' ');
    }
    println!("{}", out.trim_end());
}
