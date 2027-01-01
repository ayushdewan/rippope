use std::io::Read;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    let mut tops: Vec<u32> = Vec::new();
    for word in text.split_ascii_whitespace().skip(1) {
        let x: u32 = word.parse().unwrap();
        let i = tops.partition_point(|&t| t <= x);
        if i == tops.len() {
            tops.push(x);
        } else {
            tops[i] = x;
        }
    }
    println!("{}", tops.len());
}
