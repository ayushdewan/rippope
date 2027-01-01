use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let mut x = vec![0; n + 1];
    let mut pos = vec![0; n + 2];
    for i in 1..=n {
        x[i] = it.next().unwrap();
        pos[x[i]] = i;
    }
    pos[n + 1] = n + 1;
    let mut rounds = 1 + (2..=n).filter(|&v| pos[v] < pos[v - 1]).count();
    let mut out = String::new();
    for _ in 0..m {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        let (u, v) = (x[a], x[b]);
        let mut touched = [u, u + 1, v, v + 1];
        touched.sort();
        for i in 0..4 {
            let w = touched[i];
            if (i == 0 || touched[i - 1] != w) && w >= 2 && pos[w] < pos[w - 1] {
                rounds -= 1;
            }
        }
        x.swap(a, b);
        pos[u] = b;
        pos[v] = a;
        for i in 0..4 {
            let w = touched[i];
            if (i == 0 || touched[i - 1] != w) && w >= 2 && pos[w] < pos[w - 1] {
                rounds += 1;
            }
        }
        out += &rounds.to_string();
        out.push('\n');
    }
    print!("{}", out);
}
