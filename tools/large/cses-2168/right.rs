use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let mut a: Vec<(i64, i64, usize)> = (0..n)
        .map(|i| {
            let x = it.next().unwrap();
            let y = it.next().unwrap();
            (x, -y, i)
        })
        .collect();
    a.sort_unstable();
    let mut contains = vec![b'0'; n];
    let mut contained = vec![b'0'; n];
    let mut top = 0;
    for &(_, y, i) in &a {
        if -y <= top {
            contained[i] = b'1';
        }
        top = top.max(-y);
    }
    let mut low = i64::MAX;
    for &(_, y, i) in a.iter().rev() {
        if -y >= low {
            contains[i] = b'1';
        }
        low = low.min(-y);
    }
    let mut out = String::new();
    for row in [contains, contained] {
        for (i, c) in row.iter().enumerate() {
            if i > 0 {
                out.push(' ');
            }
            out.push(*c as char);
        }
        out.push('\n');
    }
    print!("{}", out);
}
