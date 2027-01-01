use std::io::Read;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut x = Vec::with_capacity(n);
    let mut y = Vec::with_capacity(n);
    for _ in 0..n {
        x.push(it.next().unwrap());
        y.push(it.next().unwrap());
    }
    let mut total: i128 = 0;
    for a in [&mut x, &mut y] {
        a.sort_unstable();
        for (i, &v) in a.iter().enumerate() {
            total += v as i128 * (2 * i as i128 - n as i128 + 1);
        }
    }
    println!("{}", total);
}
