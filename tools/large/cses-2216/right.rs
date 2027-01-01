use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut pos = vec![0; n + 1];
    for i in 0..n {
        pos[it.next().unwrap()] = i;
    }
    let rounds = 1 + (2..=n).filter(|&v| pos[v] < pos[v - 1]).count();
    println!("{}", rounds);
}
