use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut tails: Vec<u32> = Vec::new();
    for x in text.split_ascii_whitespace().skip(1).map(|x| x.parse::<u32>().unwrap()) {
        let i = tails.partition_point(|&t| t < x);
        if i == tails.len() {
            tails.push(x);
        } else {
            tails[i] = x;
        }
    }
    println!("{}", tails.len());
}
