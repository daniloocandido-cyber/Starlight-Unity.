#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstdlib>

namespace studio {
constexpr int Columns=7, Rows=8, Count=Columns*Rows, Generator=-2, BeautyGenerator=-3, AccessoryGenerator=-4, Locked=-1, MaxLevel=21;
// 3.35: the third collection (accessories, items 15..21) opens at this player level.
constexpr int AccessoryLevel=4;
constexpr int MissionCount=12, StoryEnd=24;
constexpr int MaxPlayerLevel=60, ThemeCount=6, ContestEnergy=10, ContestLevel=2;
inline int tier(int x){return x>0?(x-1)%7+1:0;}
// Total XP needed to reach player level L (level 1 starts at 0): 30, 80, 150, 240, ...
inline int levelXp(int L){if(L<=1)return 0;int n=L-1;return 30*n+10*n*(n-1);}
inline int levelCoins(int L){return 20+10*L;}
inline int levelStars(int L){return L%5==0?3:1;}
constexpr int LevelEnergy=10;
// Style of each outfit and accessory: elegance, glamour, boldness.
constexpr int OutfitStyle[3][3]={{7,5,8},{9,7,5},{6,9,7}};
constexpr int LookStyle[3][3]={{1,0,1},{0,2,0},{1,1,0}};
// Each runway theme weighs the three styles (the weights add up to 10).
// Order: Jardim Secreto, Festa no Iate, Tapete Vermelho, Ensaio Fotográfico, Baile de Gala, Noite de Estreia.
constexpr int ThemeWeights[ThemeCount][3]={{4,1,5},{2,3,5},{3,5,2},{2,4,4},{6,3,1},{4,4,2}};
constexpr int DailyCoins[7]={30,0,45,0,60,0,100}, DailyEnergy[7]={0,15,0,20,0,25,20}, DailyStars[7]={0,0,1,0,2,0,3};
inline uint32_t mix(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
struct Save {
    uint32_t magic=0x53544C32;
    uint32_t version=1;
    int coins=250, energy=60, stars=8, deliveries=0, story=0, selectedLook=0;
    int produced=0, merges=0, outfit=0, room=0;
    unsigned unlocked=1, outfits=1, missions=0;
    std::array<int,3> rounds{};
    long long updated=0;
    std::array<int,Count> cells{};
    int xp=0, trophies=0, contests=0, lastDaily=-1, streak=0, storyChoices=0, sold=0;
    // Last runway result, for the show (not saved).
    std::array<int,3> judge{};
    std::array<int,2> rival{};
    int place=0, prizeCoins=0, prizeStars=0, prizeXp=0;
    static Save fresh(long long now) {
        Save s; s.updated=now;
        s.cells={1,1,2,0,1,1,0, 2,Generator,0,2,BeautyGenerator,8,8, 1,2,1,0,0,9,8, 0,1,0,3,0,8,0,
                 0,0,1,0,0,0,0, Locked,0,0,0,Locked,0,0, Locked,Locked,0,0,0,Locked,Locked,
                 Locked,Locked,Locked,0,Locked,Locked,Locked};
        return s;
    }
    bool valid() const {
        if(magic!=0x53544C32 || version!=1 || coins<0 || energy<0 || energy>100 || stars<0 ||
            deliveries<0 || story<0 || story>StoryEnd || selectedLook<0 || selectedLook>2 || !(unlocked&1) ||
            produced<0 || merges<0 || outfit<0 || outfit>2 || room<0 || room>2 || !(outfits&1) ||
            !(outfits&(1u<<outfit)) || (outfits&~7u) || (missions&~4095u))return false;
        if(xp<0 || xp>100000000 || trophies<0 || contests<0 || contests>1000000 || lastDaily<-1 || streak<0 || streak>7)return false;
        if((storyChoices&~15) || sold<0)return false;
        for(int r:rounds)if(r<0||r>1000000)return false;
        int gen=0,beauty=0,accessory=0;
        for(int x:cells){if(x<AccessoryGenerator||x>MaxLevel)return false;if(x==Generator)gen++;if(x==BeautyGenerator)beauty++;if(x==AccessoryGenerator)accessory++;}
        return gen==1 && beauty<=1 && accessory<=1;
    }
    void addBeautyGenerator(){
        if(std::find(cells.begin(),cells.end(),BeautyGenerator)!=cells.end())return;
        auto i=std::find(cells.begin(),cells.end(),0);if(i!=cells.end())*i=BeautyGenerator;
    }
    bool accessories() const {return level()>=AccessoryLevel;}
    bool hasAccessoryGenerator() const {return std::find(cells.begin(),cells.end(),AccessoryGenerator)!=cells.end();}
    // The accessory box lands on the first free cell once the level is reached (or as soon as a cell frees up).
    bool addAccessoryGenerator(){
        if(!accessories()||hasAccessoryGenerator())return false;
        auto i=std::find(cells.begin(),cells.end(),0);if(i==cells.end())return false;
        *i=AccessoryGenerator;return true;
    }
    void refill(long long now) {
        if(updated<=0||now<updated){updated=now;return;}
        long long delta=now-updated;
        if(energy>=100){updated=now;return;}
        if(delta>=120){energy=std::min(100,energy+(int)std::min(100LL,delta/120));updated+=delta/120*120;}
    }
    int goal(int slot=0) const {
        static constexpr int goals[3][8]={{4,3,5,4,6,5,7,4},{10,11,9,12,10,13,14,11},{2,9,3,10,4,11,5,12}};
        // With the accessories open, the production asks for them too.
        static constexpr int production[8]={16,3,17,10,18,4,19,11};
        if(slot==2&&accessories())return production[rounds[2]%8];
        return slot>=0&&slot<3?goals[slot][rounds[slot]%8]:0;
    }
    int reward(int slot=0) const {return slot>=0&&slot<3?10*tier(goal(slot))+5*slot:0;}
    bool canDeliver(int slot=0) const {return slot>=0&&slot<3&&std::find(cells.begin(),cells.end(),goal(slot))!=cells.end();}
    int generate(long long now,int family=0) {
        if(family==2&&!hasAccessoryGenerator())return -3;
        refill(now); if(energy<=0)return -1;
        auto i=std::find(cells.begin(),cells.end(),0);if(i==cells.end())return -2;
        if(energy==100)updated=now;
        --energy; *i=family==1?8:(family==2?15:1);++produced;return (int)(i-cells.begin());
    }
    int move(int a,int b) {
        if(a<0||b<0||a>=Count||b>=Count||a==b||cells[a]<=0||cells[b]<0)return 0;
        if(cells[b]==0){cells[b]=cells[a];cells[a]=0;return 1;}
        if(cells[a]!=cells[b]||tier(cells[b])==7)return 0;
        ++cells[b];cells[a]=0;++merges;addXp(tier(cells[b])>=4?2:1);addAccessoryGenerator();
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
        int money=reward(slot),made=tier(*i);*i=0;coins+=money;stars+=2;++deliveries;++rounds[slot];energy=std::min(100,energy+4);
        addXp(6+made);addAccessoryGenerator();return true;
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
        case 4:return room;case 5:return story;
        // Season 2: the runway, trophies, a busy atelier, skilled hands, experience, the festival.
        case 6:return contests;case 7:return trophies;case 8:return deliveries;
        case 9:return merges;case 10:return level();case 11:return story;default:return 0;}
    }
    // Season 2 opens once every mission of the first season was claimed.
    bool seasonTwo()const{return (missions&63u)==63u;}
    int missionTarget(int i)const{
        static constexpr int targets[MissionCount]={8,6,3,1,1,5,3,2,10,40,5,StoryEnd};
        return i>=0&&i<MissionCount?targets[i]:0;
    }
    bool missionClaimed(int i)const{return i>=0&&i<MissionCount&&(missions&(1u<<i));}
    bool claimMission(int i){
        if(i<0||i>=MissionCount||missionClaimed(i)||missionProgress(i)<missionTarget(i))return false;
        if(i>=6&&!seasonTwo())return false;
        static constexpr int coinRewards[MissionCount]={30,40,70,55,65,80,60,90,80,70,100,120};
        missions|=1u<<i;coins+=coinRewards[i];energy=std::min(100,energy+8);stars+=1;addXp(10);return true;
    }
    // Story: beats 0..StoryEnd. Some beats wait for the atelier (deliveries, a Desfile win);
    // beats 15 and 19 ask Lia a question with two answers (chooseStory).
    bool storyBlocked()const{
        return (story==4&&deliveries<1)||(story==8&&deliveries<3)||(story==16&&trophies<1)||(story==20&&deliveries<6);
    }
    static bool choiceBeat(int b){return b==15||b==19;}
    int storyChoice(int k)const{return k<0||k>1||!(storyChoices&(1<<(2*k)))?-1:(storyChoices>>(2*k+1))&1;}
    void storyReward(){
        if(story==5)coins+=25;
        if(story==9)coins+=40;
        if(story==12)coins+=80;
        if(story==17)coins+=50;
        if(story==StoryEnd){coins+=120;stars+=3;}
    }
    bool advanceStory(){
        if(story>=StoryEnd||storyBlocked()||choiceBeat(story))return false;
        ++story;addXp(2);storyReward();
        return true;
    }
    bool chooseStory(int option){
        if(!choiceBeat(story)||option<0||option>1)return false;
        int k=story==15?0:1;
        storyChoices|=(1<<(2*k))|(option<<(2*k+1));
        if(k==0){if(option==0)addXp(20);else coins+=40;}
        else{if(option==0)stars+=2;else energy=std::min(100,energy+15);}
        ++story;addXp(2);storyReward();
        return true;
    }
    // Selling frees a cell when the board is full; better items are worth more.
    static int sellValue(int v){static constexpr int value[8]={0,1,2,4,7,11,16,22};return v>0?value[tier(v)]:0;}
    int sell(int i){
        if(i<0||i>=Count||cells[i]<=0)return 0;
        int v=sellValue(cells[i]);cells[i]=0;coins+=v;++sold;addAccessoryGenerator();return v;
    }
    // Player level from total XP; every new level pays coins, stars and energy.
    int level() const {int L=1;while(L<MaxPlayerLevel&&xp>=levelXp(L+1))++L;return L;}
    int addXp(int n){
        int before=level();
        xp=std::min(100000000,xp+std::max(0,n));
        int after=level();
        for(int L=before+1;L<=after;++L){coins+=levelCoins(L);stars+=levelStars(L);energy=std::min(100,energy+LevelEnergy);}
        if(after>before)addAccessoryGenerator();
        return after-before;
    }
    // Daily gift: day is the local calendar day; consecutive days build a 7-day streak.
    bool dailyReady(int day) const {return day>lastDaily;}
    int nextStreak(int day) const {return (lastDaily>=0&&day==lastDaily+1)?streak%7+1:1;}
    int claimDaily(int day){
        if(!dailyReady(day))return 0;
        streak=nextStreak(day);lastDaily=day;
        int k=streak-1;coins+=DailyCoins[k];energy=std::min(100,energy+DailyEnergy[k]);stars+=DailyStars[k];
        return streak;
    }
    // Runway contest: the theme of this round weighs the style of the outfit and accessory she wears.
    int theme() const {return contests%ThemeCount;}
    int styleScore(int o,int l) const {
        if(o<0||o>2||l<0||l>2)return 0;
        int t=theme(),s=0;
        for(int a=0;a<3;++a)s+=ThemeWeights[t][a]*(OutfitStyle[o][a]+LookStyle[l][a]);
        return s;   // tenths of a point, 0..110
    }
    int enterContest(long long now){
        if(level()<ContestLevel)return -1;
        refill(now);
        if(energy<ContestEnergy)return -2;
        if(energy==100)updated=now;
        energy-=ContestEnergy;
        int o=outfit,l=selectedLook,t=theme(),total=0;
        int base=styleScore(o,l)-10+3*room+std::min(10,level()-1);
        for(int j=0;j<3;++j){
            // Judge j cares most about style j; a little taste of the day on top.
            uint32_t h=mix(uint32_t(contests)*2654435761u+uint32_t(j)*40503u+17u);
            int v=base+(OutfitStyle[o][j]+LookStyle[l][j]-7)*10/3+int(h%3)*10-10;
            judge[j]=std::clamp((v+5)/10,1,10);
            total+=judge[j];
        }
        for(int r=0;r<2;++r){
            // Bianca loves glamour, Helena elegance; both get stronger round after round.
            uint32_t h=mix(uint32_t(contests)*2246822519u+uint32_t(r)*3266489917u+7u);
            int affinity=ThemeWeights[t][r==0?1:0]>=4?2:0;
            rival[r]=std::clamp(18+std::min(6,contests/4)+affinity+int(h%5)-2,12,29);
        }
        place=1+int(rival[0]>total)+int(rival[1]>total);
        prizeCoins=place==1?50+5*std::min(contests,10):(place==2?25:10);
        prizeStars=place==1?3:(place==2?1:0);
        prizeXp=place==1?20:(place==2?12:6);
        coins+=prizeCoins;stars+=prizeStars;
        if(place==1)++trophies;
        ++contests;
        addXp(prizeXp);
        return place;
    }
};
}
