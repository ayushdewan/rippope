use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let n: u64 = text.trim().parse().unwrap();
    let total = n * (n + 1) / 2;
    if total % 2 == 1 {
        println!("NO");
        return;
    }
    let mut target = total / 2;
    let mut a = Vec::new();
    let mut b = Vec::new();
    for i in (1..=n).rev() {
        if i <= target {
            a.push(i);
            target -= i;
        } else {
            b.push(i);
        }
    }
    let mut out = String::from("YES\n");
    for part in [a, b] {
        out.push_str(&part.len().to_string());
        out.push('\n');
        for x in part {
            out.push_str(&x.to_string());
            out.push(' ');
        }
        out.push('\n');
    }
    print!("{}", out);
}
