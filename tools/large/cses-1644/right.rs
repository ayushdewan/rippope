use std::io::*;
use std::collections::VecDeque;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let a = it.next().unwrap() as usize;
    let b = it.next().unwrap() as usize;
    let mut pref = vec![0i64; n + 1];
    for i in 1..=n {
        pref[i] = pref[i - 1] + it.next().unwrap();
    }
    let mut starts: VecDeque<usize> = VecDeque::new();
    let mut best = i64::MIN;
    for r in a..=n {
        while starts.back().map_or(false, |&s| pref[s] >= pref[r - a]) {
            starts.pop_back();
        }
        starts.push_back(r - a);
        if starts[0] + b < r {
            starts.pop_front();
        }
        best = best.max(pref[r] - pref[starts[0]]);
    }
    println!("{}", best);
}
