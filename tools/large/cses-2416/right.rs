use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<i64>().unwrap());
    let n = it.next().unwrap() as usize;
    let q = it.next().unwrap() as usize;
    let mut x = vec![0i64; n + 1];
    let mut pre = vec![0i64; n + 1];
    for i in 1..=n {
        x[i] = it.next().unwrap();
        pre[i] = pre[i - 1] + x[i];
    }
    let mut at = vec![Vec::new(); n + 1];
    for i in 0..q {
        let a = it.next().unwrap() as usize;
        let b = it.next().unwrap() as usize;
        at[a].push((b, i));
    }
    let mut ans = vec![0i64; q];
    let mut st: Vec<usize> = Vec::new();
    let mut total = vec![0i64];
    for a in (1..=n).rev() {
        while st.last().map_or(false, |&p| x[p] <= x[a]) {
            st.pop();
            total.pop();
        }
        let nx = *st.last().unwrap_or(&(n + 1));
        total.push(total.last().unwrap() + x[a] * (nx - a) as i64 - (pre[nx - 1] - pre[a - 1]));
        st.push(a);
        for &(b, i) in &at[a] {
            let k = st.partition_point(|&p| p > b);
            let p = st[k];
            ans[i] = total[total.len() - 1] - total[k + 1] + x[p] * (b - p + 1) as i64 - (pre[b] - pre[p - 1]);
        }
    }
    let mut out = String::new();
    for v in ans {
        out += &v.to_string();
        out.push('\n');
    }
    print!("{}", out);
}
