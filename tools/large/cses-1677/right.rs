use std::collections::HashSet;
use std::io::*;

fn join(p: &mut [usize], mut a: usize, mut b: usize, count: &mut usize) {
    while p[a] != a {
        p[a] = p[p[a]];
        a = p[a];
    }
    while p[b] != b {
        p[b] = p[p[b]];
        b = p[b];
    }
    if a != b {
        p[a] = b;
        *count -= 1;
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let m = it.next().unwrap();
    let k = it.next().unwrap();
    let mut pair = || {
        let a = it.next().unwrap();
        let b = it.next().unwrap();
        (a.min(b), a.max(b))
    };
    let edges: Vec<(usize, usize)> = (0..m).map(|_| pair()).collect();
    let broken: Vec<(usize, usize)> = (0..k).map(|_| pair()).collect();
    let gone: HashSet<(usize, usize)> = broken.iter().copied().collect();
    let mut parent: Vec<usize> = (0..=n).collect();
    let mut count = n;
    for &(a, b) in &edges {
        if !gone.contains(&(a, b)) {
            join(&mut parent, a, b, &mut count);
        }
    }
    let mut answer = vec![0; k];
    for i in (0..k).rev() {
        answer[i] = count;
        join(&mut parent, broken[i].0, broken[i].1, &mut count);
    }
    let out: Vec<String> = answer.iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
