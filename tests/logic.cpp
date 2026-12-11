#include "../src/logic.h"
#include <cassert>
#include <iostream>
int main(){
 using namespace studio;
 Save s=Save::fresh(1000); assert(s.valid());assert(s.energy==60);
 int n=s.generate(1000);assert(n>=0&&s.cells[n]==1&&s.energy==59);
 int b=s.generate(1000,1);assert(b>=0&&s.cells[b]==8&&s.produced==2);
 assert(s.move(0,1)==2&&s.cells[1]==2&&s.cells[0]==0&&s.merges==1);
 assert(s.move(1,0)==1&&s.cells[0]==2);
 s.cells[48]=2;s.cells[47]=2;s.cells[55]=Locked;assert(s.move(47,48)==2&&s.cells[55]==0);
 s.cells[0]=s.goal();int old=s.coins;assert(s.deliver()&&s.coins==old+40);
 int second=s.goal(1),third=s.goal(2);s.cells[0]=second;assert(s.deliver(1)&&s.goal(1)!=second&&s.goal(2)==third);
 s.cells[0]=7;s.cells[1]=7;assert(s.move(0,1)==0);
 s.cells[0]=8;s.cells[1]=8;assert(s.move(0,1)==2&&s.cells[1]==9);
 s.cells[0]=14;s.cells[1]=14;assert(s.move(0,1)==0);
 s.refill(1240);assert(s.energy>=65);
 assert(s.choose(1)&&s.selectedLook==1&&(s.unlocked&2));
 assert(s.chooseOutfit(1)&&s.outfit==1&&s.missionProgress(3)==1);
 assert(s.claimMission(3)&&!s.claimMission(3));
 assert(s.upgradeRoom()&&s.room==1&&s.claimMission(4));
 s.story=8;assert(!s.advanceStory());s.deliveries=3;assert(s.advanceStory()&&s.story==9);
 s.cells[11]=0;s.addBeautyGenerator();assert(s.valid());
 // Levels: 30 XP reach level 2 and pay coins, a star and energy.
 Save p=Save::fresh(5000);assert(p.level()==1&&p.xp==0);
 int c0=p.coins,st0=p.stars;p.energy=50;
 assert(p.addXp(29)==0&&p.level()==1);
 assert(p.addXp(1)==1&&p.level()==2&&p.coins==c0+levelCoins(2)&&p.stars==st0+1&&p.energy==60);
 assert(levelXp(3)==80&&levelXp(4)==150);
 // Merging and delivering give XP.
 int x0=p.xp;p.cells[0]=1;p.cells[1]=1;assert(p.move(0,1)==2&&p.xp==x0+1);
 x0=p.xp;p.cells[2]=p.goal(0);int made=tier(p.goal(0));assert(p.deliver(0)&&p.xp==x0+6+made);
 // Daily gift: one per day, consecutive days build the streak, a gap restarts it.
 Save d=Save::fresh(5000);d.energy=10;
 assert(d.dailyReady(100)&&d.claimDaily(100)==1&&!d.dailyReady(100)&&d.claimDaily(100)==0);
 assert(d.claimDaily(101)==2&&d.energy==25&&d.claimDaily(103)==1);
 for(int k=104;k<=109;k++)d.claimDaily(k);
 assert(d.streak==7&&d.claimDaily(110)==1&&d.valid());
 // Runway contest: locked before level 2, costs energy, pays by place, results are fixed per round.
 Save r=Save::fresh(5000);assert(r.enterContest(5000)==-1);
 r.addXp(30);r.energy=5;assert(r.enterContest(5000)==-2);
 r.energy=100;r.outfits=7;r.unlocked=7;
 Save twin=r;
 int pl=r.enterContest(5000);assert(pl>=1&&pl<=3&&r.energy==90&&r.contests==1);
 int pl2=twin.enterContest(5000);assert(pl2==pl&&twin.judge==r.judge&&twin.rival==r.rival);
 for(int j=0;j<3;j++)assert(r.judge[j]>=1&&r.judge[j]<=10);
 assert(r.valid());
 // The right outfit for the theme matters: best choice wins most rounds, worst choice rarely.
 int bestWins=0,worstWins=0;
 for(int pass=0;pass<2;pass++){
  Save q=Save::fresh(5000);q.addXp(30);q.outfits=7;q.unlocked=7;
  for(int round=0;round<60;round++){
   q.energy=100;
   int bo=0,bl=0,wo=0,wl=0,bs=-1,ws=1000;
   for(int o=0;o<3;o++)for(int l=0;l<3;l++){int sc=q.styleScore(o,l);if(sc>bs){bs=sc;bo=o;bl=l;}if(sc<ws){ws=sc;wo=o;wl=l;}}
   q.outfit=pass==0?bo:wo;q.selectedLook=pass==0?bl:wl;
   int place=q.enterContest(5000);
   if(place==1)(pass==0?bestWins:worstWins)++;
  }
  assert(q.valid()&&q.contests==60);
 }
 std::cout<<"contest wins in 60 rounds: best outfit "<<bestWins<<", worst outfit "<<worstWins<<std::endl;
 assert(bestWins>=30&&worstWins<bestWins/2);
 // Act 2: a Desfile win and six deliveries open the way; two choices pay different prizes.
 Save st=Save::fresh(5000);st.story=12;
 for(int b=12;b<15;b++)assert(st.advanceStory());
 assert(st.story==15&&!st.advanceStory()&&st.storyChoice(0)==-1);
 int coinsBefore=st.coins;assert(st.chooseStory(1)&&st.story==16&&st.storyChoice(0)==1&&st.coins==coinsBefore+40);
 assert(st.storyBlocked()&&!st.advanceStory());st.trophies=1;
 coinsBefore=st.coins;assert(st.advanceStory()&&st.story==17&&st.coins>=coinsBefore+50);
 assert(st.advanceStory()&&st.advanceStory()&&st.story==19);
 int starsBefore=st.stars;assert(st.chooseStory(0)&&st.storyChoice(1)==0&&st.stars>=starsBefore+2);
 assert(st.story==20&&st.storyBlocked());st.deliveries=6;
 while(st.story<StoryEnd)assert(st.advanceStory());
 assert(!st.advanceStory()&&!st.chooseStory(0)&&st.valid());
 // Season 2 missions wait for the first season.
 Save ms=Save::fresh(5000);ms.contests=3;assert(!ms.claimMission(6));
 ms.missions=63;assert(ms.seasonTwo()&&ms.claimMission(6)&&ms.missionClaimed(6)&&ms.valid());
 // Selling frees a cell and pays by tier.
 Save sl=Save::fresh(5000);sl.cells[3]=5;int c1=sl.coins;
 assert(sl.sell(3)==Save::sellValue(5)&&sl.cells[3]==0&&sl.coins==c1+11&&sl.sell(3)==0);
 for(int i=0;i<Count;i++)if(sl.cells[i]<0){assert(sl.sell(i)==0&&sl.cells[i]<0);break;}
 // 3.35: the accessories open at level 4: the box lands on a free cell, makes buttons, merges up to the hat.
 Save ac=Save::fresh(5000);
 assert(!ac.accessories()&&!ac.hasAccessoryGenerator()&&ac.generate(5000,2)==-3);
 int prodGoal=ac.goal(2);assert(prodGoal>=1&&prodGoal<=14);
 ac.addXp(levelXp(AccessoryLevel)-ac.xp);
 assert(ac.level()==AccessoryLevel&&ac.accessories()&&ac.hasAccessoryGenerator()&&ac.valid());
 int box=-1;for(int i=0;i<Count;i++)if(ac.cells[i]==AccessoryGenerator)box=i;
 assert(box>=0);
 int g1=ac.generate(5000,2),g2=ac.generate(5000,2);
 assert(g1>=0&&g2>=0&&ac.cells[g1]==15&&ac.cells[g2]==15&&tier(15)==1);
 assert(ac.move(g1,g2)==2&&ac.cells[g2]==16);
 ac.cells[g1]=21;ac.cells[g2]=21;assert(ac.move(g1,g2)==0&&Save::sellValue(21)==22);
 bool asked=false;for(int r=0;r<8;r++){ac.rounds[2]=r;if(ac.goal(2)>=15)asked=true;}
 assert(asked);ac.rounds[2]=0;assert(ac.goal(2)==16);
 ac.cells[g1]=ac.goal(2);int acCoins=ac.coins,expect=ac.reward(2);assert(expect==30&&ac.deliver(2)&&ac.coins==acCoins+expect);
 // A full board at the level-up: the box waits for the first free cell.
 Save fb=Save::fresh(5000);for(int i=0;i<Count;i++)if(fb.cells[i]==0)fb.cells[i]=1;
 fb.addXp(levelXp(AccessoryLevel)-fb.xp);assert(fb.accessories()&&!fb.hasAccessoryGenerator());
 int sold=-1;for(int i=0;i<Count;i++)if(fb.cells[i]==1){sold=i;break;}
 assert(fb.sell(sold)>0&&fb.hasAccessoryGenerator()&&fb.cells[sold]==AccessoryGenerator&&fb.valid());
 // Two boxes are never valid.
 Save two=fb;for(int i=0;i<Count;i++)if(two.cells[i]==1){two.cells[i]=AccessoryGenerator;break;}
 assert(!two.valid());
 std::cout<<"PASS: three chains, independent orders, missions, wardrobe, room, save migration, levels, daily gift, runway contest, act 2, season 2, selling and accessories\n";
}
