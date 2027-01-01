use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut v: Vec<(i64, i64, i64)> = (0..n)
        .map(|_| {
            let a = it.next().unwrap();
            let b = it.next().unwrap();
            (b, a, it.next().unwrap())
        })
        .collect();
    v.sort_unstable();
    let mut best = vec![0i64; n + 1];
    for i in 0..n {
        let (_, a, p) = v[i];
        let j = v[..i].partition_point(|x| x.0 < a);
        best[i + 1] = best[i].max(best[j] + p);
    }
    println!("{}", best[n]);
}
