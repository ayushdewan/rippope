use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let x = it.next().unwrap();
    let n = it.next().unwrap();
    let lights: Vec<usize> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut spots: Vec<(usize, usize)> = lights.iter().enumerate().map(|(i, &p)| (p, i)).collect();
    spots.push((0, n));
    spots.push((x, n));
    spots.sort_unstable();
    let m = spots.len();
    let mut at = vec![0; n];
    let mut best = 0;
    for i in 0..m {
        if spots[i].1 < n {
            at[spots[i].1] = i;
        }
        if i > 0 {
            best = best.max(spots[i].0 - spots[i - 1].0);
        }
    }
    let mut prev: Vec<usize> = (0..m).map(|i| i.wrapping_sub(1)).collect();
    let mut next: Vec<usize> = (1..=m).collect();
    let mut ans = vec![0; n];
    for i in (0..n).rev() {
        ans[i] = best;
        let k = at[i];
        let (l, r) = (prev[k], next[k]);
        next[l] = r;
        prev[r] = l;
        best = best.max(spots[r].0 - spots[l].0);
    }
    let out: Vec<String> = ans.iter().map(|v| v.to_string()).collect();
    println!("{}", out.join(" "));
}
