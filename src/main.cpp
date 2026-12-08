#include "logic.h"
#include "render.h"
#include <android_native_app_glue.h>
#include <android/window.h>
#include <android/keycodes.h>
#include <EGL/egl.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <functional>

namespace studio {
using Clock=std::chrono::steady_clock;
static const Color Cream=color(0xFFF4E5), Ink=color(0x4B2737), Gold=color(0xF4D19B), Pink=color(0xEFAFC4);
static const char* items[]={"","Carretel","Tecido","Laço","Kit de costura","Perfume","Bolsa","Vestido"};
static const char* icons[]={"","spool","fabric","bow","kit","perfume","bag","dress"};
static const char* accessory[]={"Perfume Aurora","Anel de cristal","Bolsa Rubi"};
static const char* accessoryArt[]={"perfume","ring","bag"};
static const char* storyText[]={
 "Hoje o Ateliê Aurora abre suas portas. Lia recebe uma encomenda que pode mudar sua carreira.",
 "Bianca: Preciso de um look que conte uma história. A estreia é amanhã, e quero me sentir única.",
 "Lia: Vamos começar pelos detalhes. Uma coleção nasce de cada pequeno gesto, de cada ponto e de cada tecido.",
 "Bianca: Gostei da sua visão! Quero voltar para ver o resultado. Prepare o primeiro pedido.",
 "O ateliê está ganhando vida. Combine materiais, entregue pedidos e conquiste novas oportunidades."
};
enum Page{Home,Orders,Looks,Story};
struct Hotspot {Rect r;std::function<void()> action;};
struct Spark {float x,y,vx,vy,t;};
class Game {
 android_app* app;
 EGLDisplay display=EGL_NO_DISPLAY;EGLSurface surface=EGL_NO_SURFACE;EGLContext context=EGL_NO_CONTEXT;
 Renderer render;bool ready=false,focused=true;
 int sw=0,sh=0;float H=960;
 Save state;std::string saveFile;
 Page page=Home;
 std::vector<Hotspot> buttons;
 std::vector<Spark> sparks;
 Rect cells[Count]{},view3D{};
 int chosen=-1,drag=-1;
 float startX=0,startY=0,touchX=0,touchY=0,angle=0,previewAngle=0;
 bool down=false,dragging=false,turning=false;
 std::string toast;
 float toastTime=0;
 float clock=0;
 int lastEnergy=0;
 Clock::time_point last=Clock::now();
 long long now(){return (long long)std::time(nullptr);}
 void persist(){
  std::string tmp=saveFile+".tmp";FILE* f=fopen(tmp.c_str(),"wb");if(!f)return;
  bool ok=fwrite(&state,sizeof(state),1,f)==1;ok=fclose(f)==0&&ok;if(ok)rename(tmp.c_str(),saveFile.c_str());else remove(tmp.c_str());
 }
 void load(){
  state=Save::fresh(now());FILE* f=fopen(saveFile.c_str(),"rb");
  if(f){Save s;if(fread(&s,sizeof(s),1,f)==1&&s.valid())state=s;fclose(f);}state.refill(now());lastEnergy=state.energy;
 }
 void say(const std::string& s){toast=s;toastTime=2.7f;}
 void navigate(Page p){page=p;chosen=drag=-1;down=dragging=turning=false;toastTime=0;}
 void action(Rect r,std::function<void()> f){buttons.push_back({r,std::move(f)});}
 void button(Rect r,const std::string& label,const std::string& icon,std::function<void()> f,bool gold=false){
  render.card(r,gold,!gold,15);
  if(!icon.empty()){render.image(icon,{r.x+8,r.y+5,r.h-10,r.h-10});render.fitText(label,{r.x+r.h+2,r.y,r.w-r.h-10,r.h},20,gold?Ink:Cream,false);}
  else render.fitText(label,{r.x+8,r.y,r.w-16,r.h},19,gold?Ink:Cream);
  action(r,std::move(f));
 }
 void sparkle(float x,float y){
  for(int i=0;i<12;i++){float a=float(i)*6.2831853f/12;float speed=45+(i%4)*25;sparks.push_back({x,y,cosf(a)*speed,sinf(a)*speed,.65f});}
 }
 void background(bool portrait){
  render.image("backdrop",{0,0,540,H},color(0xD9B0AA),true);
  if(portrait)render.image("hero",{0,0,540,H},white(),true);
  render.panel({0,0,540,185},color(0x2F1528,.90f),color(0x2F1528,0),0,white(0),0);
 }
 void header(){
  render.text("STARLIGHT",270,27,30,Gold,true,1);
  render.text("A T E L I Ê   A U R O R A",270,52,11,Cream,true);
  const char* art[]={"energy","coin","star"};int values[]={state.energy,state.coins,state.stars};
  for(int i=0;i<3;++i){
   float x=14+i*173;Rect r={x,68,166,43};
   render.card(r,false,true,19);render.image(art[i],{x+4,69,45,41});render.text(std::to_string(values[i]),x+101,89,20,Cream,true);
  }
 }
 void nav(){
  float y=H-82;render.panel({0,y-13,540,95},color(0x421D36,.96f),color(0x2E162A),0,color(0xBA875E),1);
  const char* art[]={"home","orders","dress","book"};const char* label[]={"Início","Merge","Moda","História"};
  for(int i=0;i<4;++i){Rect r={10+i*132.f,y,124,68};bool active=page==(Page)i;render.card(r,active,!active,13);render.image(art[i],{r.x+40,r.y+3,44,42});render.text(label[i],r.x+62,r.y+55,14,active?Ink:Cream,true);action(r,[this,i](){navigate((Page)i);});}
 }
 void home(){
  background(true);
  render.panel({0,H-245,540,180},color(0x301224,0),color(0x301224,.95f),0,white(0),0);
  render.card({16,128,125,42},false,true,12);
  render.text("COLEÇÃO 01",78,149,13,Gold,true);
  // Compact side controls, leaving the central illustrated character visible.
  Rect a={14,238,72,85};render.card(a,false,true);render.image("book",{a.x+9,a.y+3,54,56});render.text("História",a.x+36,a.y+70,12,Cream,true);action(a,[this](){navigate(Story);});
  Rect b={454,330,72,85};render.card(b,false,true);render.image("dress",{b.x+8,b.y+3,56,56});render.text("Moda",b.x+36,b.y+70,12,Cream,true);action(b,[this](){navigate(Looks);});
  render.text("Lia Moraes",25,H-203,36,Cream,false,1);
  render.text("Estilista em ascensão",27,H-168,15,Gold);
  button({20,H-145,500,54},"JOGAR PEDIDOS","orders",[this](){navigate(Orders);},true);
  // A real interactive menu; the art itself is an illustration.
 }
 void generator(){
  int cell=state.generate(now());
  if(cell==-1){say("Sua energia acabou.");return;}if(cell==-2){say("O tabuleiro está cheio.");return;}
  chosen=cell;persist();sparkle(cells[cell].x+cells[cell].w/2,cells[cell].y+cells[cell].h/2);
  say("Novo material!");
 }
 void deliver(){
  if(state.deliver()){persist();chosen=-1;say("Pedido entregue! + moedas e estrelas");sparkle(270,175);}
  else say(std::string("Combine até criar: ")+items[state.goal()]);
 }
 void orders(){
  background(false);
  float top=122;
  render.card({14,top,512,94},false,false,14);
  render.image("client",{21,top+9,72,76},white(),true);
  render.text("PEDIDO DE BIANCA",101,top+20,12,color(0xA16067));
  render.fitText(items[state.goal()],{100,top+26,224,31},22,Ink,false,1);
  render.image("coin",{100,top+59,25,25});
  render.text("+"+std::to_string(state.reward()),128,top+71,15,Ink);
  render.image(icons[state.goal()],{254,top+10,77,77});
  Rect d={345,top+18,172,60};button(d,state.canDeliver()?"ENTREGAR":"PEDIDO","",[this](){deliver();},state.canDeliver());
  float bottom=H-230;
  float height=std::min(565.f,bottom-228);
  height=std::max(300.f,height);
  const float bx=15,by=227,bw=510,gap=3.5f;
  float cw=(bw-8*gap)/7,ch=(height-9*gap)/8;
  render.card({bx,by,bw,height},true,false,12);
  for(int i=0;i<Count;++i){
   Rect r={bx+gap+(i%Columns)*(cw+gap),by+gap+(i/Columns)*(ch+gap),cw,ch};cells[i]=r;
   int v=state.cells[i];bool active=chosen==i||drag==i;
   render.panel(r,active?color(0xFFF0AD):color(0xFFF9EB),active?color(0xEDBA5B):color(0xE9D4BF),6,active?color(0xB87532):color(0xD4B69A),active?2.5f:.8f);
   if(v!=0&&!(dragging&&i==drag)){
    const char* icon=v==Locked?"locked":v==Generator?"generator":icons[v];
    render.image(icon,{r.x+2,r.y+1,r.w-4,r.h-2});
    if(v>0){render.panel({r.x+r.w-17,r.y+r.h-17,15,15},color(0xFFF9E8,.96),color(0xEBD7BE),6,color(0xB68A65),.8);render.text(std::to_string(v),r.x+r.w-9.5f,r.y+r.h-9.5f,10,Ink,true);}
   }
  }
  float y=by+height+9;float remaining=H-89-y;
  if(remaining>55){
   render.card({15,y,510,std::min(remaining-57,64.f)},false,false,10);
   std::string msg="Arraste peças iguais para combinar.";
   if(chosen>=0&&state.cells[chosen]>0)msg=std::string(items[state.cells[chosen]])+"  •  nível "+std::to_string(state.cells[chosen]);
   if(chosen>=0&&state.cells[chosen]>0)render.image(icons[state.cells[chosen]],{21,y+2,51,51});
   render.fitText(msg,{75,y,442,std::min(remaining-57,64.f)},16,Ink,false);
  }
  button({18,H-142,504,49},"CRIAR PEÇA  ·  1 ENERGIA","spool",[this](){generator();},true);
  if(dragging&&drag>=0&&state.cells[drag]>0)render.image(icons[state.cells[drag]],{touchX-42,touchY-47,84,84},white(.93));
 }
 void looks(){
  background(false);
  render.text("COLEÇÃO AURORA",270,137,24,Gold,true,1);
  render.text("Acessórios • visualização 3D",270,165,14,Cream,true);
  float side=std::min(440.f,H-480.f);side=std::max(240.f,side);
  view3D={270-side/2,184,side,side};
  render.card({view3D.x-4,view3D.y-4,side+8,side+8},true,false,12);
  if(!render.preview(view3D,state.selectedLook,previewAngle))render.image(accessoryArt[state.selectedLook],view3D);
  render.text("Arraste para girar",270,view3D.y+side+16,12,Cream,true);
  float y=view3D.y+side+31;
  render.text(accessory[state.selectedLook],270,y+14,24,Gold,true,1);
  y+=38;
  for(int i=0;i<3;++i){
   Rect r={16+i*170.f,y,166,118};
   render.card(r,state.selectedLook==i,false,12);
   render.image(accessoryArt[i],{r.x+42,r.y+3,82,77});
   render.fitText(accessory[i],{r.x+5,r.y+76,r.w-10,21},14,Ink);
   std::string sub=state.unlocked&(1u<<i)?(state.selectedLook==i?"Selecionado":"Disponível"):std::to_string(i==1?85:120)+" moedas";
   render.text(sub,r.x+r.w/2,r.y+105,11,Ink,true);
   action(r,[this,i](){if(state.choose(i)){persist();say("Acessório selecionado");}else say("Moedas insuficientes.");});
  }
 }
 void story(){
  background(true);
  render.card({20,124,500,49},false,true,14);render.text("CAPÍTULO 01  •  A ESTREIA",270,148,16,Gold,true);
  float y=H-346;
  render.card({15,y,510,249},false,false,17);
  render.text(state.story==1?"BIANCA":state.story==2?"LIA":"ATELIÊ AURORA",33,y+27,14,color(0xA05A6F));
  render.wrapped(storyText[std::min(4,state.story)],{34,y+49,470,122},18,Ink,1.42f);
  button({29,y+185,482,49},state.story>=4?"IR AOS PEDIDOS":"CONTINUAR","",[this](){if(state.story<4){state.story++;persist();}else{if(state.story==4){state.story=5;state.coins+=25;persist();}navigate(Orders);}},true);
 }
 int cellAt(float x,float y){for(int i=0;i<Count;++i)if(cells[i].contains(x,y))return i;return -1;}
 void tapCell(int i){
  if(i<0)return;
  if(state.cells[i]==Generator){generator();return;}
  if(state.cells[i]==Locked){say("Combine ao lado para desbloquear.");return;}
  if(chosen==i){chosen=-1;return;}
  if(chosen>=0){int r=state.move(chosen,i);if(r){chosen=i;persist();if(r==2){sparkle(cells[i].x+cells[i].w/2,cells[i].y+cells[i].h/2);say(std::string("Novo item: ")+items[state.cells[i]]);}return;}}
  chosen=state.cells[i]>0?i:-1;
 }
public:
 explicit Game(android_app* a):app(a){saveFile=std::string(a->activity->internalDataPath)+"/studio.sav";load();}
 bool init(){
  if(!app->window)return false;shutdown();
  display=eglGetDisplay(EGL_DEFAULT_DISPLAY);if(display==EGL_NO_DISPLAY)return false;
  if(!eglInitialize(display,nullptr,nullptr))return false;
  eglBindAPI(EGL_OPENGL_ES_API);
  EGLint attrs[]={EGL_RENDERABLE_TYPE,0x0040,EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
  EGLConfig config;EGLint n=0;if(!eglChooseConfig(display,attrs,&config,1,&n)||!n)return false;
  EGLint fmt=0;eglGetConfigAttrib(display,config,EGL_NATIVE_VISUAL_ID,&fmt);ANativeWindow_setBuffersGeometry(app->window,0,0,fmt);
  const EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
  context=eglCreateContext(display,config,EGL_NO_CONTEXT,ca);surface=eglCreateWindowSurface(display,config,app->window,nullptr);
  if(context==EGL_NO_CONTEXT||surface==EGL_NO_SURFACE||!eglMakeCurrent(display,surface,surface,context))return false;
  eglSwapInterval(display,1);ready=render.init(app->activity->assetManager);
  last=Clock::now();if(ready){log("Native GLES3 renderer ready");frame();}
  return ready;
 }
 void shutdown(){
  if(display!=EGL_NO_DISPLAY){
   if(context!=EGL_NO_CONTEXT&&surface!=EGL_NO_SURFACE){eglMakeCurrent(display,surface,surface,context);render.destroy();}
   eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
   if(context!=EGL_NO_CONTEXT)eglDestroyContext(display,context);if(surface!=EGL_NO_SURFACE)eglDestroySurface(display,surface);
   eglTerminate(display);
  }
  display=EGL_NO_DISPLAY;context=EGL_NO_CONTEXT;surface=EGL_NO_SURFACE;ready=false;
 }
 void command(int32_t cmd){
  switch(cmd){
   case APP_CMD_INIT_WINDOW:init();break;
   case APP_CMD_TERM_WINDOW:persist();shutdown();break;
   case APP_CMD_GAINED_FOCUS:focused=true;last=Clock::now();break;
   case APP_CMD_LOST_FOCUS:focused=false;persist();break;
   case APP_CMD_PAUSE:persist();break;
   case APP_CMD_SAVE_STATE:persist();break;
   default:break;
  }
 }
 bool running()const{return ready&&focused;}
 void frame(){
  if(!ready)return;
  EGLint w=0,h=0;eglQuerySurface(display,surface,EGL_WIDTH,&w);eglQuerySurface(display,surface,EGL_HEIGHT,&h);if(w<=0||h<=0)return;
  sw=w;sh=h;
  float dt=std::min(.05f,std::chrono::duration<float>(Clock::now()-last).count());last=Clock::now();clock+=dt;
  state.refill(now());if(state.energy!=lastEnergy){lastEnergy=state.energy;persist();}
  toastTime=std::max(0.f,toastTime-dt);if(!turning)previewAngle+=dt*.32f;
  render.begin(sw,sh);H=render.height();buttons.clear();
  switch(page){case Home:home();break;case Orders:orders();break;case Looks:looks();break;case Story:story();break;}
  header();nav();
  for(auto& p:sparks){p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=70*dt;p.t-=dt;if(p.t>0)render.image("star",{p.x-7,p.y-7,14,14},white(std::min(1.f,p.t*2)));}
  sparks.erase(std::remove_if(sparks.begin(),sparks.end(),[](const Spark&p){return p.t<=0;}),sparks.end());
  if(toastTime>0){float y=page==Orders?H-203:H-235;render.panel({22,y,496,40},color(0x462238,.96),color(0x35182A,.96),12,color(0xDCB67C),1);render.fitText(toast,{33,y,474,40},15,Cream);}
  eglSwapBuffers(display,surface);
 }
 int input(AInputEvent* e){
  if(AInputEvent_getType(e)==AINPUT_EVENT_TYPE_KEY){
   if(AKeyEvent_getKeyCode(e)==AKEYCODE_BACK&&AKeyEvent_getAction(e)==AKEY_EVENT_ACTION_UP&&page!=Home){navigate(Home);return 1;}return 0;
  }
  if(AInputEvent_getType(e)!=AINPUT_EVENT_TYPE_MOTION||!ready||sw<=0)return 0;
  int type=AMotionEvent_getAction(e)&AMOTION_EVENT_ACTION_MASK;
  float x=AMotionEvent_getX(e,0)*540.f/sw,y=AMotionEvent_getY(e,0)*H/sh;touchX=x;touchY=y;
  if(type==AMOTION_EVENT_ACTION_DOWN){
   down=true;startX=x;startY=y;dragging=false;drag=-1;turning=page==Looks&&view3D.contains(x,y);angle=previewAngle;
   if(page==Orders){int i=cellAt(x,y);if(i>=0&&state.cells[i]>0)drag=i;}return 1;
  }
  if(type==AMOTION_EVENT_ACTION_MOVE&&down){
   if(turning)previewAngle=angle+(x-startX)*.014f;
   if(drag>=0&&(fabsf(x-startX)+fabsf(y-startY)>12))dragging=true;return 1;
  }
  if(type==AMOTION_EVENT_ACTION_CANCEL){down=dragging=turning=false;drag=-1;return 1;}
  if(type==AMOTION_EVENT_ACTION_UP&&down){
   down=false;if(turning){turning=false;return 1;}
   if(page==Orders&&dragging&&drag>=0){
    int dst=cellAt(x,y),r=state.move(drag,dst);if(r){chosen=dst;persist();if(r==2){sparkle(x,y);say(std::string("Novo item: ")+items[state.cells[dst]]);}}drag=-1;dragging=false;return 1;
   }
   drag=-1;dragging=false;
   for(auto i=buttons.rbegin();i!=buttons.rend();++i)if(i->r.contains(x,y)&&i->r.contains(startX,startY)){auto act=i->action;act();return 1;}
   if(page==Orders)tapCell(cellAt(x,y));return 1;
  }
  return 1;
 }
};
}
void android_main(android_app* app){
 app_dummy();ANativeActivity_setWindowFlags(app->activity,AWINDOW_FLAG_FULLSCREEN|AWINDOW_FLAG_KEEP_SCREEN_ON,0);
 studio::Game game(app);app->userData=&game;
 app->onAppCmd=[](android_app*a,int32_t cmd){static_cast<studio::Game*>(a->userData)->command(cmd);};
 app->onInputEvent=[](android_app*a,AInputEvent*e)->int32_t{return static_cast<studio::Game*>(a->userData)->input(e);};
 while(!app->destroyRequested){
  int events;android_poll_source* source=nullptr;
  int result=ALooper_pollOnce(game.running()?0:-1,nullptr,&events,reinterpret_cast<void**>(&source));
  if(result>=0&&source)source->process(app,source);
  if(app->destroyRequested)break;
  if(game.running())game.frame();
 }
 game.shutdown();
}
