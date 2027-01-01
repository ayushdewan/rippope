#include <bits/stdc++.h>
using namespace std;
typedef long long T;
const int N=100000;
struct Ln{T a,b;T at(T x)const{return a*x+b;}};
Ln t[1<<19];bool has[1<<19];
void add(int v,int l,int r,Ln f){
    if(!has[v]){t[v]=f;has[v]=1;return;}
    int m=(l+r)/2;
    if(f.at(m)>t[v].at(m))swap(f,t[v]);
    if(l==r)return;
    if(f.at(l)>t[v].at(l))add(2*v,l,m,f);
    else if(f.at(r)>t[v].at(r))add(2*v+1,m+1,r,f);
}
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n;cin>>n;
    while(n--){
        int k;cin>>k;
        if(k==1){long long a,b;cin>>a>>b;add(1,0,N,{(T)a,(T)b});}
        else{
            int x;cin>>x;
            T best=LLONG_MIN;
            int v=1,l=0,r=N;
            while(has[v]){
                best=max(best,t[v].at(x));
                if(l==r)break;
                int m=(l+r)/2;
                if(x<=m){v=2*v;r=m;}else{v=2*v+1;l=m+1;}
            }
            cout<<best<<"\n";
        }
    }
}
