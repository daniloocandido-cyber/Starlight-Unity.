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
 std::cout<<"PASS: two chains, independent orders, missions, wardrobe, room and save migration\n";
}
