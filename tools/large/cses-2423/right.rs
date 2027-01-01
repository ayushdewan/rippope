use std::io::*;

const CORNER: [[usize; 9]; 5] = [
    [0, 0, 1, 1, 2, 2, 3, 3, 4],
    [0, 5, 1, 6, 2, 7, 3, 4, 4],
    [5, 5, 8, 6, 6, 7, 7, 9, 9],
    [10, 8, 8, 11, 12, 12, 13, 9, 14],
    [10, 10, 11, 11, 12, 13, 13, 14, 14],
];

fn blocks(g: &mut [Vec<usize>], top: usize, left: usize, height: usize, width: usize, tall: bool, pieces: &mut usize) {
    let (h, w) = if tall { (3, 2) } else { (2, 3) };
    for r in (top..top + height).step_by(h) {
        for c in (left..left + width).step_by(w) {
            let (a, b) = (*pieces, *pieces + 1);
            *pieces += 2;
            g[r][c] = a;
            g[r][c + 1] = a;
            g[r + 1][c] = a;
            if tall {
                g[r + 1][c + 1] = b;
                g[r + 2][c] = b;
                g[r + 2][c + 1] = b;
            } else {
                g[r][c + 2] = b;
                g[r + 1][c + 1] = b;
                g[r + 1][c + 2] = b;
            }
        }
    }
}

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let t = it.next().unwrap();
    let mut out = String::new();
    for _ in 0..t {
        let n = it.next().unwrap();
        let m = it.next().unwrap();
        if n * m % 3 != 0 || n == 1 || m == 1 || (n == 3 && m % 2 == 1) || (m == 3 && n % 2 == 1) {
            out.push_str("NO\n");
            continue;
        }
        let turned = m % 3 != 0;
        let (rows, cols) = if turned { (m, n) } else { (n, m) };
        let mut g = vec![vec![0; cols]; rows];
        let mut pieces = 0;
        if rows % 2 == 0 {
            blocks(&mut g, 0, 0, rows, cols, false, &mut pieces);
        } else if cols % 2 == 0 {
            blocks(&mut g, 0, 0, 3, cols, true, &mut pieces);
            blocks(&mut g, 3, 0, rows - 3, cols, false, &mut pieces);
        } else {
            for r in 0..5 {
                g[r][..9].copy_from_slice(&CORNER[r]);
            }
            pieces = 15;
            if cols > 9 {
                blocks(&mut g, 0, 9, 3, cols - 9, true, &mut pieces);
                blocks(&mut g, 3, 9, 2, cols - 9, false, &mut pieces);
            }
            if rows > 5 {
                blocks(&mut g, 5, 0, rows - 5, cols, false, &mut pieces);
            }
        }
        if turned {
            g = (0..n).map(|r| (0..m).map(|c| g[c][r]).collect()).collect();
        }
        let mut near = vec![Vec::new(); pieces];
        for r in 0..n {
            for c in 0..m {
                let u = g[r][c];
                if r + 1 < n && g[r + 1][c] != u {
                    near[u].push(g[r + 1][c]);
                    near[g[r + 1][c]].push(u);
                }
                if c + 1 < m && g[r][c + 1] != u {
                    near[u].push(g[r][c + 1]);
                    near[g[r][c + 1]].push(u);
                }
            }
        }
        let mut color = vec![32u32; pieces];
        for u in 0..pieces {
            let mut used = 0u64;
            for &v in &near[u] {
                used |= 1u64 << color[v];
            }
            color[u] = used.trailing_ones();
        }
        out.push_str("YES\n");
        for row in &g {
            for &u in row {
                out.push((b'A' + color[u] as u8) as char);
            }
            out.push('\n');
        }
    }
    print!("{}", out);
}
