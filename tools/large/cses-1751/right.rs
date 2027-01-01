use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut t = vec![0; n + 1];
    for i in 1..=n {
        t[i] = it.next().unwrap();
    }
    let mut answer = vec![0usize; n + 1];
    let mut place = vec![usize::MAX; n + 1];
    let mut path = Vec::new();
    for start in 1..=n {
        if answer[start] != 0 {
            continue;
        }
        path.clear();
        let mut u = start;
        while answer[u] == 0 && place[u] == usize::MAX {
            place[u] = path.len();
            path.push(u);
            u = t[u];
        }
        let total = if answer[u] != 0 {
            answer[u] + path.len()
        } else {
            let first = place[u];
            let length = path.len() - first;
            for &v in &path[first..] {
                answer[v] = length;
            }
            path.truncate(first);
            length + first
        };
        for (i, &v) in path.iter().enumerate() {
            answer[v] = total - i;
        }
    }
    let mut out = String::new();
    for i in 1..=n {
        out += &answer[i].to_string();
        out.push(' ');
    }
    println!("{}", out);
}
