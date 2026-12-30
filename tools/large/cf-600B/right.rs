use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i32>().unwrap());
    let n = it.next().unwrap() as usize;
    let _m = it.next().unwrap();
    let mut a: Vec<i32> = it.by_ref().take(n).collect();
    a.sort();
    let out: Vec<String> = it.map(|b| a.partition_point(|&x| x <= b).to_string()).collect();
    println!("{}", out.join(" "));
}
