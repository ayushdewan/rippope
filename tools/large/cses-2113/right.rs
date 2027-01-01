use std::io::*;

fn fft(re: &mut [(f64, f64)], invert: bool) {
    let n = re.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 { j ^= bit; bit >>= 1; }
        j ^= bit;
        if i < j { re.swap(i, j); }
    }
    let mut len = 2;
    while len <= n {
        let half = len / 2;
        let angle = 2.0 * std::f64::consts::PI / len as f64 * if invert { -1.0 } else { 1.0 };
        let w: Vec<(f64, f64)> = (0..half).map(|i| { let (s, c) = (angle * i as f64).sin_cos(); (c, s) }).collect();
        for block in re.chunks_mut(len) {
            let (low, high) = block.split_at_mut(half);
            for ((x, y), &(c, s)) in low.iter_mut().zip(high.iter_mut()).zip(&w) {
                let v = (y.0 * c - y.1 * s, y.0 * s + y.1 * c);
                let u = *x;
                *x = (u.0 + v.0, u.1 + v.1);
                *y = (u.0 - v.0, u.1 - v.1);
            }
        }
        len <<= 1;
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let m = it.next().unwrap() as usize;
    let count = n + m - 1;
    let size = count.next_power_of_two();
    let mut a = vec![(0.0, 0.0); size];
    let mut b = vec![(0.0, 0.0); size];
    for i in 0..n { a[i].0 = it.next().unwrap() as f64; }
    for j in 0..m { b[m - 1 - j].0 = it.next().unwrap() as f64; }
    fft(&mut a, false);
    fft(&mut b, false);
    for i in 0..size {
        let (x, y) = (a[i], b[i]);
        a[i] = (x.0 * y.0 - x.1 * y.1, x.0 * y.1 + x.1 * y.0);
    }
    fft(&mut a, true);
    let out: Vec<String> = a[..count].iter().map(|v| ((v.0 / size as f64).round() as u64).to_string()).collect();
    println!("{}", out.join(" "));
}
