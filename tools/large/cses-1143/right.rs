use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let m = it.next().unwrap() as usize;
    let size = n.next_power_of_two();
    let mut tree = vec![0u32; 2 * size];
    for i in 0..n {
        tree[size + i] = it.next().unwrap();
    }
    for i in (1..size).rev() {
        tree[i] = tree[2 * i].max(tree[2 * i + 1]);
    }
    let mut out = String::new();
    for _ in 0..m {
        let r = it.next().unwrap();
        let mut hotel = 0;
        if tree[1] >= r {
            let mut u = 1;
            while u < size {
                u *= 2;
                if tree[u] < r {
                    u += 1;
                }
            }
            hotel = u - size + 1;
            tree[u] -= r;
            u /= 2;
            while u > 0 {
                tree[u] = tree[2 * u].max(tree[2 * u + 1]);
                u /= 2;
            }
        }
        out += &hotel.to_string();
        out.push(' ');
    }
    println!("{}", out);
}
