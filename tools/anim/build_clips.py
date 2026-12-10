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

# ---------- 3.20: gestures layered on the living idle, with clavicle follow and springs ----------
idleR=clips['idle'][0]
def unit(v):
    v=np.asarray(v,float); return v/np.linalg.norm(v)
def rotmat(axis,deg): return q2m(axang(axis,deg))
def wrot(Rl,bone,axis,deg):
    j=g.idx[bone]; W=fk({jj:Rl[k] for k,jj in enumerate(J)})
    Rw=W[j][:3,:3]/np.linalg.norm(W[j][:3,:3],axis=0); p=g.parent[j]; Pw=W[p][:3,:3]/np.linalg.norm(W[p][:3,:3],axis=0)
    out=Rl.copy(); out[J.index(j)]=m2q(Pw.T@(rotmat(axis,deg)@Rw)); return out
def aim(Rl,bone,d):
    j=g.idx[bone]; W=fk({jj:Rl[k] for k,jj in enumerate(J)})
    Rw=W[j][:3,:3]/np.linalg.norm(W[j][:3,:3],axis=0); cur=Rw[:,1]; t=unit(d)
    ax=np.cross(cur,t); s_=np.linalg.norm(ax); c_=np.dot(cur,t)
    if s_<1e-8: return Rl
    Rn=q2m(axang(ax,np.degrees(np.arctan2(s_,c_))))@Rw; p=g.parent[j]; Pw=W[p][:3,:3]/np.linalg.norm(W[p][:3,:3],axis=0)
    out=Rl.copy(); out[J.index(j)]=m2q(Pw.T@Rn); return out
def bpos(Rl,bone):
    W=fk({jj:Rl[k] for k,jj in enumerate(J)}); return W[g.idx[bone]][:3,3]
def bdir(Rl,bone):
    W=fk({jj:Rl[k] for k,jj in enumerate(J)}); R=W[g.idx[bone]][:3,:3]; return unit(R[:,1])
def clavicle_follow(Rl,side,arm_dir):
    # A raised arm lifts the shoulder girdle: up to ~26 degrees, a little forward when reaching forward.
    d=unit(arm_dir); elev=np.degrees(np.arcsin(np.clip(d[1],-1,1)))
    lift=np.clip(0.42*(elev+25.0),0.0,26.0); fwd=np.clip(0.30*np.degrees(np.arcsin(np.clip(d[2],-1,1))),0.0,10.0)
    c0=bdir(Rl,side+'_Clavicle')
    ax_up=unit(np.cross(c0,[0,1,0])); c1=rotmat(ax_up,lift)@c0
    ax_f=unit(np.cross(c1,[0,0,1])); c2=rotmat(ax_f,fwd)@c1
    return aim(Rl,side+'_Clavicle',c2)
def ik_arm(Rl,side,target,pole):
    S=bpos(Rl,side+'_Upperarm'); E0=bpos(Rl,side+'_Forearm'); H0=bpos(Rl,side+'_Hand')
    a_=np.linalg.norm(E0-S); b_=np.linalg.norm(H0-E0)
    T=np.asarray(target,float); n=unit(T-S); d=min(np.linalg.norm(T-S),a_+b_-1e-4); T=S+n*d
    x=(a_*a_-b_*b_+d*d)/(2*d); hh=np.sqrt(max(a_*a_-x*x,0)); p=np.asarray(pole,float); p=unit(p-np.dot(p,n)*n)
    E=S+n*x+p*hh
    return E-S,T-E
