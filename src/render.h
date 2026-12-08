#pragma once
#include <GLES3/gl3.h>
#include <android/asset_manager.h>
#include <android/log.h>
#include <cmath>
#include <cstdint>
#include <map>
#include <string>
#include <vector>
#include <algorithm>
#include <cstring>

namespace studio {
inline void log(const char* s){__android_log_print(ANDROID_LOG_INFO,"StarlightNative","%s",s);}
struct Color{float r,g,b,a;};
inline Color color(unsigned n,float a=1){return {((n>>16)&255)/255.f,((n>>8)&255)/255.f,(n&255)/255.f,a};}
inline Color white(float a=1){return {1,1,1,a};}
struct Rect{
 float x,y,w,h;
 bool contains(float px,float py)const{return px>=x&&py>=y&&px<x+w&&py<y+h;}
};
struct Texture {GLuint id=0; int w=0,h=0;};
struct Font{Texture tex;float advance[256]{};};
inline std::vector<unsigned char> readAsset(AAssetManager* am,const std::string& name){
 AAsset* a=AAssetManager_open(am,name.c_str(),AASSET_MODE_STREAMING);
 if(!a)return {};
 size_t len=AAsset_getLength(a);std::vector<unsigned char> bytes(len);size_t off=0;
 while(off<len){int n=AAsset_read(a,bytes.data()+off,len-off);if(n<=0)break;off+=n;}
 AAsset_close(a);if(off!=len)bytes.clear();return bytes;
}
inline GLuint shader(GLenum type,const char* source){
 GLuint sh=glCreateShader(type);glShaderSource(sh,1,&source,nullptr);glCompileShader(sh);
 GLint ok=0;glGetShaderiv(sh,GL_COMPILE_STATUS,&ok);
 if(!ok){char msg[4096]={};glGetShaderInfoLog(sh,sizeof(msg),nullptr,msg);__android_log_print(ANDROID_LOG_ERROR,"StarlightNative","Shader: %s",msg);glDeleteShader(sh);return 0;}
 return sh;
}
inline GLuint program(const char* vs,const char* fs){
 GLuint a=shader(GL_VERTEX_SHADER,vs),b=shader(GL_FRAGMENT_SHADER,fs);
 if(!a||!b){if(a)glDeleteShader(a);if(b)glDeleteShader(b);return 0;}
 GLuint p=glCreateProgram();glAttachShader(p,a);glAttachShader(p,b);glLinkProgram(p);
 glDeleteShader(a);glDeleteShader(b);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);
 if(!ok){char msg[4096]={};glGetProgramInfoLog(p,sizeof(msg),nullptr,msg);log(msg);glDeleteProgram(p);return 0;}return p;
}
static const char* Vertex=R"(#version 300 es
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
uniform vec2 viewSize;
out vec2 vUV;
void main(){vUV=uv;gl_Position=vec4(pos.x/viewSize.x*2.0-1.0,1.0-pos.y/viewSize.y*2.0,0,1);}
)";
static const char* ImageFragment=R"(#version 300 es
precision mediump float;
uniform sampler2D imageTex;
uniform vec4 tint;
in vec2 vUV;
out vec4 frag;
void main(){frag=texture(imageTex,vUV)*tint;}
)";
static const char* PanelFragment=R"(#version 300 es
precision highp float;
uniform vec2 size;
uniform float radius,border;
uniform vec4 top,bottom,edge;
in vec2 vUV;
out vec4 frag;
void main(){
 vec2 q=abs((vUV-0.5)*size)-(size*0.5-radius);
 float d=length(max(q,0.0))+min(max(q.x,q.y),0.0)-radius;
 float aa=max(fwidth(d),0.55);
 float a=1.0-smoothstep(-aa,aa,d);
 vec4 c=mix(top,bottom,vUV.y);
 float e=smoothstep(-border-aa,-border+aa,d);
 c=mix(c,edge,e*step(0.01,border));
 frag=vec4(c.rgb,c.a*a);
}
)";
static const char* PreviewFragment=R"(#version 300 es
precision highp float;
in vec2 vUV;
out vec4 frag;
uniform float angle;
uniform int item;
vec3 rotY(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x+s*p.z,p.y,-s*p.x+c*p.z);}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b;return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0)-r;}
float cyl(vec3 p,float r,float h){vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h);return min(max(d.x,d.y),0.0)+length(max(d,0.0));}
vec2 pick(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec2 scene(vec3 p){
 p=rotY(p,angle);
 vec2 d=vec2(100.,0.);
 if(item==0){
  d=vec2(box(p-vec3(0,-.24,0),vec3(.47,.51,.28),.13),1);
  d=pick(d,vec2(cyl(p-vec3(0,.40,0),.19,.15),2));
  d=pick(d,vec2(box(p-vec3(0,.66,0),vec3(.28,.15,.22),.06),2));
  d=pick(d,vec2(box(p-vec3(0,-.23,.415),vec3(.27,.22,.012),.025),3));
  d=pick(d,vec2(box(p-vec3(0,-.23,-.415),vec3(.27,.22,.012),.025),3));
  d=pick(d,vec2(box(p-vec3(0,-.72,0),vec3(.43,.038,.26),.07),2));
 }else if(item==1){
  vec3 q=p-vec3(0,-.12,0);
  float tor=length(vec2(length(q.xy)-.53,q.z))-.092;
  d=vec2(tor,2);
  d=pick(d,vec2(box(p-vec3(0,.44,0),vec3(.19,.08,.16),.04),2));
  vec3 g=abs(p-vec3(0,.72,0));
  float gem=max((g.x+g.y+g.z-.40)*.577, max(g.x-.29,max(g.y-.23,g.z-.28)));
  d=pick(d,vec2(gem,4));
  for(int i=0;i<4;i++){float a=float(i)*1.5708+.7854;vec3 c=vec3(cos(a)*.22,.60,sin(a)*.22);d=pick(d,vec2(length(p-c)-.055,2));}
 }else{
  d=vec2(box(p-vec3(0,-.30,0),vec3(.63,.41,.25),.12),5);
  d=pick(d,vec2(box(p-vec3(0,-.06,.29),vec3(.64,.22,.035),.06),6));
  vec3 q=p-vec3(0,.29,0);
  float handle=length(vec2(length(q.xy)-.36,q.z))-.055;
  d=pick(d,vec2(max(handle,-q.y-.02),6));
  d=pick(d,vec2(box(p-vec3(0,-.20,.37),vec3(.12,.10,.035),.03),2));
 }
 return d;
}
vec3 norm(vec3 p){vec2 e=vec2(.002,0);return normalize(vec3(scene(p+e.xyy).x-scene(p-e.xyy).x,scene(p+e.yxy).x-scene(p-e.yxy).x,scene(p+e.yyx).x-scene(p-e.yyx).x));}
float softShadow(vec3 p,vec3 l){
 float s=1.,t=.025;
 for(int i=0;i<12;i++){float d=scene(p+l*t).x;s=min(s,13.*d/t);t+=clamp(d,.04,.25);if(d<.002||t>2.2)break;}
 return clamp(s,.30,1.);
}
void main(){
 vec2 uv=(vUV-.5)*vec2(2.,-2.);
 vec3 bg=mix(vec3(.25,.105,.18),vec3(.92,.68,.52),clamp(1.-length(uv*.62+vec2(.14,-.27)),0.,1.));
 vec3 ro=vec3(0,.15,3.5),rd=normalize(vec3(uv*.91,-2.5));
 float t=0.;vec2 hit=vec2(100,0);
 for(int i=0;i<64;i++){hit=scene(ro+rd*t);if(hit.x<.002||t>6.)break;t+=max(hit.x,.002);}
 float plane=(-.89-ro.y)/rd.y;
 if(rd.y<-.001 && plane>0. && (t>6.||plane<t)){
  vec3 p=ro+rd*plane;float contact=exp(-dot(p.xz,p.xz)*2.9);
  bg=mix(bg,vec3(.19,.09,.13),contact*.48);
 }
 if(t<6.&&hit.x<.003){
  vec3 p=ro+rd*t,n=norm(p),v=-rd,l=normalize(vec3(-.65,.85,1.1)),l2=normalize(vec3(.9,.3,-.75));
  float mat=hit.y,metal=.02,rough=.28;vec3 base=vec3(.91,.36,.53);
  if(mat==2.){base=vec3(1.,.68,.27);metal=.83;rough=.16;}
  if(mat==3.){base=vec3(.98,.87,.70);rough=.62;}
  if(mat==4.){base=vec3(.30,.78,.92);metal=.38;rough=.06;}
  if(mat==5.){base=vec3(.52,.10,.25);rough=.39;}
  if(mat==6.){base=vec3(.80,.34,.43);rough=.36;}
  float ndl=max(dot(n,l),0.),rim=pow(1.-max(dot(n,v),0.),3.);
  float spec=pow(max(dot(n,normalize(l+v)),0.),mix(110.,12.,rough));
  float spec2=pow(max(dot(n,normalize(l2+v)),0.),35.);
  vec3 refl=reflect(-v,n);
  vec3 env=mix(vec3(.18,.055,.10),vec3(1.,.86,.63),smoothstep(-.4,.8,refl.y));
  env+=vec3(.48,.37,.30)*pow(max(dot(refl,normalize(vec3(-.7,.8,.4))),0.),14.);
  float sh=softShadow(p+n*.008,l);
  vec3 lit=base*(.36+.85*ndl*sh+.18*max(dot(n,l2),0.))*(1.-metal*.65)
   +env*base*(.20+metal*.76)+vec3(1.,.91,.77)*spec*(.52+metal*.6)+vec3(.55,.77,1.)*spec2*.32
   +rim*vec3(1.,.75,.65)*.20;
  if(mat==4.)lit+=.19*vec3(.25,.75,1.)*(.2+.8*rim);
  bg=lit;
 }
 bg=bg/(bg+vec3(.64));bg=pow(max(bg,0.),vec3(.77));
 frag=vec4(bg,1.);
}
)";
class Renderer {
 AAssetManager* am=nullptr;
 GLuint vbo=0,vao=0,imgProgram=0,panelProgram=0,previewProgram=0,previewFbo=0;
 Texture previewTex;
 std::map<std::string,Texture> images;
 Font fonts[2];
 float W=540,H=960;int surfaceW=0,surfaceH=0;
 Texture load(const std::string& s){
  auto bytes=readAsset(am,s+".rgba");Texture t;
  if(bytes.size()<8)return t;
  uint32_t w=0,h=0;memcpy(&w,bytes.data(),4);memcpy(&h,bytes.data()+4,4);
  if(!w||!h||w>4096||h>4096||bytes.size()!=8+size_t(w)*h*4)return t;
  t.w=(int)w;t.h=(int)h;glGenTextures(1,&t.id);glBindTexture(GL_TEXTURE_2D,t.id);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
  glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,t.w,t.h,0,GL_RGBA,GL_UNSIGNED_BYTE,bytes.data()+8);return t;
 }
 void uni(GLuint p,const char* n,Color c){glUniform4f(glGetUniformLocation(p,n),c.r,c.g,c.b,c.a);}
 void quad(GLuint p,Rect r,float u=0,float v=0,float u2=1,float v2=1){
  float vertices[]={r.x,r.y,u,v,r.x+r.w,r.y,u2,v,r.x,r.y+r.h,u,v2,r.x+r.w,r.y+r.h,u2,v2};
  glUniform2f(glGetUniformLocation(p,"viewSize"),W,H);
  glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);
  glBufferSubData(GL_ARRAY_BUFFER,0,sizeof(vertices),vertices);glDrawArrays(GL_TRIANGLE_STRIP,0,4);
 }
 void tex(Texture t,Rect r,Color c=white(),float u=0,float v=0,float u2=1,float v2=1){
  if(!t.id)return;glUseProgram(imgProgram);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,t.id);
  glUniform1i(glGetUniformLocation(imgProgram,"imageTex"),0);uni(imgProgram,"tint",c);quad(imgProgram,r,u,v,u2,v2);
 }
 std::vector<unsigned> chars(const std::string&s){
  std::vector<unsigned> r;for(size_t i=0;i<s.size();++i){unsigned c=(unsigned char)s[i];if((c&0xe0)==0xc0&&i+1<s.size())c=((c&31)<<6)|((unsigned char)s[++i]&63);else if(c>=128)c='?';r.push_back(c<256?c:'?');}return r;
 }
