use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let t = it.next().unwrap();
    for tc in 1..=t {
        let n = it.next().unwrap() as usize;
        let mut sums = vec![0i64];
        for i in 0..n {
            sums.push(sums[i] + it.next().unwrap());
        }
        let low = *sums.iter().min().unwrap();
        let high = *sums.iter().max().unwrap();
        let mut count = vec![0u32; (high - low + 1) as usize]; // earlier prefix sums
        let (mut least, mut total) = (0, 0u64);
        for x in sums {
            least = least.min(x);
            let mut r = 0;
            while x - r * r >= least {
                total += count[(x - r * r - low) as usize] as u64;
                r += 1;
            }
            count[(x - low) as usize] += 1;
        }
        println!("Case #{}: {}", tc, total);
    }
}
