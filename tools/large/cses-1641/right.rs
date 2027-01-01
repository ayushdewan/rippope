use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|v| v.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let x = it.next().unwrap();
    let mut a: Vec<(i64, usize)> = (0..n).map(|i| (it.next().unwrap(), i + 1)).collect();
    a.sort();
    for i in 0..n.saturating_sub(2) {
        let (mut l, mut r) = (i + 1, n - 1);
        while l < r {
            let s = a[i].0 + a[l].0 + a[r].0;
            if s == x {
                println!("{} {} {}", a[i].1, a[l].1, a[r].1);
                return;
            }
            if s < x {
                l += 1;
            } else {
                r -= 1;
            }
        }
    }
    println!("IMPOSSIBLE");
}