public:
 bool init(AAssetManager* assets){
  am=assets;imgProgram=program(Vertex,ImageFragment);panelProgram=program(Vertex,PanelFragment);previewProgram=program(Vertex,PreviewFragment);
  if(!imgProgram||!panelProgram)return false;
  glGenVertexArrays(1,&vao);glBindVertexArray(vao);glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,16*sizeof(float),nullptr,GL_DYNAMIC_DRAW);
  glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,4*sizeof(float),(void*)0);
  glEnableVertexAttribArray(1);glVertexAttribPointer(1,2,GL_FLOAT,GL_FALSE,4*sizeof(float),(void*)(2*sizeof(float)));
  for(int i=0;i<2;++i){std::string n=i?"serif":"font";fonts[i].tex=load(n);auto m=readAsset(am,n+".metrics");if(m.size()==sizeof(fonts[i].advance))memcpy(fonts[i].advance,m.data(),m.size());else for(auto& a:fonts[i].advance)a=35;}
  const char* names[]={"hero","backdrop","client","coin","energy","star","home","orders","book","dress","bag","spool","fabric","bow","kit","perfume","ring","generator","locked"};
  for(auto n:names)images[n]=load(n);
  if(previewProgram){
   previewTex.w=previewTex.h=384;glGenTextures(1,&previewTex.id);glBindTexture(GL_TEXTURE_2D,previewTex.id);
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
   glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,384,384,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
   glGenFramebuffers(1,&previewFbo);glBindFramebuffer(GL_FRAMEBUFFER,previewFbo);
   glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,previewTex.id,0);
   if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){glDeleteFramebuffers(1,&previewFbo);previewFbo=0;}
   glBindFramebuffer(GL_FRAMEBUFFER,0);
  }
  glDisable(GL_DEPTH_TEST);glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
  return fonts[0].tex.id&&fonts[1].tex.id&&images["hero"].id;
 }
 void destroy(){
  for(auto& p:images)if(p.second.id)glDeleteTextures(1,&p.second.id);images.clear();
  for(auto& f:fonts){if(f.tex.id)glDeleteTextures(1,&f.tex.id);f=Font{};}
  if(previewTex.id)glDeleteTextures(1,&previewTex.id);if(previewFbo)glDeleteFramebuffers(1,&previewFbo);
  if(vbo)glDeleteBuffers(1,&vbo);if(vao)glDeleteVertexArrays(1,&vao);
  if(imgProgram)glDeleteProgram(imgProgram);if(panelProgram)glDeleteProgram(panelProgram);if(previewProgram)glDeleteProgram(previewProgram);
  vbo=vao=imgProgram=panelProgram=previewProgram=previewFbo=0;previewTex=Texture{};
 }
 void begin(int w,int h){
  surfaceW=w;surfaceH=h;W=540;H=540.f*h/std::max(1,w);
  glViewport(0,0,w,h);glClearColor(.19,.07,.13,1);glClear(GL_COLOR_BUFFER_BIT);
 }
 float height()const{return H;}
 void panel(Rect r,Color top,Color bottom,float rad=12,Color edge=color(0xB9815C),float border=1){
  if(r.w<=0||r.h<=0)return;
  glUseProgram(panelProgram);glUniform2f(glGetUniformLocation(panelProgram,"size"),r.w,r.h);
  glUniform1f(glGetUniformLocation(panelProgram,"radius"),std::min(rad,std::min(r.w,r.h)*.5f));
  glUniform1f(glGetUniformLocation(panelProgram,"border"),border);uni(panelProgram,"top",top);uni(panelProgram,"bottom",bottom);uni(panelProgram,"edge",edge);quad(panelProgram,r);
 }
 void card(Rect r,bool gold=false,bool dark=false,float rad=12){
  panel({r.x-1,r.y+4,r.w+2,r.h+3},color(0x25111D,.38f),color(0x25111D,.08f),rad+2,white(0),0);
  if(gold)panel(r,color(0xFFF1B9),color(0xDB9A42),rad,color(0xA56B38),1.7);
  else if(dark)panel(r,color(0x82425D),color(0x421D36),rad,color(0xD9AB73),1.4);
  else panel(r,color(0xFFF9EB),color(0xF0D8C0),rad,color(0xC39368),1.1);
 }
 void image(const std::string& name,Rect r,Color c=white(),bool cover=false){
  auto i=images.find(name);if(i==images.end()||!i->second.id)return;auto t=i->second;
  float aspect=float(t.w)/t.h,a=r.w/r.h;
  if(cover){float u=0,v=0;if(aspect>a)u=(1-a/aspect)*.5f;else v=(1-aspect/a)*.5f;tex(t,r,c,u,v,1-u,1-v);}
  else{if(aspect>a){float h=r.w/aspect;r.y+=(r.h-h)*.5f;r.h=h;}else{float w=r.h*aspect;r.x+=(r.w-w)*.5f;r.w=w;}tex(t,r,c);}
 }
 float width(const std::string&s,float size,int f=0){float n=0;for(auto c:chars(s))n+=fonts[f].advance[c]*size/64.f;return n;}
 void text(const std::string&s,float x,float y,float size,Color c,bool center=false,int f=0){
  auto& font=fonts[f];float k=size/64.f;if(center)x-=width(s,size,f)*.5f;
  for(auto ch:chars(s)){
   float u=float(ch%16)/16.f,v=float(ch/16)/16.f;
   if(ch!=32)tex(font.tex,{x-3*k,y-48*k,88*k,96*k},c,u,v,u+1.f/16,v+1.f/16);
   x+=font.advance[ch]*k;
  }
 }
 void fitText(const std::string&s,Rect r,float max,Color c,bool center=true,int f=0){
  float w=width(s,max,f);float size=w>r.w?max*r.w/w:max;
  text(s,center?r.x+r.w*.5f:r.x,r.y+r.h*.5f,size,c,center,f);
 }
 void wrapped(const std::string&s,Rect r,float size,Color c,float leading=1.43f){
  std::string line,word;float y=r.y+size*.65f;
  auto push=[&](){if(word.empty())return;std::string candidate=line.empty()?word:line+" "+word;
   if(width(candidate,size)>r.w&&!line.empty()){text(line,r.x,y,size,c);y+=size*leading;line=word;}else line=candidate;word.clear();};
  for(char ch:s){if(ch==' '||ch=='\n'){push();if(ch=='\n'){text(line,r.x,y,size,c);line.clear();y+=size*leading;}}else word+=ch;}push();if(!line.empty()&&y<=r.y+r.h)text(line,r.x,y,size,c);
 }
 bool preview(Rect r,int item,float angle){
  if(!previewFbo||!previewProgram)return false;
  float oldW=W,oldH=H;W=H=384;
  glBindFramebuffer(GL_FRAMEBUFFER,previewFbo);glViewport(0,0,384,384);glDisable(GL_BLEND);
  glUseProgram(previewProgram);glUniform1f(glGetUniformLocation(previewProgram,"angle"),angle);glUniform1i(glGetUniformLocation(previewProgram,"item"),item);quad(previewProgram,{0,0,384,384});
  glBindFramebuffer(GL_FRAMEBUFFER,0);glViewport(0,0,surfaceW,surfaceH);W=oldW;H=oldH;glEnable(GL_BLEND);
  tex(previewTex,r,white(),0,1,1,0);return true;
 }
};
}
