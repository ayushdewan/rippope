use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut total = 0;
    for (i, x) in it.enumerate() {
        if i & (n - 1) == i {
            total ^= x;
        }
    }
    println!("{}", total);
}
