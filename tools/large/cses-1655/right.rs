use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut next: Vec<[u32; 2]> = Vec::with_capacity(31 * (n + 1));
    next.push([0, 0]);
    let mut insert = |next: &mut Vec<[u32; 2]>, value: usize| {
        let mut u = 0;
        for b in (0..30).rev() {
            let bit = (value >> b) & 1;
            if next[u][bit] == 0 {
                next[u][bit] = next.len() as u32;
                next.push([0, 0]);
            }
            u = next[u][bit] as usize;
        }
    };
    insert(&mut next, 0);
    let (mut pref, mut best) = (0, 0);
    for x in it.take(n) {
        pref ^= x;
        let (mut u, mut found) = (0, 0);
        for b in (0..30).rev() {
            let bit = (pref >> b) & 1;
            if next[u][bit ^ 1] != 0 {
                found |= 1 << b;
                u = next[u][bit ^ 1] as usize;
            } else {
                u = next[u][bit] as usize;
            }
        }
        best = best.max(found);
        insert(&mut next, pref);
    }
    println!("{}", best);
}
