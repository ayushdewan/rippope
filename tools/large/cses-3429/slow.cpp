#include <bits/stdc++.h>
using namespace std;
int main(){
    int n;cin>>n;
    vector<pair<long long,long long>>v;
    while(n--){
        int k;cin>>k;
        if(k==1){long long a,b;cin>>a>>b;v.push_back({a,b});}
        else{
            long long x;cin>>x;
            long long best=v[0].first*x+v[0].second;
            for(auto&p:v)best=max(best,p.first*x+p.second);
            cout<<best<<"\n";
        }
    }
}
