use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let s = it.next().unwrap().as_bytes();
    let mut seen = [false; 128];
    for &c in s {
        seen[c as usize] = true;
    }
    let kinds = seen.iter().filter(|&&x| x).count();
    let mut count = [0u32; 128];
    let (mut have, mut l, mut best) = (0, 0, n);
    for r in 0..n {
        count[s[r] as usize] += 1;
        if count[s[r] as usize] == 1 {
            have += 1;
        }
        while have == kinds {
            best = best.min(r - l + 1);
            count[s[l] as usize] -= 1;
            if count[s[l] as usize] == 0 {
                have -= 1;
            }
            l += 1;
        }
    }
    println!("{}", best);
}
