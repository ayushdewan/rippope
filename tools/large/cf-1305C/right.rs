use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let v: Vec<i64> = text.split_ascii_whitespace().map(|x| x.parse().unwrap()).collect();
    let (n, m, a) = (v[0], v[1], &v[2..]);
    if n > m {
        println!("0");
        return;
    }
    let mut res = 1 % m;
    for i in 0..a.len() {
        for j in 0..i {
            res = res * (a[i] - a[j]).abs() % m;
        }
    }
    println!("{}", res);
}
