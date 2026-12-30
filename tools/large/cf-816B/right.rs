use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap() as i32;
    let q = it.next().unwrap();
    let mut d = vec![0i32; 200002];
    for _ in 0..n {
        d[it.next().unwrap()] += 1;
        d[it.next().unwrap() + 1] -= 1;
    }
    let mut good = vec![0; 200002];
    for t in 1..200001 {
        d[t] += d[t - 1];
        good[t] = good[t - 1] + (d[t] >= k) as i32;
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        out += &(good[b] - good[a - 1]).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
