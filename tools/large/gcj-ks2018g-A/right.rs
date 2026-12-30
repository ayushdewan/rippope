use std::io::{self, Read};

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let t = it.next().unwrap();
    for tc in 1..=t {
        let n = it.next().unwrap();
        let mut a: Vec<usize> = it.by_ref().take(n).collect();
        a.sort();
        let z = a.partition_point(|&x| x == 0);
        let mut total = if z > 1 { z * (z - 1) / 2 * (n - z) + z * (z - 1) * (z - 2) / 6 } else { 0 };
        let mut count = vec![0; 200_001]; // the numbers right of j
        for j in (z..n).rev() {
            for i in z..j {
                let product = a[i] * a[j];
                if product > 200_000 {
                    break;
                }
                total += count[product];
            }
            count[a[j]] += 1;
        }
        println!("Case #{}: {}", tc, total);
    }
}
