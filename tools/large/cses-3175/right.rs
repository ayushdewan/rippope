use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let n: usize = s.trim().parse().unwrap();
    if n == 2 || n == 3 {
        println!("NO SOLUTION");
        return;
    }
    let mut answer: Vec<usize> = Vec::with_capacity(n);
    let (mut base, mut rest) = (0, n);
    while rest > 8 {
        for x in [1, 3, 5, 2, 4] {
            answer.push(base + x);
        }
        base += 5;
        rest -= 5;
    }
    let tail: &[usize] = match rest {
        1 => &[1],
        4 => &[2, 4, 1, 3],
        5 => &[1, 3, 5, 2, 4],
        6 => &[1, 3, 5, 2, 4, 6],
        7 => &[1, 3, 5, 2, 6, 4, 7],
        _ => &[1, 3, 5, 2, 6, 8, 4, 7],
    };
    for &x in tail {
        answer.push(base + x);
    }
    let out: Vec<String> = answer.iter().map(|x| x.to_string()).collect();
    println!("{}", out.join(" "));
}
