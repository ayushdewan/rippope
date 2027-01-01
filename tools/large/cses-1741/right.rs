use std::io::*;

struct Tree {
    ys: Vec<i64>,
    count: Vec<i32>,
    len: Vec<i64>,
}

impl Tree {
    fn update(&mut self, node: usize, l: usize, r: usize, a: usize, b: usize, d: i32) {
        if a <= l && r <= b {
            self.count[node] += d;
        } else {
            let m = (l + r) / 2;
            if a <= m {
                self.update(2 * node, l, m, a, b, d);
            }
            if b > m {
                self.update(2 * node + 1, m + 1, r, a, b, d);
            }
        }
        self.len[node] = if self.count[node] > 0 {
            self.ys[r + 1] - self.ys[l]
        } else if l == r {
            0
        } else {
            self.len[2 * node] + self.len[2 * node + 1]
        };
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap();
    let rects: Vec<[i64; 4]> = (0..n).map(|_| [it.next().unwrap(), it.next().unwrap(), it.next().unwrap(), it.next().unwrap()]).collect();
    let mut ys: Vec<i64> = rects.iter().flat_map(|r| [r[1], r[3]]).collect();
    ys.sort_unstable();
    ys.dedup();
    let m = ys.len() - 1;
    let mut events = Vec::with_capacity(rects.len() * 2);
    for r in &rects {
        let low = ys.binary_search(&r[1]).unwrap();
        let high = ys.binary_search(&r[3]).unwrap() - 1;
        events.push((r[0], 1, low, high));
        events.push((r[2], -1, low, high));
    }
    events.sort_unstable();
    let mut tree = Tree { ys, count: vec![0; 4 * m + 4], len: vec![0; 4 * m + 4] };
    let mut area = 0;
    let mut last = events[0].0;
    for (x, d, a, b) in events {
        area += (x - last) * tree.len[1];
        last = x;
        tree.update(1, 0, m - 1, a, b, d);
    }
    println!("{}", area);
}
