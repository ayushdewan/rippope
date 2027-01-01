use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let m: usize = it.next().unwrap().parse().unwrap();
    let mut diff = vec![vec![0i64; m + 2]; n + 2];
    let mut height = vec![0usize; m + 1];
    let mut stack: Vec<(usize, usize)> = Vec::with_capacity(m + 2);
    for _ in 0..n {
        let row = it.next().unwrap().as_bytes();
        for c in 0..m {
            height[c] = if row[c] == b'.' { height[c] + 1 } else { 0 };
        }
        stack.clear();
        stack.push((0, 0));
        for c in 0..=m {
            let cur = height[c];
            let mut start = c;
            while stack.last().unwrap().0 > cur {
                let (h, s) = stack.pop().unwrap();
                start = s;
                let low = stack.last().unwrap().0.max(cur);
                diff[h][c - s] += 1;
                diff[low][c - s] -= 1;
            }
            if cur > stack.last().unwrap().0 {
                stack.push((cur, start));
            }
        }
    }
    for h in (1..=n).rev() {
        for w in 1..=m {
            diff[h][w] += diff[h + 1][w];
        }
    }
    let mut out = String::new();
    let mut ans = vec![0i64; m + 2];
    for h in 1..=n {
        let mut s = 0;
        ans[m + 1] = 0;
        for w in (1..=m).rev() {
            s += diff[h][w];
            ans[w] = ans[w + 1] + s;
        }
        for w in 1..=m {
            out.push_str(&ans[w].to_string());
            out.push(if w < m { ' ' } else { '\n' });
        }
    }
    print!("{}", out);
}
