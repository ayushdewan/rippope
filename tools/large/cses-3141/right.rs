use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut size = 1;
    while size <= n {
        size *= 2;
    }
    let mut count = vec![0usize; size];
    for x in it {
        count[x] += 1;
    }
    let m = 1_000_000_007u32;
    let mut step = 1;
    while step < size {
        for a in 0..size {
            if a & step == 0 {
                count[a] += count[a | step];
            }
        }
        step *= 2;
    }
    let mut power = vec![1u32; n + 1];
    for i in 1..=n {
        power[i] = power[i - 1] * 2 % m;
    }
    let mut f: Vec<u32> = count.iter().map(|&c| (power[c] + m - 1) % m).collect();
    step = 1;
    while step < size {
        for a in 0..size {
            if a & step == 0 {
                f[a] = (f[a] + m - f[a | step]) % m;
            }
        }
        step *= 2;
    }
    let mut out = String::new();
    for k in 0..=n {
        out.push_str(&f[k].to_string());
        out.push(' ');
    }
    println!("{}", out.trim_end());
}
