use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let a: Vec<i64> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut pref = 0;
    let mut p: Vec<i64> = a.iter().map(|&x| {
        pref += x - it.next().unwrap();
        pref
    }).collect();
    let mid = *p.select_nth_unstable(n / 2).1;
    let ans: i64 = p.iter().map(|&v| (v - mid).abs()).sum();
    println!("{}", ans);
}