# 3.21: anatomical elbow. The forearm only bends around the elbow hinge (no twist through the joint),
# and the upper arm rolls so that hinge lies in the bend plane, like a real shoulder rotation.
def _nrm3(M): U,_,Vt=np.linalg.svd(M[:3,:3]); return U@Vt
HINGE={}
for _side in 'RL':
    ju=g.idx[_side+'_Upperarm']; jf=g.idx[_side+'_Forearm']
    Ru0=_nrm3(np.linalg.inv(g.ibm[J.index(ju)])); Rf0=_nrm3(np.linalg.inv(g.ibm[J.index(jf)]))
    u0=Ru0[:,1]; f0=Rf0[:,1]
    h0=np.cross(u0,f0)
    h0=unit(h0) if np.linalg.norm(h0)>0.05 else unit(np.cross(u0,[0,0,1]))
    if np.dot(np.cross(h0,u0),[0,0,1])<0: h0=-h0          # positive bend = flexion toward the front
    hl=Ru0.T@h0; hl=unit(hl-np.dot(hl,[0,1,0])*np.array([0,1,0]))
    HINGE[_side]=(hl,Ru0.T@f0)
def wrot3(Rl,bone):
    W=fk({jj:Rl[k] for k,jj in enumerate(J)}); R=W[g.idx[bone]][:3,:3]; return R/np.linalg.norm(R,axis=0)
def arm_hinge(Rl,side,u,f,wrist=0.0):
    u=unit(u); f=unit(f); hl,f0l=HINGE[side]
    Rp=wrot3(Rl,side+'_Clavicle')
    h=np.cross(u,f)
    if np.linalg.norm(h)<0.02:
        h=wrot3(Rl,side+'_Upperarm')@hl
    h=unit(h-np.dot(h,u)*u)
    yl=np.array([0.0,1.0,0.0])
    L=np.stack([hl,yl,np.cross(hl,yl)],1); Wm=np.stack([h,u,np.cross(h,u)],1)
    Ru=Wm@L.T
    out=Rl.copy(); out[J.index(g.idx[side+'_Upperarm'])]=m2q(Rp.T@Ru)
    fl=Ru.T@f
    def proj(v): v=v-np.dot(v,hl)*hl; return unit(v)
    a0=proj(f0l); a1=proj(fl)
    ang=np.degrees(np.arctan2(np.dot(np.cross(a0,a1),hl),np.dot(a0,a1)))
    kf=J.index(g.idx[side+'_Forearm']); out[kf]=qmul(axang(hl,ang),BR[g.idx[side+'_Forearm']])
    kh=J.index(g.idx[side+'_Hand']); out[kh]=qmul(axang([1,0,0],wrist),BR[g.idx[side+'_Hand']]) if wrist else BR[g.idx[side+'_Hand']].copy()
    return out
# 3.30: hand orientation in world space. Finger axis and palm normal of each hand bone, measured on the
# mesh (bone space); the twist part relative to the forearm is shared with the forearm twist bones so
# the wrist never wrings like a candy wrapper.
HAND_AXES={'R':(np.array([0.062,0.946,-0.319]),np.array([-0.998,0.068,0.006])),
           'L':(np.array([-0.212,0.93,-0.3]),np.array([0.977,0.195,-0.084]))}
def frame_of(a,b):
    a=unit(a); b=unit(b-np.dot(b,a)*a); return np.stack([a,b,np.cross(a,b)],1)
def hand_world(Rl,side,fingers,palm):
    fl,nl=HAND_AXES[side]
    Rd=frame_of(fingers,palm)@frame_of(fl,nl).T                 # desired world rotation of the hand
    kh=J.index(g.idx[side+'_Hand']); Rf=wrot3(Rl,side+'_Forearm')
    Lh=Rf.T@Rd                                                   # hand local (forearm space)
    L0=q2m(BR[g.idx[side+'_Hand']])
    D=Lh@L0.T                                                    # change from the bind wrist, forearm space
    q=m2q(D); ax=np.array([0.0,1.0,0.0])                         # forearm bones run along +y
    tw=np.array([0.0,q[1],0.0,q[3]]); tw/=np.linalg.norm(tw)
    ang=2*np.degrees(np.arctan2(tw[1],tw[3]))
    out=Rl.copy(); out[kh]=m2q(Lh)
    for nm,share in ((side+'_ForearmTwist01',1/3),(side+'_ForearmTwist02',1/3)):
        j=g.idx[nm]; k=J.index(j); p_=g.parent[j]
        axl=ax if p_==g.idx[side+'_Forearm'] else q2m(BR[p_]).T@ax
        out[k]=qmul(axang(axl,ang*share),BR[j])
    return out
