use std::io::Read;
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let k: usize = it.next().unwrap().parse().unwrap();
    let grid: Vec<Vec<u32>> = (0..n).map(|_| it.next().unwrap().bytes().map(|c| 1u32 << (c - b'A')).collect()).collect();
    let full = (1u32 << k) - 1;
    let mut front = vec![0u32; n];
    let mut col = vec![0u32; n];
    let mut ans = 0i64;
    for r1 in 0..n {
        col.iter_mut().for_each(|x| *x = 0);
        for r2 in r1..n {
            let mut all = 0;
            for (m, &v) in col.iter_mut().zip(&grid[r2]) {
                *m |= v;
                all |= *m;
            }
            if all != full {
                continue;
            }
            let (mut l, mut size, mut back) = (0usize, 0usize, 0u32);
            for r in 0..n {
                back |= col[r];
                while l <= r && ((if size > 0 { front[size - 1] } else { 0 }) | back) == full {
                    if size == 0 {
                        front[0] = col[r];
                        for i in (l..r).rev() {
                            front[r - i] = front[r - i - 1] | col[i];
                        }
                        size = r - l + 1;
                        back = 0;
                    }
                    size -= 1;
                    l += 1;
                }
                ans += l as i64;
            }
        }
    }
    println!("{}", ans);
}
