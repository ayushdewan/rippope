use std::io::*;

fn transform(a: &mut [i64]) {
    let mut h = 1;
    while h < a.len() {
        for block in a.chunks_mut(2 * h) {
            let (x, y) = block.split_at_mut(h);
            for (u, v) in x.iter_mut().zip(y.iter_mut()) {
                let (s, t) = (*u, *v);
                *u = s + t;
                *v = s - t;
            }
        }
        h *= 2;
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut prefixes = vec![0usize; n + 1];
    for i in 0..n {
        prefixes[i + 1] = prefixes[i] ^ it.next().unwrap();
    }
    let size = (prefixes.iter().max().unwrap() + 1).next_power_of_two();
    let mut cnt = vec![0u32; size];
    for &v in &prefixes {
        cnt[v] += 1;
    }
    let mut a: Vec<i64> = cnt.iter().map(|&c| (c > 0) as i64).collect();
    transform(&mut a);
    for x in a.iter_mut() {
        *x *= *x;
    }
    transform(&mut a);
    a[0] = cnt.iter().any(|&c| c > 1) as i64;
    let found: Vec<String> = (0..size).filter(|&v| a[v] != 0).map(|v| v.to_string()).collect();
    println!("{}\n{}", found.len(), found.join(" "));
}