def pose(base,spec):
    Rl=base.copy()
    for item in spec:
        kind=item[0]
        if kind=='arm':      # ('arm', side, upper_dir, fore_dir, wrist_degrees)
            _,side,u,f,wr=item
            Rl=clavicle_follow(Rl,side,u)
            Rl=arm_hinge(Rl,side,u,f,wr)
        elif kind=='ik':     # ('ik', side, anchor_bone, offset, pole, wrist_degrees)
            _,side,anchor,off,pole_,wr=item
            tgt=bpos(Rl,anchor)+np.asarray(off,float)
            u,f=ik_arm(Rl,side,tgt,pole_)
            Rl=clavicle_follow(Rl,side,u)
            u,f=ik_arm(Rl,side,tgt,pole_)
            Rl=arm_hinge(Rl,side,u,f,wr)
        elif kind=='hand':   # ('hand', side, finger_dir_world, palm_normal_world)
            _,side,fw,nw=item
            Rl=hand_world(Rl,side,fw,nw)
        elif kind=='handf':  # ('handf', side, look_at_point, wrist_flex_degrees, roll_degrees): hand continues the forearm
            _,side,tg,fx,rl=item
            Rl=hand_follow(Rl,side,tg,fx,rl)
        elif kind=='w':      # ('w', bone, axis, degrees) world-axis rotation of a bone (children follow)
            _,bone,axis,deg=item
            Rl=wrot(Rl,bone,axis,deg)
    return Rl
def ease(x): return x*x*(3-2*x)
SPRING={'R_Clavicle':(4.5,0.9),'L_Clavicle':(4.5,0.9),'R_Upperarm':(3.6,0.8),'L_Upperarm':(3.6,0.8),
        'R_Forearm':(3.3,0.62),'L_Forearm':(3.3,0.62),'R_Hand':(3.7,0.45),'L_Hand':(3.7,0.45),
        'Spine02':(2.8,0.85),'NeckTwist01':(3.2,0.72),'NeckTwist02':(3.2,0.72),'Head':(3.0,0.68)}
def springs(out):
    sub=8; dt=1.0/(FPS*sub)
    for nm,(fr,z) in SPRING.items():
        k=J.index(g.idx[nm]); w=2*np.pi*fr; x=out[0,k].copy(); v=np.zeros(4)
        res=[]
        for f in range(len(out)):
            tq=out[f,k].copy()
            if np.dot(tq,x)<0: tq=-tq
            for _ in range(sub):
                acc=w*w*(tq-x)-2*z*w*v; v+=acc*dt; x+=v*dt
            res.append(x/np.linalg.norm(x))
        out[:,k]=np.array(res)
    return out
def gesture(keys,dur,settle=0.5,post=None):
    n=int((dur+settle)*FPS)+1; out=[]
    for f in range(n):
        t=f/FPS; base=idleR[f%len(idleR)]
        if t>=keys[-1][0]: A=pose(base,keys[-1][1]); out.append(A); continue
        for ka,kb in zip(keys,keys[1:]):
            if ka[0]<=t<=kb[0]: break
        u=ease((t-ka[0])/max(1e-6,kb[0]-ka[0]))
        A=pose(base,ka[1]); B=pose(base,kb[1])
        out.append(np.array([slerp(A[k],B[k],u) for k in range(len(J))]))
    out=np.array(out)
    if post: out=post(out)
    out=springs(out)
    for f in range(1,len(out)):
        for k in range(len(J)):
            if np.dot(out[f,k],out[f-1,k])<0: out[f,k]=-out[f,k]
    return out
