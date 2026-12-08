#include "../src/logic.h"
#include <cassert>
#include <iostream>
int main(){
 using namespace studio;
 Save s=Save::fresh(1000); assert(s.valid());assert(s.energy==60);
 int n=s.generate(1000);assert(n>=0&&s.cells[n]==1&&s.energy==59);
 assert(s.move(0,1)==2&&s.cells[1]==2&&s.cells[0]==0);
 assert(s.move(1,0)==1&&s.cells[0]==2);
 s.cells[48]=2;s.cells[47]=2;s.cells[55]=Locked;assert(s.move(47,48)==2&&s.cells[55]==0);
 s.cells[0]=s.goal();int old=s.coins;assert(s.deliver()&&s.coins==old+40);
 s.refill(1240);assert(s.energy>=65);
 assert(s.choose(1)&&s.selectedLook==1&&(s.unlocked&2));
 assert(s.valid()); std::cout<<"PASS: save, energy, move, merge, unlock, order, purchase\n";
}
