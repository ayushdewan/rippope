use std::io::*;

fn main() {
    let mut s = String::new();
    stdin().read_to_string(&mut s).unwrap();
    let mut it = s.split_ascii_whitespace().map(|t| t.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let k = it.next().unwrap();
    let x: Vec<usize> = it.collect();
    let mut vals = x.clone();
    vals.sort_unstable();
    vals.dedup();
    let id: Vec<usize> = x.iter().map(|v| vals.binary_search(v).unwrap()).collect();
    let mut count = vec![0u32; vals.len()];
    let mut distinct = 0;
    for &v in &id[..k] {
        if count[v] == 0 {
            distinct += 1;
        }
        count[v] += 1;
    }
    let mut answer = vec![distinct.to_string()];
    for i in k..n {
        count[id[i]] += 1;
        if count[id[i]] == 1 {
            distinct += 1;
        }
        count[id[i - k]] -= 1;
        if count[id[i - k]] == 0 {
            distinct -= 1;
        }
        answer.push(distinct.to_string());
    }
    println!("{}", answer.join(" "));
}
