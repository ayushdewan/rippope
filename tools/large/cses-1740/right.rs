use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let mut events = Vec::new();
    let mut ys = Vec::new();
    for _ in 0..n {
        let (x1, y1, x2, y2) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
        ys.push(y1);
        if y1 == y2 {
            events.push((x1, 2, y1, y1));
            events.push((x2, 0, y1, y1));
        } else {
            events.push((x1, 1, y1, y2));
            ys.push(y2);
        }
    }
    ys.sort_unstable();
    ys.dedup();
    events.sort_unstable();
    let size = ys.len();
    let mut tree = vec![0i64; size + 1];
    let mut total = 0i64;
    for (_, kind, y1, y2) in events {
        let low = ys.partition_point(|&y| y < y1);
        if kind == 1 {
            let mut i = ys.partition_point(|&y| y <= y2);
            while i > 0 {
                total += tree[i];
                i &= i - 1;
            }
            let mut i = low;
            while i > 0 {
                total -= tree[i];
                i &= i - 1;
            }
        } else {
            let d = if kind == 2 { 1 } else { -1 };
            let mut i = low + 1;
            while i <= size {
                tree[i] += d;
                i += i & i.wrapping_neg();
            }
        }
    }
    println!("{}", total);
}
