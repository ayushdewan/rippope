use std::collections::HashMap;
use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let s = text.trim().as_bytes();
    let mut id = [usize::MAX; 256];
    let mut k = 0;
    for &c in s {
        if id[c as usize] == usize::MAX {
            id[c as usize] = k;
            k += 1;
        }
    }
    let n = s.len() as u64;
    if k == 1 {
        println!("{}", n * (n + 1) / 2);
        return;
    }
    let mut seen: HashMap<[i32; 25], u64> = HashMap::with_capacity(s.len() + 1);
    let mut diff = [0i32; 25];
    seen.insert(diff, 1);
    let mut total = 0;
    for &c in s {
        let i = id[c as usize];
        if i == 0 {
            for d in diff.iter_mut().take(k - 1) {
                *d -= 1;
            }
        } else {
            diff[i - 1] += 1;
        }
        let e = seen.entry(diff).or_insert(0);
        total += *e;
        *e += 1;
    }
    println!("{}", total);
}
