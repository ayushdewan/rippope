use std::io::*;

struct Tree {
    left: Vec<u32>,
    right: Vec<u32>,
    sum: Vec<u64>,
}

impl Tree {
    fn node(&mut self, l: u32, r: u32, s: u64) -> u32 {
        self.left.push(l);
        self.right.push(r);
        self.sum.push(s);
        (self.sum.len() - 1) as u32
    }
    fn build(&mut self, t: &[u64]) -> u32 {
        if t.len() == 1 {
            return self.node(0, 0, t[0]);
        }
        let m = (t.len() + 1) / 2;
        let a = self.build(&t[..m]);
        let b = self.build(&t[m..]);
        let s = self.sum[a as usize] + self.sum[b as usize];
        self.node(a, b, s)
    }
    fn update(&mut self, u: u32, l: usize, r: usize, p: usize, x: u64) -> u32 {
        if l == r {
            return self.node(0, 0, x);
        }
        let m = (l + r) / 2;
        let (mut a, mut b) = (self.left[u as usize], self.right[u as usize]);
        if p <= m {
            a = self.update(a, l, m, p, x);
        } else {
            b = self.update(b, m + 1, r, p, x);
        }
        let s = self.sum[a as usize] + self.sum[b as usize];
        self.node(a, b, s)
    }
    fn query(&self, v: u32, l: usize, r: usize, a: usize, b: usize) -> u64 {
        if a > r || b < l {
            return 0;
        }
        let v = v as usize;
        if a <= l && r <= b {
            return self.sum[v];
        }
        let m = (l + r) / 2;
        self.query(self.left[v], l, m, a, b) + self.query(self.right[v], m + 1, r, a, b)
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let values: Vec<u64> = (0..n).map(|_| it.next().unwrap() as u64).collect();
    let room = 2 * n + 20 * q;
    let mut tree = Tree { left: Vec::with_capacity(room), right: Vec::with_capacity(room), sum: Vec::with_capacity(room) };
    let mut roots = vec![tree.build(&values)];
    let mut out = String::new();
    for _ in 0..q {
        let kind = it.next().unwrap();
        let k = it.next().unwrap() - 1;
        if kind == 1 {
            let a = it.next().unwrap();
            let x = it.next().unwrap() as u64;
            roots[k] = tree.update(roots[k], 1, n, a, x);
        } else if kind == 2 {
            let a = it.next().unwrap();
            let b = it.next().unwrap();
            out += &tree.query(roots[k], 1, n, a, b).to_string();
            out.push('\n');
        } else {
            let root = roots[k];
            roots.push(root);
        }
    }
    print!("{}", out);
}
