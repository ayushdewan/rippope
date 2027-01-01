use std::io::*;

#[derive(Clone, Copy)]
struct State {
    len: usize,
    link: usize,
    next: [usize; 26],
}

fn main() {
    let mut input = String::new();
    stdin().read_to_string(&mut input).unwrap();
    let s = input.split_ascii_whitespace().next().unwrap().as_bytes();
    let n = s.len();
    let none = usize::MAX;
    let mut st = Vec::with_capacity(2 * n + 1);
    st.push(State { len: 0, link: none, next: [0; 26] });
    let mut last = 0;
    for &ch in s {
        let c = (ch - b'a') as usize;
        let cur = st.len();
        st.push(State { len: st[last].len + 1, link: 0, next: [0; 26] });
        let mut p = last;
        while p != none && st[p].next[c] == 0 {
            st[p].next[c] = cur;
            p = st[p].link;
        }
        if p != none {
            let q = st[p].next[c];
            if st[p].len + 1 == st[q].len {
                st[cur].link = q;
            } else {
                let clone = st.len();
                let mut copy = st[q];
                copy.len = st[p].len + 1;
                st.push(copy);
                while p != none && st[p].next[c] == q {
                    st[p].next[c] = clone;
                    p = st[p].link;
                }
                st[q].link = clone;
                st[cur].link = clone;
            }
        }
        last = cur;
    }
    let mut diff = vec![0i64; n + 2];
    for v in 1..st.len() {
        diff[st[st[v].link].len + 1] += 1;
        diff[st[v].len + 1] -= 1;
    }
    let mut out = String::new();
    let mut count = 0;
    for length in 1..=n {
        count += diff[length];
        out.push_str(&count.to_string());
        out.push(if length < n { ' ' } else { '\n' });
    }
    print!("{}", out);
}
