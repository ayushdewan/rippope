use std::io::*;

fn main() {
    let mut text = String::new();
    stdin().read_to_string(&mut text).unwrap();
    let mut it = text.split_ascii_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = it.next().unwrap();
    let mut a: Vec<usize> = (0..n).map(|_| it.next().unwrap()).collect();
    let mut when = vec![0; n];
    let q = it.next().unwrap();
    let mut pay = vec![0; q + 1];
    for i in 0..q {
        if it.next().unwrap() == 1 {
            let p = it.next().unwrap() - 1;
            a[p] = it.next().unwrap();
            when[p] = i;
        } else {
            pay[i] = it.next().unwrap();
        }
    }
    for i in (0..q).rev() {
        pay[i] = pay[i].max(pay[i + 1]);
    }
    let mut out = String::new();
    for i in 0..n {
        out += &a[i].max(pay[when[i]]).to_string();
        out.push(' ');
    }
    println!("{}", out);
}
