use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u64>().unwrap());
    let n = it.next().unwrap() as usize;
    let x = it.next().unwrap();
    let a: Vec<u64> = it.take(n).collect();
    let (mut sum, mut left, mut count) = (0u64, 0usize, 0u64);
    for &v in &a {
        sum += v;
        while sum > x {
            sum -= a[left];
            left += 1;
        }
        if sum == x {
            count += 1;
        }
    }
    println!("{}", count);
}
