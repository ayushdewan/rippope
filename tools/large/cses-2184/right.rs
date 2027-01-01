use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let mut next = move || it.next().unwrap();
    let (n, q) = (next(), next());
    let mut places = vec![Vec::new(); 30];
    let mut sums = vec![vec![0usize]; 30];
    let mut tables = vec![vec![Vec::new()]; 30];
    for i in 1..=n {
        let x = next();
        let k = x.ilog2() as usize;
        places[k].push(i);
        let s = sums[k][sums[k].len() - 1] + x;
        sums[k].push(s);
        tables[k][0].push(x);
    }
    for t in tables.iter_mut() {
        let mut half = 1;
        while 2 * half <= t[0].len() {
            let row = &t[t.len() - 1];
            let new: Vec<usize> = row.iter().zip(&row[half..]).map(|(&a, &b)| a.min(b)).collect();
            t.push(new);
            half *= 2;
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let (a, b) = (next(), next());
        let mut reach = 0;
        for k in 0..30 {
            let lo = places[k].partition_point(|&p| p < a);
            let hi = places[k].partition_point(|&p| p <= b);
            if lo == hi {
                continue;
            }
            let j = (hi - lo).ilog2() as usize;
            if tables[k][j][lo].min(tables[k][j][hi - (1 << j)]) > reach + 1 {
                break;
            }
            reach += sums[k][hi] - sums[k][lo];
        }
        out += &(reach + 1).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
