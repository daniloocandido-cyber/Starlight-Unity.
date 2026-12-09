# Builds tools/cast/lia_rig.npz: Miora skeleton (bind), skin of the Miora mesh, and 5 clips.
import numpy as np, retarget
from rig import *
retarget.MAP.pop('Neck',None); retarget.MAP.pop('Head',None)
CC='/mnt/user-data/uploads/10fc6c2c-9b41-4d16-ae11-746db01e4dfd_Clap_Cheer.glb'
IDLE='/mnt/user-data/uploads/e10e823f-10fc6c2c-9b41-4d16-ae11-746db01e4dfd_Idle_1.fbx'
FPS=30
g=GLB(CC); m=g.mesh(); J=g.joints
# bind-pose locals from inverse bind matrices
Wb={}
for k,j in enumerate(J): Wb[j]=np.linalg.inv(g.ibm[k])
Wnon=g.world()
def bindlocal(j):
    p=g.parent[j]; Pw=Wb[p] if p in Wb else Wnon[p]
    L=np.linalg.inv(Pw)@Wb[j]; R=L[:3,:3]; s=np.linalg.norm(R,axis=0)
    return L[:3,3],m2q(R/s)
BT={};BR={}
for j in J: BT[j],BR[j]=bindlocal(j)
def fk(R,T=None):
    T=T or {}
    W={}
    for i in g.order:
        if i in BR: M=trs(T.get(i,BT[i]),R.get(i,BR[i]),[1,1,1])
        else: M=trs(g.T[i],g.R[i],g.S[i])
        W[i]=W[g.parent[i]]@M if i in g.parent else M
    return W
clips={}
def take_glb(name,t0,t1):
    ch=g.anim(name); ts=np.arange(t0,t1+1e-6,1/FPS); R=[];T=[]
    for t in ts:
        r,tt=g.sample(ch,t); R.append([r.get(j,BR[j]) for j in J]); T.append([tt.get(j,BT[j]) for j in J])
    return np.array(R),np.array(T)
clips['clap']=take_glb('Clap',0.0,4.0)
clips['cheer']=take_glb('Cheer',0.0,5.2)
times,rot=retarget.retarget_fbx(g,IDLE,FPS)
R=np.stack([rot[j] for j in J],1)
# ping-pong for a seamless loop, plus soft head sway
R=np.concatenate([R,R[-2:0:-1]],0)
n=len(R); hd=J.index(g.idx['Head']); nk=J.index(g.idx['NeckTwist02'])
for f in range(n):
    ph=2*np.pi*f/n
    R[f,hd]=qmul(R[f,hd],axang([0,0,1],3.0*np.sin(ph)))
    R[f,nk]=qmul(R[f,nk],axang([1,0,0],2.0*np.sin(2*ph)))
for f in range(n):
    for k in range(len(J)):
        if np.dot(R[f,k],R[f-1,k])<0: R[f,k]=-R[f,k]
clips['idle']=(R,np.tile(np.array([BT[j] for j in J]),(n,1,1)))
# --- hand-authored clips: world-direction targets on top of an idle frame
base=clips['idle'][0][0]
def solve(Rlocal,targets,extra=None):
    Rl={j:Rlocal[k].copy() for k,j in enumerate(J)}
    for bone,d in targets:
        j=g.idx[bone]; W=fk(Rl); Rw=W[j][:3,:3]/np.linalg.norm(W[j][:3,:3],axis=0)
        cur=Rw[:,1]; t=np.asarray(d,float); t/=np.linalg.norm(t)
        ax=np.cross(cur,t); s=np.linalg.norm(ax); c=np.dot(cur,t)
        if s>1e-8:
            Q=q2m(axang(ax,np.degrees(np.arctan2(s,c))))
            Rn=Q@Rw; p=g.parent[j]; Pw=W[p][:3,:3]/np.linalg.norm(W[p][:3,:3],axis=0)
            Rl[j]=m2q(Pw.T@Rn)
    if extra:
        for bone,q in extra: Rl[g.idx[bone]]=qmul(Rl[g.idx[bone]],q)
    return np.array([Rl[j] for j in J])
