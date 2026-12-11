#include "logic.h"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>

using namespace godot;
class StudioCore : public RefCounted {
    GDCLASS(StudioCore, RefCounted)
    studio::Save data=studio::Save::fresh(0);
protected:
    static void _bind_methods(){
        ClassDB::bind_method(D_METHOD("reset","now"),&StudioCore::reset);
        ClassDB::bind_method(D_METHOD("restore","record","now"),&StudioCore::restore);
        ClassDB::bind_method(D_METHOD("snapshot"),&StudioCore::snapshot);
        ClassDB::bind_method(D_METHOD("coins"),&StudioCore::coins);
        ClassDB::bind_method(D_METHOD("energy"),&StudioCore::energy);
        ClassDB::bind_method(D_METHOD("stars"),&StudioCore::stars);
        ClassDB::bind_method(D_METHOD("deliveries"),&StudioCore::deliveries);
        ClassDB::bind_method(D_METHOD("goal"),&StudioCore::goal);
        ClassDB::bind_method(D_METHOD("reward"),&StudioCore::reward);
        ClassDB::bind_method(D_METHOD("can_deliver"),&StudioCore::can_deliver);
        ClassDB::bind_method(D_METHOD("cells"),&StudioCore::cells);
        ClassDB::bind_method(D_METHOD("refill","now"),&StudioCore::refill);
        ClassDB::bind_method(D_METHOD("generate","now"),&StudioCore::generate);
        ClassDB::bind_method(D_METHOD("move_cell","a","b"),&StudioCore::move_cell);
        ClassDB::bind_method(D_METHOD("deliver"),&StudioCore::deliver);
        ClassDB::bind_method(D_METHOD("choose","i"),&StudioCore::choose);
        ClassDB::bind_method(D_METHOD("look"),&StudioCore::look);
        ClassDB::bind_method(D_METHOD("unlocked","i"),&StudioCore::unlocked);
        ClassDB::bind_method(D_METHOD("story"),&StudioCore::story);
        ClassDB::bind_method(D_METHOD("advance_story"),&StudioCore::advance_story);
        ClassDB::bind_method(D_METHOD("order_goal","slot"),&StudioCore::order_goal);
        ClassDB::bind_method(D_METHOD("order_reward","slot"),&StudioCore::order_reward);
        ClassDB::bind_method(D_METHOD("order_ready","slot"),&StudioCore::order_ready);
        ClassDB::bind_method(D_METHOD("deliver_order","slot"),&StudioCore::deliver_order);
        ClassDB::bind_method(D_METHOD("generate_beauty","now"),&StudioCore::generate_beauty);
        ClassDB::bind_method(D_METHOD("generate_accessory","now"),&StudioCore::generate_accessory);
        ClassDB::bind_method(D_METHOD("accessories"),&StudioCore::accessories);
        ClassDB::bind_method(D_METHOD("accessory_level"),&StudioCore::accessory_level);
        ClassDB::bind_method(D_METHOD("outfit"),&StudioCore::outfit);
        ClassDB::bind_method(D_METHOD("outfit_unlocked","i"),&StudioCore::outfit_unlocked);
        ClassDB::bind_method(D_METHOD("choose_outfit","i"),&StudioCore::choose_outfit);
        ClassDB::bind_method(D_METHOD("room_level"),&StudioCore::room_level);
        ClassDB::bind_method(D_METHOD("upgrade_room"),&StudioCore::upgrade_room);
        ClassDB::bind_method(D_METHOD("mission_progress","i"),&StudioCore::mission_progress);
        ClassDB::bind_method(D_METHOD("mission_target","i"),&StudioCore::mission_target);
        ClassDB::bind_method(D_METHOD("mission_claimed","i"),&StudioCore::mission_claimed);
        ClassDB::bind_method(D_METHOD("claim_mission","i"),&StudioCore::claim_mission);
        ClassDB::bind_method(D_METHOD("level"),&StudioCore::level);
        ClassDB::bind_method(D_METHOD("xp"),&StudioCore::xp);
        ClassDB::bind_method(D_METHOD("level_xp","level"),&StudioCore::level_xp);
        ClassDB::bind_method(D_METHOD("level_coins","level"),&StudioCore::level_coins);
        ClassDB::bind_method(D_METHOD("level_stars","level"),&StudioCore::level_stars);
        ClassDB::bind_method(D_METHOD("level_energy"),&StudioCore::level_energy);
        ClassDB::bind_method(D_METHOD("daily_ready","day"),&StudioCore::daily_ready);
        ClassDB::bind_method(D_METHOD("next_streak","day"),&StudioCore::next_streak);
        ClassDB::bind_method(D_METHOD("claim_daily","day"),&StudioCore::claim_daily);
        ClassDB::bind_method(D_METHOD("streak"),&StudioCore::streak);
        ClassDB::bind_method(D_METHOD("daily_reward","day","kind"),&StudioCore::daily_reward);
        ClassDB::bind_method(D_METHOD("theme"),&StudioCore::theme);
        ClassDB::bind_method(D_METHOD("theme_weight","theme","style"),&StudioCore::theme_weight);
        ClassDB::bind_method(D_METHOD("outfit_style","outfit","style"),&StudioCore::outfit_style);
        ClassDB::bind_method(D_METHOD("look_style","look","style"),&StudioCore::look_style);
        ClassDB::bind_method(D_METHOD("style_score","outfit","look"),&StudioCore::style_score);
        ClassDB::bind_method(D_METHOD("contest_level"),&StudioCore::contest_level);
        ClassDB::bind_method(D_METHOD("contest_energy"),&StudioCore::contest_energy);
        ClassDB::bind_method(D_METHOD("contests"),&StudioCore::contests);
        ClassDB::bind_method(D_METHOD("trophies"),&StudioCore::trophies);
        ClassDB::bind_method(D_METHOD("enter_contest","now"),&StudioCore::enter_contest);
        ClassDB::bind_method(D_METHOD("judge_score","j"),&StudioCore::judge_score);
        ClassDB::bind_method(D_METHOD("rival_score","r"),&StudioCore::rival_score);
        ClassDB::bind_method(D_METHOD("contest_place"),&StudioCore::contest_place);
        ClassDB::bind_method(D_METHOD("prize_coins"),&StudioCore::prize_coins);
        ClassDB::bind_method(D_METHOD("prize_stars"),&StudioCore::prize_stars);
        ClassDB::bind_method(D_METHOD("prize_xp"),&StudioCore::prize_xp);
        ClassDB::bind_method(D_METHOD("story_end"),&StudioCore::story_end);
        ClassDB::bind_method(D_METHOD("story_blocked"),&StudioCore::story_blocked);
        ClassDB::bind_method(D_METHOD("choose_story","option"),&StudioCore::choose_story);
        ClassDB::bind_method(D_METHOD("story_choice","k"),&StudioCore::story_choice);
        ClassDB::bind_method(D_METHOD("sell","i"),&StudioCore::sell);
        ClassDB::bind_method(D_METHOD("sell_value","item"),&StudioCore::sell_value);
        ClassDB::bind_method(D_METHOD("season_two"),&StudioCore::season_two);
    }
public:
    void reset(int64_t now){data=studio::Save::fresh(now);}
    int coins()const{return data.coins;}
    int energy()const{return data.energy;}
    int stars()const{return data.stars;}
    int deliveries()const{return data.deliveries;}
    int goal()const{return data.goal();}
    int reward()const{return data.reward();}
    bool can_deliver()const{return data.canDeliver();}
    int look()const{return data.selectedLook;}
    int story()const{return data.story;}
    bool unlocked(int i)const{return i>=0&&i<3&&(data.unlocked&(1u<<i));}
    PackedInt32Array cells()const{
        PackedInt32Array a;a.resize(studio::Count);
        for(int i=0;i<studio::Count;i++)a.set(i,data.cells[i]);return a;
    }
    void refill(int64_t n){data.refill(n);}
    int generate(int64_t n){return data.generate(n);}
    int move_cell(int a,int b){return data.move(a,b);}
    bool deliver(){return data.deliver();}
    bool choose(int i){return data.choose(i);}
    bool advance_story(){return data.advanceStory();}
    int order_goal(int i)const{return data.goal(i);}
    int order_reward(int i)const{return data.reward(i);}
    bool order_ready(int i)const{return data.canDeliver(i);}
    bool deliver_order(int i){return data.deliver(i);}
    int generate_beauty(int64_t now){return data.generate(now,1);}
    int generate_accessory(int64_t now){return data.generate(now,2);}
    bool accessories()const{return data.accessories();}
    int accessory_level()const{return studio::AccessoryLevel;}
    int outfit()const{return data.outfit;}
    bool outfit_unlocked(int i)const{return i>=0&&i<3&&(data.outfits&(1u<<i));}
    bool choose_outfit(int i){return data.chooseOutfit(i);}
    int room_level()const{return data.room;}
    bool upgrade_room(){return data.upgradeRoom();}
    int mission_progress(int i)const{return data.missionProgress(i);}
    int mission_target(int i)const{return data.missionTarget(i);}
    bool mission_claimed(int i)const{return data.missionClaimed(i);}
    bool claim_mission(int i){return data.claimMission(i);}
    int level()const{return data.level();}
    int xp()const{return data.xp;}
    int level_xp(int l)const{return studio::levelXp(l);}
    int level_coins(int l)const{return studio::levelCoins(l);}
    int level_stars(int l)const{return studio::levelStars(l);}
    int level_energy()const{return studio::LevelEnergy;}
    bool daily_ready(int day)const{return data.dailyReady(day);}
    int next_streak(int day)const{return data.nextStreak(day);}
    int claim_daily(int day){return data.claimDaily(day);}
    int streak()const{return data.streak;}
    int daily_reward(int day,int kind)const{
        if(day<1||day>7)return 0;
        return kind==0?studio::DailyCoins[day-1]:(kind==1?studio::DailyEnergy[day-1]:studio::DailyStars[day-1]);
    }
    int theme()const{return data.theme();}
    int theme_weight(int t,int a)const{return t>=0&&t<studio::ThemeCount&&a>=0&&a<3?studio::ThemeWeights[t][a]:0;}
    int outfit_style(int o,int a)const{return o>=0&&o<3&&a>=0&&a<3?studio::OutfitStyle[o][a]:0;}
    int look_style(int l,int a)const{return l>=0&&l<3&&a>=0&&a<3?studio::LookStyle[l][a]:0;}
    int style_score(int o,int l)const{return data.styleScore(o,l);}
    int contest_level()const{return studio::ContestLevel;}
    int contest_energy()const{return studio::ContestEnergy;}
    int contests()const{return data.contests;}
    int trophies()const{return data.trophies;}
    int enter_contest(int64_t now){return data.enterContest(now);}
    int judge_score(int j)const{return j>=0&&j<3?data.judge[j]:0;}
    int rival_score(int r)const{return r>=0&&r<2?data.rival[r]:0;}
    int contest_place()const{return data.place;}
    int prize_coins()const{return data.prizeCoins;}
    int prize_stars()const{return data.prizeStars;}
    int prize_xp()const{return data.prizeXp;}
    int story_end()const{return studio::StoryEnd;}
    bool story_blocked()const{return data.storyBlocked();}
    bool choose_story(int option){return data.chooseStory(option);}
    int story_choice(int k)const{return data.storyChoice(k);}
    int sell(int i){return data.sell(i);}
    int sell_value(int v)const{return studio::Save::sellValue(v);}
    bool season_two()const{return data.seasonTwo();}
    Dictionary snapshot()const{
        Dictionary d;d["version"]=1;d["coins"]=data.coins;d["energy"]=data.energy;d["stars"]=data.stars;
        d["deliveries"]=data.deliveries;d["story"]=data.story;d["look"]=data.selectedLook;
        d["unlocked"]=int(data.unlocked);d["updated"]=int64_t(data.updated);d["cells"]=cells();
        d["produced"]=data.produced;d["merges"]=data.merges;d["outfit"]=data.outfit;d["outfits"]=int(data.outfits);
        d["room"]=data.room;d["missions"]=int(data.missions);
        d["order_0"]=data.rounds[0];d["order_1"]=data.rounds[1];d["order_2"]=data.rounds[2];
        d["xp"]=data.xp;d["trophies"]=data.trophies;d["contests"]=data.contests;
        d["last_daily"]=data.lastDaily;d["streak"]=data.streak;
        d["story_choices"]=data.storyChoices;d["sold"]=data.sold;return d;
    }
    bool restore(Dictionary d,int64_t now){
        if(int64_t(d.get("version",0))!=1)return false;
        auto s=studio::Save::fresh(now);
        s.coins=int(d.get("coins",250));s.energy=int(d.get("energy",60));
        s.stars=int(d.get("stars",8));s.deliveries=int(d.get("deliveries",0));
        s.story=int(d.get("story",0));s.selectedLook=int(d.get("look",0));
        s.unlocked=unsigned(int64_t(d.get("unlocked",1)));s.updated=int64_t(d.get("updated",now));
        s.produced=int(d.get("produced",0));s.merges=int(d.get("merges",0));
        s.outfit=int(d.get("outfit",0));s.outfits=unsigned(int64_t(d.get("outfits",1)));
        s.room=int(d.get("room",0));s.missions=unsigned(int64_t(d.get("missions",0)));
        s.rounds[0]=int(d.get("order_0",0));s.rounds[1]=int(d.get("order_1",0));s.rounds[2]=int(d.get("order_2",0));
        if(d.has("xp"))s.xp=int(d.get("xp",0));
        else{
            // Saves from before 3.32: XP for what was already done (no level-up prizes paid twice).
            int claimed=0;for(int i=0;i<studio::MissionCount;i++)if(s.missions&(1u<<i))claimed++;
            s.xp=std::min(100000000LL,(long long)s.merges+6LL*s.deliveries+10LL*claimed+2LL*s.story);
        }
        s.trophies=int(d.get("trophies",0));s.contests=int(d.get("contests",0));
        s.lastDaily=int(d.get("last_daily",-1));s.streak=int(d.get("streak",0));
        s.storyChoices=int(d.get("story_choices",0));s.sold=int(d.get("sold",0));
        Variant v=d.get("cells",PackedInt32Array());if(v.get_type()!=Variant::PACKED_INT32_ARRAY)return false;
        PackedInt32Array a=v;if(a.size()!=studio::Count)return false;
        for(int i=0;i<studio::Count;i++)s.cells[i]=a[i];
        if(!s.valid()||s.coins>100000000||s.stars>100000000||s.deliveries>1000000)return false;
        s.addBeautyGenerator();s.addAccessoryGenerator();data=s;data.refill(now);return true;
    }
};
static void initialize(ModuleInitializationLevel level){
    if(level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(StudioCore);
}
static void terminate(ModuleInitializationLevel){}
extern "C" {
GDExtensionBool GDE_EXPORT studio_init(GDExtensionInterfaceGetProcAddress proc,GDExtensionClassLibraryPtr lib,GDExtensionInitialization* init){
    GDExtensionBinding::InitObject obj(proc,lib,init);
    obj.register_initializer(initialize);obj.register_terminator(terminate);
    obj.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return obj.init();
}
}
