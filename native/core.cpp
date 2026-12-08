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
    void advance_story(){if(data.story<5){++data.story;if(data.story==5)data.coins+=25;}}
    Dictionary snapshot()const{
        Dictionary d;d["version"]=1;d["coins"]=data.coins;d["energy"]=data.energy;d["stars"]=data.stars;
        d["deliveries"]=data.deliveries;d["story"]=data.story;d["look"]=data.selectedLook;
        d["unlocked"]=int(data.unlocked);d["updated"]=int64_t(data.updated);d["cells"]=cells();return d;
    }
    bool restore(Dictionary d,int64_t now){
        if(int64_t(d.get("version",0))!=1)return false;
        auto s=studio::Save::fresh(now);
        s.coins=int(d.get("coins",250));s.energy=int(d.get("energy",60));
        s.stars=int(d.get("stars",8));s.deliveries=int(d.get("deliveries",0));
        s.story=int(d.get("story",0));s.selectedLook=int(d.get("look",0));
        s.unlocked=unsigned(int64_t(d.get("unlocked",1)));s.updated=int64_t(d.get("updated",now));
        Variant v=d.get("cells",PackedInt32Array());if(v.get_type()!=Variant::PACKED_INT32_ARRAY)return false;
        PackedInt32Array a=v;if(a.size()!=studio::Count)return false;
        for(int i=0;i<studio::Count;i++)s.cells[i]=a[i];
        if(!s.valid()||s.coins>100000000||s.stars>100000000||s.deliveries>1000000)return false;
        data=s;data.refill(now);return true;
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
