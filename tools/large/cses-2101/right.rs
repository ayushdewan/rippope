use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let (n, m, q) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
    let mut par: Vec<usize> = (0..=n).collect();
    let mut size = vec![1usize; n + 1];
    let mut when = vec![0usize; n + 1];
    for day in 1..=m {
        let (mut a, mut b) = (it.next().unwrap(), it.next().unwrap());
        while par[a] != a {
            a = par[a];
        }
        while par[b] != b {
            b = par[b];
        }
        if a == b {
            continue;
        }
        if size[a] < size[b] {
            std::mem::swap(&mut a, &mut b);
        }
        par[b] = a;
        size[a] += size[b];
        when[b] = day;
    }
    let mut out = String::new();
    for _ in 0..q {
        let (mut a, mut b) = (it.next().unwrap(), it.next().unwrap());
        let mut ans = 0i64;
        while a != b {
            if par[a] == a && par[b] == b {
                ans = -1;
                break;
            }
            if par[b] == b || (par[a] != a && when[a] < when[b]) {
                ans = ans.max(when[a] as i64);
                a = par[a];
            } else {
                ans = ans.max(when[b] as i64);
                b = par[b];
            }
        }
        out.push_str(&format!("{}\n", ans));
    }
    print!("{}", out);
}
