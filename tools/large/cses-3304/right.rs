use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let q = it.next().unwrap();
    let mut h = vec![0; n + 1];
    for i in 1..=n {
        h[i] = it.next().unwrap();
    }
    let mut up = vec![vec![n + 1; n + 2]; 18];
    let mut st: Vec<usize> = Vec::new();
    for i in (1..=n).rev() {
        while st.last().map_or(false, |&j| h[j] <= h[i]) {
            st.pop();
        }
        up[0][i] = *st.last().unwrap_or(&(n + 1));
        st.push(i);
    }
    for p in 1..18 {
        for i in 1..=n {
            up[p][i] = up[p - 1][up[p - 1][i]];
        }
    }
    let mut out = String::new();
    for _ in 0..q {
        let mut a = it.next().unwrap();
        let b = it.next().unwrap();
        let mut seen = 1;
        for p in (0..18).rev() {
            if up[p][a] <= b {
                a = up[p][a];
                seen += 1 << p;
            }
        }
        out += &seen.to_string();
        out.push('\n');
    }
    print!("{}", out);
}
