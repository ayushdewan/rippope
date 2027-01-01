use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut size = 1;
    while size < n {
        size *= 2;
    }
    let mut t = vec![(0i32, 0i32, 0i32); 2 * size];
    let mut out = String::new();
    for _ in 0..n {
        let mut x = size + it.next().unwrap() - 1;
        let v = if it.next().unwrap() == 1 { 1 } else { -1 };
        t[x] = (v, v.min(0), v.max(0));
        x /= 2;
        while x > 0 {
            let (a, b) = (t[2 * x], t[2 * x + 1]);
            t[x] = (a.0 + b.0, b.1.min(b.0 + a.1), b.2.max(b.0 + a.2));
            x /= 2;
        }
        out.push_str(if t[1].1 >= 0 { ">\n" } else if t[1].2 <= 0 { "<\n" } else { "?\n" });
    }
    print!("{}", out);
}
