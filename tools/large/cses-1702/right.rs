use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let pre: Vec<usize> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut pos = vec![0; n + 1];
    for i in 0..n {
        pos[it.next().unwrap()] = i;
    }
    let mut todo = vec![(0, 0, n)];
    let mut out = Vec::with_capacity(n);
    while let Some((p, i, len)) = todo.pop() {
        let root = pre[p];
        out.push(root);
        let l = pos[root] - i;
        let r = len - 1 - l;
        if l > 0 {
            todo.push((p + 1, i, l));
        }
        if r > 0 {
            todo.push((p + 1 + l, i + l + 1, r));
        }
    }
    let mut text = String::new();
    for v in out.iter().rev() {
        text.push_str(&v.to_string());
        text.push(' ');
    }
    println!("{}", text);
}
