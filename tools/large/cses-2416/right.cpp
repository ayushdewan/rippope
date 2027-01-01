#include <bits/stdc++.h>
using namespace std;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,q;cin>>n>>q;
    vector<long long> x(n+1),pre(n+1),ans(q);
    for(int i=1;i<=n;i++){cin>>x[i];pre[i]=pre[i-1]+x[i];}
    vector<vector<pair<int,int>>> at(n+1);
    for(int i=0;i<q;i++){int a,b;cin>>a>>b;at[a].push_back({b,i});}
    vector<int> st; vector<long long> cum;
    for(int a=n;a>=1;a--){
        while(!st.empty()&&x[st.back()]<=x[a]){st.pop_back();cum.pop_back();}
        int nx=st.empty()?n+1:st.back();
        long long c=x[a]*(nx-a)-(pre[nx-1]-pre[a-1]);
        cum.push_back((cum.empty()?0:cum.back())+c);
        st.push_back(a);
        for(auto [b,id]:at[a]){
            int k=lower_bound(st.begin(),st.end(),b,greater<int>())-st.begin();
            int p=st[k];
            ans[id]=cum.back()-cum[k]+x[p]*(b-p+1)-(pre[b]-pre[p-1]);
        }
    }
    for(auto v:ans)cout<<v<<"\n";
}