def keep_T(R): return np.tile(np.array([BT[j] for j in J]),(len(R),1,1))
Y=[0,1,0]; Z=[0,0,1]; X=[1,0,0]
# wave: arm up with the elbow out, the forearm swings, the hand flaps behind it (springs)
UP=('arm','R',(-0.55,0.5,0.32),(-0.08,1,0.15),0.0)
def wv(fx): return ('arm','R',(-0.55,0.5,0.32),(fx,1,0.18),0.0)
lean=[('w','Spine02',Z,-3.0),('w','Head',Z,-7.0)]
wave=gesture([(0,[]),(0.38,[UP]+lean),(0.62,[wv(-0.55)]+lean),(0.86,[wv(0.38)]+lean),(1.1,[wv(-0.55)]+lean),(1.34,[wv(0.38)]+lean),(1.58,[wv(-0.4)]+lean),(1.82,[UP]+lean),(2.25,[])],2.25)
clips['wave']=(wave,keep_T(wave))
# hand on hip, weight on one leg, head tilt: a fashion pose that breathes
HIP=('ik','R','Pelvis',(-0.119,0.012,0.008),(-1,0.1,-0.55),0.0)
p1=[HIP,('w','Hip',Z,3.5),('w','Spine02',Z,-4.0),('w','Head',Z,-7.0),('w','NeckTwist02',Y,5.0)]
p2=[HIP,('w','Hip',Z,4.5),('w','Spine02',Z,-4.5),('w','Head',Z,-3.5),('w','NeckTwist02',Y,11.0)]
posec=gesture([(0,[]),(0.55,p1),(1.6,p2),(2.6,p1),(3.15,[])],3.15)
clips['pose']=(posec,keep_T(posec))
# look around: spine starts, neck follows, head arrives last (springs give the lag)
def lk(deg,tilt): return [('w','Spine02',Y,deg*0.18),('w','NeckTwist01',Y,deg*0.28),('w','NeckTwist02',Y,deg*0.24),('w','Head',Y,deg*0.30),('w','Head',X,tilt)]
look=gesture([(0,[]),(0.55,lk(26,-3)),(1.25,lk(27,-2)),(1.95,lk(-22,2)),(2.6,lk(-23,1)),(3.1,[])],3.1)
clips['look']=(look,keep_T(look))
# fix the hair: hand to the side/back of the head, a stroke down, release
# run the fingers through the hair: wrist goes over the top of the head from front to back,
# elbow raised out to the side (open elbow, no folding)
H1=('ik','R','Head',(-0.058,0.098,-0.012),(-1,0.75,-0.1),0.0)
H2=('ik','R','Head',(-0.034,0.086,-0.062),(-1,0.8,-0.2),0.0)
hair=gesture([(0,[]),(0.62,[H1,('w','Head',Z,-8.0),('w','NeckTwist02',Y,-5.0)]),(1.0,[H1,('w','Head',Z,-9.0),('w','NeckTwist02',Y,-6.0),('w','Head',X,-3.0)]),(1.65,[H2,('w','Head',Z,-6.0),('w','Head',X,-6.0)]),(1.95,[H2,('w','Head',Z,-5.0),('w','Head',X,-5.0)]),(2.55,[])],2.55)
clips['hair']=(hair,keep_T(hair))
# twirl: anticipation, a sprung 360 on the root, upper body lags and the head spots the camera
ARMS=[('arm','R',(-0.62,-0.74,0.26),(-0.42,-0.5,0.76),0.0),('arm','L',(0.62,-0.74,0.26),(0.42,-0.5,0.76),0.0)]
root=J.index(g.idx['Root'])
def spin_profile(n):
    tgt=[]
    for f in range(n):
        t=f/FPS
        if t<0.2: a=0.0
        elif t<0.42: a=-14.0*ease((t-0.2)/0.22)
        elif t<1.62: a=-14.0+374.0*ease((t-0.42)/1.2)
        else: a=360.0
        tgt.append(a)
    w=2*np.pi*2.6; z=0.72; x=0.0; v=0.0; dt=1.0/(FPS*8); out=[]
    for a in tgt:
        for _ in range(8):
            acc=w*w*(a-x)-2*z*w*v; v+=acc*dt; x+=v*dt
        out.append(x)
    return np.array(out)
