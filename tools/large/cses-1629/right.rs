use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<u32>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut movies: Vec<(u32, u32)> = (0..n)
        .map(|_| {
            let a = it.next().unwrap();
            (it.next().unwrap(), a)
        })
        .collect();
    movies.sort();
    let (mut count, mut last) = (0, 0);
    for (end, start) in movies {
        if start >= last {
            count += 1;
            last = end;
        }
    }
    println!("{}", count);
}
