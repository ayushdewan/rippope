use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace();
    let n: usize = it.next().unwrap().parse().unwrap();
    let m: usize = it.next().unwrap().parse().unwrap();
    let w = m + 2;
    let mut g = vec![b'#'; w * (n + 2)];
    for r in 0..n {
        let row = it.next().unwrap().as_bytes();
        g[(r + 1) * w + 1..(r + 1) * w + 1 + m].copy_from_slice(row);
    }
    let start = g.iter().position(|&c| c == b'A').unwrap();
    let target = g.iter().position(|&c| c == b'B').unwrap();
    let step: [isize; 4] = [-1, 1, -(w as isize), w as isize];
    let letter = [b'L', b'R', b'U', b'D'];
    let mut came = vec![4u8; g.len()];
    let mut queue = vec![start];
    let mut head = 0;
    while head < queue.len() {
        let u = queue[head];
        head += 1;
        if u == target {
            break;
        }
        for d in 0..4 {
            let v = (u as isize + step[d]) as usize;
            if g[v] != b'#' && v != start && came[v] == 4 {
                came[v] = d as u8;
                queue.push(v);
            }
        }
    }
    if came[target] == 4 {
        println!("NO");
        return;
    }
    let mut path = Vec::new();
    let mut u = target;
    while u != start {
        let d = came[u] as usize;
        path.push(letter[d]);
        u = (u as isize - step[d]) as usize;
    }
    path.reverse();
    println!("YES\n{}\n{}", path.len(), String::from_utf8(path).unwrap());
}
