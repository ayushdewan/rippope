use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut rows: Vec<Vec<usize>> = vec![(0..n).map(|_| it.next().unwrap()).collect()];
    let mut half = 1;
    while 2 * half <= n {
        let row = rows.last().unwrap();
        let next: Vec<usize> = row.iter().zip(&row[half..]).map(|(&x, &y)| x.min(y)).collect();
        rows.push(next);
        half *= 2;
    }
    let mut out = String::new();
    for _ in 0..q {
        let a = it.next().unwrap() - 1;
        let b = it.next().unwrap();
        let k = (b - a).ilog2() as usize;
        out += &rows[k][a].min(rows[k][b - (1 << k)]).to_string();
        out.push('\n');
    }
    print!("{}", out);
}
