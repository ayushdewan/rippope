use std::io::{self, Read};

struct Fenwick(Vec<i64>);

impl Fenwick {
    fn add(&mut self, mut i: usize, x: i64) {
        while i < self.0.len() {
            self.0[i] += x;
            i += i & i.wrapping_neg();
        }
    }
    fn sum(&self, mut i: usize) -> i64 {
        let mut s = 0;
        while i > 0 {
            s += self.0[i];
            i &= i - 1;
        }
        s
    }
}

fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let t: usize = it.next().unwrap().parse().unwrap();
    for tc in 1..=t {
        let n: usize = it.next().unwrap().parse().unwrap();
        let q: usize = it.next().unwrap().parse().unwrap();
        let mut a = vec![0i64; n + 1];
        let (mut one, mut many) = (Fenwick(vec![0; n + 1]), Fenwick(vec![0; n + 1])); // sums of +-a and of +-a * i
        for i in 1..=n {
            a[i] = it.next().unwrap().parse().unwrap();
            let x = if i % 2 == 1 { a[i] } else { -a[i] };
            one.add(i, x);
            many.add(i, x * i as i64);
        }
        let mut total = 0;
        for _ in 0..q {
            let update = it.next().unwrap() == "U";
            let x: usize = it.next().unwrap().parse().unwrap();
            let y: usize = it.next().unwrap().parse().unwrap();
            if update {
                let d = if x % 2 == 1 { y as i64 - a[x] } else { a[x] - y as i64 };
                a[x] = y as i64;
                one.add(x, d);
                many.add(x, d * x as i64);
            } else {
                let s = many.sum(y) - many.sum(x - 1) - (x as i64 - 1) * (one.sum(y) - one.sum(x - 1));
                total += if x % 2 == 1 { s } else { -s };
            }
        }
        println!("Case #{}: {}", tc, total);
    }
}
