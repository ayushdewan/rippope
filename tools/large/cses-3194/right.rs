use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|t| t.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = n.next_power_of_two();
    let mut f = vec![0usize; m];
    for i in 0..n {
        f[i] = it.next().unwrap();
    }
    let mut bit = 1;
    while bit < m {
        for mask in 0..m {
            if mask & bit != 0 {
                f[mask] ^= f[mask ^ bit];
            }
        }
        bit *= 2;
    }
    let out: Vec<String> = f[..n].iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
