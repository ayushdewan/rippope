use std::collections::HashMap;
use std::fmt::Write;
use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|w| w.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let x: Vec<usize> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut by_r = vec![Vec::new(); n + 1];
    for i in 0..q {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        by_r[b].push((a, i));
    }
    let mut tree = vec![0i32; n + 1];
    let mut last: HashMap<usize, usize> = HashMap::new();
    let mut ans = vec![0i32; q];
    let mut total = 0;
    for r in 1..=n {
        match last.insert(x[r - 1], r) {
            Some(mut i) => {
                while i <= n {
                    tree[i] -= 1;
                    i += i & i.wrapping_neg();
                }
            }
            None => total += 1,
        }
        let mut i = r;
        while i <= n {
            tree[i] += 1;
            i += i & i.wrapping_neg();
        }
        for &(a, id) in &by_r[r] {
            let mut i = a - 1;
            let mut s = total;
            while i > 0 {
                s -= tree[i];
                i &= i - 1;
            }
            ans[id] = s;
        }
    }
    let mut out = String::new();
    for v in ans {
        writeln!(out, "{}", v).unwrap();
    }
    print!("{}", out);
}