def twirl_post(R):
    yaw=spin_profile(len(R)); vel=np.gradient(yaw)*FPS
    out=R.copy()
    for f in range(len(R)):
        lag=float(np.clip(-0.045*vel[f],-14,14)); spot=float(np.clip(-0.11*vel[f],-38,38))
        Rl=wrot(out[f],'Spine02',Y,lag); Rl=wrot(Rl,'Head',Y,spot)
        Rl[root]=qmul(axang([0,1,0],yaw[f]),BR[g.idx['Root']])
        out[f]=Rl
    return out
tw=gesture([(0,[]),(0.32,ARMS),(1.9,ARMS),(2.35,[])],2.35,0.45,twirl_post)
clips['twirl']=(tw,keep_T(tw))
# 3.29: home screen. She stands still (the idle's motion kept at 22%, a slow breath), only the
# head and face live: glances, a head tilt, and looking at her nails.
def qmean(Q):
    A=Q.copy()
    for i in range(1,len(A)):
        if np.dot(A[i],A[0])<0: A[i]=-A[i]
    m=A.mean(0); return m/np.linalg.norm(m)
_mean=np.array([qmean(idleR[:,k]) for k in range(len(J))])
calmR=np.array([[slerp(_mean[k],idleR[f,k],0.22) for k in range(len(J))] for f in range(len(idleR))])
def breath(R):
    out=R.copy()
    for f in range(len(R)):
        b=np.sin(2*np.pi*f/FPS/4.0)
        out[f]=wrot(out[f],'Spine02',X,0.9*b); out[f]=wrot(out[f],'Spine01',X,0.5*b)
    return out
_saved=idleR; idleR=calmR
def calm_gesture(keys,dur,loop=False):
    R=gesture(keys,dur,0.0 if loop else 0.6)
    if loop: R=R[:int(round(dur*FPS))]
    return breath(R)
calm=calm_gesture([(0,[]),(1.6,lk(14,-2)),(3.2,lk(14,-2)),(4.4,[('w','Head',Z,-6.0)]),(5.8,[('w','Head',Z,-6.0)]),(7.2,lk(-11,1.5)),(8.6,lk(-11,1.5)),(10.0,[])],10.0,True)
clips['calm']=(calm,keep_T(calm))
# 3.31: look at the nails, the natural way. The right forearm comes up in front of the chest, the hand
# simply continues it (straight wrist), the palm turns to her face and the fingers curl in (finger bones
# from lia_rig_apply), so the nails face her eyes and the back of the hand faces the camera. The hand
# rises along one smooth arc (no stop half way), she looks, turns the hand a little, looks again, lowers it.
def headlook(yaw,pitch):
    return [('w','NeckTwist02',Y,yaw*0.4),('w','Head',Y,yaw*0.6),('w','NeckTwist02',X,pitch*0.35),('w','Head',X,pitch*0.65)]
EYE_C=(0.0,0.867,0.093)
def hand_follow(Rl,side,target,flex,roll=0.0):
    # the wrist keeps its modelled (relaxed) shape: the hand only turns with the forearm so the palm faces
    # the target, then bends a little toward the palm; no sideways bend at the wrist
    Rf=wrot3(Rl,side+'_Forearm'); fa=unit(Rf[:,1]); fl,nl=HAND_AXES[side]
    Rh=Rf@q2m(BR[g.idx[side+'_Hand']])
    d=np.asarray(target[1],float) if target[0]=='dir' else np.asarray(target,float)-bpos(Rl,side+'_Hand')
    a=unit(Rh@nl-np.dot(Rh@nl,fa)*fa); b=unit(d-np.dot(d,fa)*fa)
    ang=float(np.clip(np.degrees(np.arctan2(np.dot(np.cross(a,b),fa),np.dot(a,b))),-85.0,80.0))+roll   # forearm turn stays in the human range
    Rh=rotmat(fa,ang)@Rh
    l=unit(np.cross(Rh@fl,Rh@nl)); Rh=rotmat(l,flex)@Rh
    return hand_world(Rl,side,Rh@fl,Rh@nl)
