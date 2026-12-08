#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
#include <ctime>

namespace studio {
constexpr int Columns=7, Rows=8, Count=Columns*Rows, Generator=-2, Locked=-1, MaxLevel=7;
struct Save {
    uint32_t magic=0x53544C32;
    uint32_t version=1;
    int coins=250, energy=60, stars=8, deliveries=0, story=0, selectedLook=0;
    unsigned unlocked=1;
    long long updated=0;
    std::array<int,Count> cells{};
    static Save fresh(long long now) {
        Save s; s.updated=now;
        s.cells={1,1,2,0,1,1,0, 2,Generator,0,2,3,0,1, 1,2,1,0,0,2,1, 0,1,0,3,0,1,0,
                 0,0,1,0,0,0,0, Locked,0,0,0,Locked,0,0, Locked,Locked,0,0,0,Locked,Locked,
                 Locked,Locked,Locked,0,Locked,Locked,Locked};
        return s;
    }
    bool valid() const {
        if(magic!=0x53544C32 || version!=1 || coins<0 || energy<0 || energy>100 || stars<0 ||
            deliveries<0 || story<0 || story>5 || selectedLook<0 || selectedLook>2 || !(unlocked&1))return false;
        int gen=0; for(int x:cells){if(x<Generator||x>MaxLevel)return false;if(x==Generator)gen++;}
        return gen==1;
    }
    void refill(long long now) {
        if(updated<=0||now<updated){updated=now;return;}
        long long delta=now-updated;
        if(energy>=100){updated=now;return;}
        if(delta>=120){energy=std::min(100,energy+(int)std::min(100LL,delta/120));updated+=delta/120*120;}
    }
    int goal() const { return 4+std::min(3,deliveries/3); }
    int reward() const { return 40+10*(goal()-4); }
    bool canDeliver() const {return std::find(cells.begin(),cells.end(),goal())!=cells.end();}
    int generate(long long now) {
        refill(now); if(energy<=0)return -1;
        auto i=std::find(cells.begin(),cells.end(),0);if(i==cells.end())return -2;
        if(energy==100)updated=now;
        --energy; *i=1;return (int)(i-cells.begin());
    }
    int move(int a,int b) {
        if(a<0||b<0||a>=Count||b>=Count||a==b||cells[a]<=0||cells[b]<0)return 0;
        if(cells[b]==0){cells[b]=cells[a];cells[a]=0;return 1;}
        if(cells[a]!=cells[b]||cells[b]>=MaxLevel)return 0;
        ++cells[b];cells[a]=0;
        int row=b/Columns,col=b%Columns;
        if(cells[b]>=3){
            for(int dr=-1;dr<=1;++dr)for(int dc=-1;dc<=1;++dc){
                if(std::abs(dr)+std::abs(dc)!=1)continue;
                int r=row+dr,c=col+dc;if(r>=0&&r<Rows&&c>=0&&c<Columns&&cells[r*Columns+c]==Locked)cells[r*Columns+c]=0;
            }
        }
        return 2;
    }
    bool deliver() {
        auto i=std::find(cells.begin(),cells.end(),goal());
        if(i==cells.end())return false;
        int money=reward(); *i=0;coins+=money;stars+=2;++deliveries;energy=std::min(100,energy+4);return true;
    }
    bool choose(int index) {
        if(index<0||index>2)return false;
        unsigned bit=1u<<index;
        if(!(unlocked&bit)){int cost=index==1?85:120;if(coins<cost)return false;coins-=cost;unlocked|=bit;}
        selectedLook=index;return true;
    }
};
}
