use std::fmt::Write;
use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut words = text.split_ascii_whitespace().map(|w| w.parse::<u32>().unwrap());
    let n = words.next().unwrap() as usize;
    let k = words.next().unwrap() as usize;
    let a: Vec<u32> = words.collect();
    let mut values = a.clone();
    values.sort_unstable();
    values.dedup();
    let m = values.len();
    let place: Vec<usize> = a.iter().map(|&x| values.partition_point(|&v| v < x) + 1).collect();
    let mut count = vec![0i32; m + 1];
    let mut start = 1;
    while start * 2 <= m {
        start *= 2;
    }
    let mut out = String::new();
    for i in 0..n {
        let mut j = place[i];
        while j <= m {
            count[j] += 1;
            j += j & j.wrapping_neg();
        }
        if i >= k {
            let mut j = place[i - k];
            while j <= m {
                count[j] -= 1;
                j += j & j.wrapping_neg();
            }
        }
        if i + 1 >= k {
            let (mut pos, mut left, mut step) = (0, ((k + 1) / 2) as i32, start);
            while step > 0 {
                if pos + step <= m && count[pos + step] < left {
                    pos += step;
                    left -= count[pos];
                }
                step /= 2;
            }
            write!(out, "{} ", values[pos]).unwrap();
        }
    }
    println!("{}", out);
}