def nails_pose(off,pole,flex,roll,yaw,pitch,tilt,lean=2.0,aim=EYE_C):
    return [('w','Spine02',X,lean),('ik','R','Spine02',off,pole,0.0),('handf','R',aim,flex,roll)]+headlook(yaw,pitch)+[('w','Head',Z,tilt)]
def qbez(A,M,B,u):
    return np.array([slerp(slerp(A[k],M[k],u),slerp(M[k],B[k],u),u) for k in range(len(J))])
def arc_clip(segs,dur,settle=0.6):
    n=int((dur+settle)*FPS)+1; out=[]
    for f in range(n):
        t=min(f/FPS,dur); base=idleR[f%len(idleR)]
        for (t0,t1,P0,M,P1) in segs:
            if t0<=t<=t1: break
        u=ease((t-t0)/max(1e-6,t1-t0))
        A=pose(base,P0); B=pose(base,P1)
        out.append(qbez(A,pose(base,M),B,u) if M is not None else np.array([slerp(A[k],B[k],u) for k in range(len(J))]))
    out=springs(np.array(out))
    for f in range(1,len(out)):
        for k in range(len(J)):
            if np.dot(out[f,k],out[f-1,k])<0: out[f,k]=-out[f,k]
    return breath(out)
def nails_clip3(offA,pole,offM,rollB,yaw,pitch,tilt,flex=8.0,aim=EYE_C,rollM=-25.0):
    A=nails_pose(offA,pole,flex,0.0,yaw,pitch,tilt,aim=aim)
    A2=nails_pose((offA[0],offA[1]+0.004,offA[2]+0.003),pole,flex,-4.0,yaw*1.05,pitch+1.5,tilt*1.1,aim=aim)
    B=nails_pose((offA[0]+0.005,offA[1]+0.007,offA[2]-0.004),pole,flex+5.0,rollB,yaw*1.2,pitch*1.04,tilt*1.4,aim=aim)
    M=nails_pose(offM,pole,0.0,rollM,yaw*0.3,pitch*0.25,tilt*0.2,0.8,aim=aim)
    return arc_clip([(0.0,0.95,[],M,A),(0.95,1.75,A,None,A2),(1.75,2.35,A2,None,B),(2.35,2.85,B,None,A),(2.85,3.75,A,M,[])],3.75)
# the hand comes up in front of her right shoulder (outside the body's outline from the camera), the head
# turns and bows to it; arguments: wrist offset from the chest, elbow pole, arc control point, hand turn
# in the second look, head yaw / pitch / tilt
nails=nails_clip3((-0.089,0.035,0.137),(-0.3,-1.0,-0.1),(-0.11,-0.05,0.12),-22.0,-14.0,22.0,6.0)
clips['nails']=(nails,keep_T(nails))
glance=calm_gesture([(0,[]),(0.5,lk(-24,-3)),(1.4,lk(-24,-3)),(1.9,[('w','Head',Z,5.0)]),(2.5,[])],2.5)
clips['glance']=(glance,keep_T(glance))
idleR=_saved
# Root spin stored separately as a world yaw curve (applied by the writer to the Root's parent-space rotation)
spin=np.zeros(len(tw))
np.savez_compressed('/home/claude/anim/lia_clips.npz',joints=np.array([g.names[j] for j in J]),parents=np.array([J.index(g.parent[j]) if g.parent[j] in J else -1 for j in J]),
    bindT=np.array([BT[j] for j in J]),bindR=np.array([BR[j] for j in J]),ibm=g.ibm,twirl_spin=spin,
    **{f'{k}_R':v[0] for k,v in clips.items()},**{f'{k}_T':v[1] for k,v in clips.items()})
print({k:v[0].shape for k,v in clips.items()})
