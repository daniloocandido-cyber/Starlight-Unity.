#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdlib>

namespace studio {
constexpr int Columns=7, Rows=8, Count=Columns*Rows, Generator=-2, BeautyGenerator=-3, Locked=-1, MaxLevel=14;
constexpr int MissionCount=6;
inline int tier(int x){return x>0?(x-1)%7+1:0;}
struct Save {
    uint32_t magic=0x53544C32;
    uint32_t version=1;
    int coins=250, energy=60, stars=8, deliveries=0, story=0, selectedLook=0;
    int produced=0, merges=0, outfit=0, room=0;
    unsigned unlocked=1, outfits=1, missions=0;
    std::array<int,3> rounds{};
    long long updated=0;
    std::array<int,Count> cells{};
    static Save fresh(long long now) {
        Save s; s.updated=now;
        s.cells={1,1,2,0,1,1,0, 2,Generator,0,2,BeautyGenerator,8,8, 1,2,1,0,0,9,8, 0,1,0,3,0,8,0,
                 0,0,1,0,0,0,0, Locked,0,0,0,Locked,0,0, Locked,Locked,0,0,0,Locked,Locked,
                 Locked,Locked,Locked,0,Locked,Locked,Locked};
        return s;
    }
    bool valid() const {
        if(magic!=0x53544C32 || version!=1 || coins<0 || energy<0 || energy>100 || stars<0 ||
            deliveries<0 || story<0 || story>12 || selectedLook<0 || selectedLook>2 || !(unlocked&1) ||
            produced<0 || merges<0 || outfit<0 || outfit>2 || room<0 || room>2 || !(outfits&1) ||
            !(outfits&(1u<<outfit)) || (outfits&~7u) || (missions&~63u))return false;
        for(int r:rounds)if(r<0||r>1000000)return false;
        int gen=0,beauty=0;
        for(int x:cells){if(x<BeautyGenerator||x>MaxLevel)return false;if(x==Generator)gen++;if(x==BeautyGenerator)beauty++;}
        return gen==1 && beauty<=1;
    }
    void addBeautyGenerator(){
        if(std::find(cells.begin(),cells.end(),BeautyGenerator)!=cells.end())return;
        auto i=std::find(cells.begin(),cells.end(),0);if(i!=cells.end())*i=BeautyGenerator;
    }
    void refill(long long now) {
        if(updated<=0||now<updated){updated=now;return;}
        long long delta=now-updated;
        if(energy>=100){updated=now;return;}
        if(delta>=120){energy=std::min(100,energy+(int)std::min(100LL,delta/120));updated+=delta/120*120;}
    }
    int goal(int slot=0) const {
        static constexpr int goals[3][8]={{4,3,5,4,6,5,7,4},{10,11,9,12,10,13,14,11},{2,9,3,10,4,11,5,12}};
        return slot>=0&&slot<3?goals[slot][rounds[slot]%8]:0;
    }
    int reward(int slot=0) const {return slot>=0&&slot<3?10*tier(goal(slot))+5*slot:0;}
    bool canDeliver(int slot=0) const {return slot>=0&&slot<3&&std::find(cells.begin(),cells.end(),goal(slot))!=cells.end();}
    int generate(long long now,int family=0) {
        refill(now); if(energy<=0)return -1;
        auto i=std::find(cells.begin(),cells.end(),0);if(i==cells.end())return -2;
        if(energy==100)updated=now;
        --energy; *i=family==1?8:1;++produced;return (int)(i-cells.begin());
    }
    int move(int a,int b) {
        if(a<0||b<0||a>=Count||b>=Count||a==b||cells[a]<=0||cells[b]<0)return 0;
        if(cells[b]==0){cells[b]=cells[a];cells[a]=0;return 1;}
        if(cells[a]!=cells[b]||tier(cells[b])==7)return 0;
        ++cells[b];cells[a]=0;++merges;
        int row=b/Columns,col=b%Columns;
        if(tier(cells[b])>=3){
            for(int dr=-1;dr<=1;++dr)for(int dc=-1;dc<=1;++dc){
                if(std::abs(dr)+std::abs(dc)!=1)continue;
                int r=row+dr,c=col+dc;if(r>=0&&r<Rows&&c>=0&&c<Columns&&cells[r*Columns+c]==Locked)cells[r*Columns+c]=0;
            }
        }
        return 2;
    }
    bool deliver(int slot=0) {
        if(slot<0||slot>=3)return false;
        auto i=std::find(cells.begin(),cells.end(),goal(slot));
        if(i==cells.end())return false;
        int money=reward(slot);*i=0;coins+=money;stars+=2;++deliveries;++rounds[slot];energy=std::min(100,energy+4);return true;
    }
    bool choose(int index) {
        if(index<0||index>2)return false;
        unsigned bit=1u<<index;
        if(!(unlocked&bit)){int cost=index==1?85:120;if(coins<cost)return false;coins-=cost;unlocked|=bit;}
        selectedLook=index;return true;
    }
    bool chooseOutfit(int i) {
        if(i<0||i>2)return false;
        unsigned bit=1u<<i;
        if(!(outfits&bit)){int cost=i==1?75:125;if(coins<cost)return false;coins-=cost;outfits|=bit;}
        outfit=i;return true;
    }
    bool upgradeRoom(){
        if(room>=2)return false;
        int cost=room==0?5:10;
        if(stars<cost)return false;
        stars-=cost;++room;return true;
    }
    int missionProgress(int i)const{
        switch(i){case 0:return produced;case 1:return merges;case 2:return deliveries;
        case 3:return int(bool(outfits&2))+int(bool(outfits&4));
        case 4:return room;case 5:return story;default:return 0;}
    }
    int missionTarget(int i)const{
        static constexpr int targets[MissionCount]={8,6,3,1,1,5};
        return i>=0&&i<MissionCount?targets[i]:0;
    }
    bool missionClaimed(int i)const{return i>=0&&i<MissionCount&&(missions&(1u<<i));}
    bool claimMission(int i){
        if(i<0||i>=MissionCount||missionClaimed(i)||missionProgress(i)<missionTarget(i))return false;
        static constexpr int coinRewards[MissionCount]={30,40,70,55,65,80};
        missions|=1u<<i;coins+=coinRewards[i];energy=std::min(100,energy+8);stars+=1;return true;
    }
    bool advanceStory(){
        if(story>=12)return false;
        if(story==4&&deliveries<1)return false;
        if(story==8&&deliveries<3)return false;
        ++story;
        if(story==5)coins+=25;
        if(story==9)coins+=40;
        if(story==12)coins+=80;
        return true;
    }
};
}