def ease(x): return x*x*(3-2*x)
def build(keys,dur):
    n=int(dur*FPS)+1; out=[]
    for f in range(n):
        t=f/FPS
        for a,b in zip(keys,keys[1:]):
            if a[0]<=t<=b[0]: break
        u=ease((t-a[0])/max(1e-6,b[0]-a[0]))
        out.append(np.array([slerp(a[1][k],b[1][k],u) for k in range(len(J))]))
    out=np.array(out)
    for f in range(1,len(out)):
        for k in range(len(J)):
            if np.dot(out[f,k],out[f-1,k])<0: out[f,k]=-out[f,k]
    return out
# wave with the right hand (character right = -X, front = +Z)
up=solve(base,[('R_Upperarm',(-0.62,0.45,0.30)),('R_Forearm',(-0.05,1,0.18)),('R_Hand',(-0.02,1,0.12))],[('Head',axang([0,0,1],-6))])
wl=solve(base,[('R_Upperarm',(-0.62,0.45,0.30)),('R_Forearm',(-0.62,1,0.2)),('R_Hand',(-0.7,1,0.15))],[('Head',axang([0,0,1],-6))])
wr=solve(base,[('R_Upperarm',(-0.62,0.45,0.30)),('R_Forearm',(0.45,1,0.2)),('R_Hand',(0.55,1,0.15))],[('Head',axang([0,0,1],-6))])
keys=[(0,base),(0.45,up),(0.7,wl),(0.95,wr),(1.2,wl),(1.45,wr),(1.7,wl),(1.95,up),(2.5,base)]
wave=build(keys,2.5); clips['wave']=(wave,np.tile(np.array([BT[j] for j in J]),(len(wave),1,1)))
# twirl: graceful arms, full turn on the Root
arms=solve(base,[('R_Upperarm',(-0.62,-0.74,0.26)),('R_Forearm',(-0.42,-0.5,0.76)),('L_Upperarm',(0.62,-0.74,0.26)),('L_Forearm',(0.42,-0.5,0.76))])
tw=build([(0,base),(0.35,arms),(1.85,arms),(2.3,base)],2.3)
root=J.index(g.idx['Root'])
for f in range(len(tw)):
    t=f/FPS; u=ease(min(1,max(0,(t-0.25)/1.6)))
    tw[f,root]=qmul(axang([0,1,0],360*u),BR[g.idx['Root']])
clips['twirl']=(tw,np.tile(np.array([BT[j] for j in J]),(len(tw),1,1)))

# ---------- 3.19 additions ----------
def wpos(Rl):
    W=fk({j:Rl[k] for k,j in enumerate(J)})
    return {g.names[j]:W[j][:3,3] for j in J}
def ik_dirs(Rl,side,target,pole):
    P=wpos(Rl); S=P[side+'_Upperarm']; E0=P[side+'_Forearm']; H0=P[side+'_Hand']
    a=np.linalg.norm(E0-S); b=np.linalg.norm(H0-E0)
    T=np.asarray(target,float); d=np.linalg.norm(T-S); d=min(d,a+b-1e-4); n=(T-S)/np.linalg.norm(T-S); T=S+n*d
    x=(a*a-b*b+d*d)/(2*d); hh=np.sqrt(max(a*a-x*x,0)); p=np.asarray(pole,float); p=p-np.dot(p,n)*n; p/=np.linalg.norm(p)
    E=S+n*x+p*hh
    return E-S,T-E
def pose_with(Rl,side,target,pole,hand_dir,extra=None):
    u,f=ik_dirs(Rl,side,target,pole)
    return solve(Rl,[(side+'_Upperarm',u),(side+'_Forearm',f),(side+'_Hand',hand_dir)],extra)
