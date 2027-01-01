use std::io::*;
fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let (mut top, mut moves) = (0i64, 0i64);
    for x in s.split_ascii_whitespace().skip(1).map(|x| x.parse::<i64>().unwrap()) {
        top = top.max(x);
        moves += top - x;
    }
    println!("{}", moves);
}
