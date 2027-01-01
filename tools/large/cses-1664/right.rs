use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let movies: Vec<(usize, usize)> = (0..n).map(|_| (it.next().unwrap(), it.next().unwrap())).collect();
    let top = movies.iter().map(|m| m.1).max().unwrap();
    let far = 1000001;
    let mut first = vec![far; top + 2];
    for &(a, b) in &movies {
        first[a] = first[a].min(b);
    }
    for t in (1..=top).rev() {
        first[t] = first[t].min(first[t + 1]);
    }
    let mut up = vec![first];
    while (1usize << up.len()) <= n {
        let last = &up[up.len() - 1];
        let table: Vec<usize> = last.iter().map(|&t| if t <= top { last[t] } else { far }).collect();
        up.push(table);
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut a = it.next().unwrap();
        let b = it.next().unwrap();
        let mut found = 0;
        if a <= top {
            for k in (0..up.len()).rev() {
                let t = up[k][a];
                if t <= b {
                    a = t;
                    found += 1 << k;
                }
            }
        }
        out += &found.to_string();
        out.push('\n');
    }
    print!("{}", out);
}