# hand on hip, head tilted toward that side, held like a fashion pose
hip=pose_with(base,'R',(-0.128,0.512,0.045),(-1,0.1,-0.55),(0.45,-0.75,0.35),[('Head',axang([0,0,1],-7)),('Spine02',axang([0,0,1],3))])
hip2=pose_with(base,'R',(-0.126,0.508,0.05),(-1,0.1,-0.55),(0.45,-0.75,0.35),[('Head',axang([0,0,1],-4)),('NeckTwist02',axang([0,1,0],8)),('Spine02',axang([0,0,1],3))])
posec=build([(0,base),(0.55,hip),(1.6,hip2),(2.6,hip),(3.2,base)],3.2)
clips['pose']=(posec,np.tile(np.array([BT[j] for j in J]),(len(posec),1,1)))
# look around: neck and head share the turn, spine follows a little
def look_at(deg,tilt=0):
    return solve(base,[],[('Spine02',axang([0,1,0],deg*0.2)),('NeckTwist01',axang([0,1,0],deg*0.3)),('NeckTwist02',axang([0,1,0],deg*0.25)),('Head',qmul(axang([0,1,0],deg*0.3),axang([1,0,0],tilt)))])
lk=build([(0,base),(0.55,look_at(26,-3)),(1.25,look_at(26,-3)),(1.95,look_at(-22,2)),(2.6,look_at(-22,2)),(3.2,base)],3.2)
clips['look']=(lk,np.tile(np.array([BT[j] for j in J]),(len(lk),1,1)))
# touch the hair: right hand to the side of the head, a stroke down, back to rest
hr1=pose_with(base,'R',(-0.098,0.80,0.0),(-0.8,-1.0,0.35),(0.25,0.9,-0.35),[('Head',axang([0,0,1],-9)),('NeckTwist02',axang([0,1,0],-6))])
hr2=pose_with(base,'R',(-0.118,0.735,-0.005),(-0.8,-1.0,0.4),(0.15,0.95,-0.3),[('Head',axang([0,0,1],-6)),('NeckTwist02',axang([0,1,0],-4))])
hc=build([(0,base),(0.6,hr1),(1.1,hr1),(1.7,hr2),(2.0,hr2),(2.6,base)],2.6)
clips['hair']=(hc,np.tile(np.array([BT[j] for j in J]),(len(hc),1,1)))
# mirrored idle for variety: world-space deltas reflected across the X=0 plane
Mx=np.diag([-1.0,1.0,1.0])
names=[g.names[j] for j in J]
def mirror_name(nm):
    return 'R_'+nm[2:] if nm.startswith('L_') else ('L_'+nm[2:] if nm.startswith('R_') else nm)
def rw_of(Rl):
    W=fk({j:Rl[k] for k,j in enumerate(J)})
    return {j:W[j][:3,:3]/np.linalg.norm(W[j][:3,:3],axis=0) for j in W}
Wbind=rw_of(np.array([BR[j] for j in J]))
def mirror_frame(Rl):
    W=rw_of(Rl); out={}
    Rw={}
    for i in g.order:
        if i not in J:
            Rw[i]=Wbind[i]; continue
        src=g.idx[mirror_name(g.names[i])]
        D=W[src]@Wbind[src].T; Dm=Mx@D@Mx
        Rw[i]=Dm@Wbind[i]
    for i in J:
        p=g.parent[i]; out[i]=m2q(Rw[p].T@Rw[i])
    return np.array([out[j] for j in J])
idle=clips['idle'][0]
idle2=np.array([mirror_frame(idle[f]) for f in range(len(idle))])
for f in range(1,len(idle2)):
    for k in range(len(J)):
        if np.dot(idle2[f,k],idle2[f-1,k])<0: idle2[f,k]=-idle2[f,k]
clips['idle2']=(idle2,clips['idle'][1])

# Root spin stored separately as a world yaw curve (applied by the writer to the Root's parent-space rotation)
spin=np.array([360*ease(min(1,max(0,(f/FPS-0.25)/1.6))) for f in range(len(tw))])
np.savez_compressed('/home/claude/anim/lia_clips.npz',joints=np.array([g.names[j] for j in J]),parents=np.array([J.index(g.parent[j]) if g.parent[j] in J else -1 for j in J]),
    bindT=np.array([BT[j] for j in J]),bindR=np.array([BR[j] for j in J]),ibm=g.ibm,twirl_spin=spin,
    **{f'{k}_R':v[0] for k,v in clips.items()},**{f'{k}_T':v[1] for k,v in clips.items()})
print({k:v[0].shape for k,v in clips.items()})
