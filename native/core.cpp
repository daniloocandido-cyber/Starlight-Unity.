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
        ClassDB::bind_method(D_METHOD("outfit"),&StudioCore::outfit);
        ClassDB::bind_method(D_METHOD("outfit_unlocked","i"),&StudioCore::outfit_unlocked);
        ClassDB::bind_method(D_METHOD("choose_outfit","i"),&StudioCore::choose_outfit);
        ClassDB::bind_method(D_METHOD("room_level"),&StudioCore::room_level);
        ClassDB::bind_method(D_METHOD("upgrade_room"),&StudioCore::upgrade_room);
        ClassDB::bind_method(D_METHOD("mission_progress","i"),&StudioCore::mission_progress);
        ClassDB::bind_method(D_METHOD("mission_target","i"),&StudioCore::mission_target);
        ClassDB::bind_method(D_METHOD("mission_claimed","i"),&StudioCore::mission_claimed);
        ClassDB::bind_method(D_METHOD("claim_mission","i"),&StudioCore::claim_mission);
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
    int outfit()const{return data.outfit;}
    bool outfit_unlocked(int i)const{return i>=0&&i<3&&(data.outfits&(1u<<i));}
    bool choose_outfit(int i){return data.chooseOutfit(i);}
    int room_level()const{return data.room;}
    bool upgrade_room(){return data.upgradeRoom();}
    int mission_progress(int i)const{return data.missionProgress(i);}
    int mission_target(int i)const{return data.missionTarget(i);}
    bool mission_claimed(int i)const{return data.missionClaimed(i);}
    bool claim_mission(int i){return data.claimMission(i);}
    Dictionary snapshot()const{
        Dictionary d;d["version"]=1;d["coins"]=data.coins;d["energy"]=data.energy;d["stars"]=data.stars;
        d["deliveries"]=data.deliveries;d["story"]=data.story;d["look"]=data.selectedLook;
        d["unlocked"]=int(data.unlocked);d["updated"]=int64_t(data.updated);d["cells"]=cells();
        d["produced"]=data.produced;d["merges"]=data.merges;d["outfit"]=data.outfit;d["outfits"]=int(data.outfits);
        d["room"]=data.room;d["missions"]=int(data.missions);
        d["order_0"]=data.rounds[0];d["order_1"]=data.rounds[1];d["order_2"]=data.rounds[2];return d;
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
        Variant v=d.get("cells",PackedInt32Array());if(v.get_type()!=Variant::PACKED_INT32_ARRAY)return false;
        PackedInt32Array a=v;if(a.size()!=studio::Count)return false;
        for(int i=0;i<studio::Count;i++)s.cells[i]=a[i];
        if(!s.valid()||s.coins>100000000||s.stars>100000000||s.deliveries>1000000)return false;
        s.addBeautyGenerator();data=s;data.refill(now);return true;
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
