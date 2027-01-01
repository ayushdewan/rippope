#include <bits/stdc++.h>
using namespace std;
// The equal prefixes are dropped first, then every pair of the rest is marked in a table.
int main(){ios::sync_with_stdio(false);cin.tie(nullptr);int n;cin>>n;vector<char> have(1<<20,0),seen(1<<20,0);have[0]=1;int c=0;vector<int>p{0};bool twice=false;for(int i=0,x;i<n;i++){cin>>x;c^=x;if(!have[c])have[c]=1,p.push_back(c);else twice=true;}
size_t d=p.size();for(size_t i=0;i<d;i++){int a=p[i];for(size_t j=i+1;j<d;j++)seen[a^p[j]]=1;}if(twice)seen[0]=1;cout<<count(seen.begin(),seen.end(),1)<<'\n';for(int v=0;v<(1<<20);v++)if(seen[v])cout<<v<<' ';cout<<'\n';}
