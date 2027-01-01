use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|t| t.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap();
    let mut a: Vec<usize> = it.collect();
    let (d, mut step, mut len) = (n - k, 1, n);
    while step <= d {
        if d & step != 0 {
            len -= step;
            for i in 0..len {
                a[i] ^= a[i + step];
            }
        }
        step *= 2;
    }
    let out: Vec<String> = a[..k].iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
