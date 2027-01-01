use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut count = vec![0i64; n as usize];
    count[0] = 1;
    let (mut total, mut found) = (0i64, 0i64);
    for a in it {
        total = (total + a).rem_euclid(n);
        found += count[total as usize];
        count[total as usize] += 1;
    }
    println!("{}", found);
}
