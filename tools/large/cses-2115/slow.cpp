#include <bits/stdc++.h>
using namespace std;
int main(){ios::sync_with_stdio(false);cin.tie(nullptr);string s;cin>>s;int n=s.size();vector<int>c(1,1);for(char x:s){if(x=='1')c.push_back(0);c.back()++;}int m=c.size();vector<long long>a(n+1);
for(int i=0;i<m;i++)a[0]+=(long long)c[i]*(c[i]-1)/2;
for(int k=1;k<m;k++){long long t=0;for(int i=0;i+k<m;i++)t+=(long long)c[i]*c[i+k];a[k]=t;}
for(auto v:a)cout<<v<<' ';}
