use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut open: Vec<(usize, usize)> = Vec::new();
    let mut out = String::new();
    for i in 1..=n {
        let x = it.next().unwrap();
        while open.last().map_or(false, |&(v, _)| v >= x) {
            open.pop();
        }
        out += &open.last().map_or(0, |&(_, p)| p).to_string();
        out.push(' ');
        open.push((x, i));
    }
    println!("{}", out);
}
