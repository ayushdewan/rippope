use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let n: usize = text.trim().parse().unwrap();
    if n == 2 || n == 3 {
        println!("NO SOLUTION");
        return;
    }
    let mut out = String::new();
    for x in (2..=n).step_by(2).chain((1..=n).step_by(2)) {
        out.push_str(&x.to_string());
        out.push(' ');
    }
    println!("{}", out);
}
