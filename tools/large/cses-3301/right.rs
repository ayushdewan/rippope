use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut stack: Vec<(i64, i64)> = Vec::new();
    let mut out = String::new();
    for _ in 0..n {
        let mut s = it.next().unwrap();
        let mut k = 1i64;
        while let Some(&(t, m)) = stack.last() {
            if t * k < s * m {
                break;
            }
            s += t;
            k += m;
            stack.pop();
        }
        stack.push((s, k));
        out += &k.to_string();
        out.push(' ');
    }
    println!("{}", out);
}
