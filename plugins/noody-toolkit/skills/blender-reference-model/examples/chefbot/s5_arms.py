# ---- ARMS (built on -X = character's right, mirrored) ---- (needs bh.py)
A=dict(y=0.027,z=0.939, up_x0=0.30,up_x1=0.445,up_r=0.060,
       fo_x0=0.440,fo_x1=0.602,fo_y=0.050,fo_d=0.260,fo_z=0.945,fo_h=0.215,fo_bev=0.05,
       bt_x0=0.507,bt_x1=0.596,bt_s=0.070,
       cu_x0=0.597,cu_x1=0.680,cu_r=0.106,
       pa_x0=0.672,pa_x1=0.790,pa_w=0.175,pa_h=0.140,pa_z=0.951,
       fi_x1=0.922,fi_len=0.150,fi_h=0.085,fi_w=0.044,fi_z=0.963,
       th_x1=0.812,th_len=0.120,th_h=0.060,th_w=0.060,th_z=0.897,th_y=-0.040)
def mx(ob): return mirror(ob)
mx(cyl('UpperArm',A['up_r'],A['up_x1']-A['up_x0'],(-(A['up_x0']+A['up_x1'])/2,A['y'],A['z']),'dark',rot=(0,90,0),bevel=0.0))
mx(rbox('Forearm',(A['fo_x1']-A['fo_x0'],A['fo_d'],A['fo_h']),(-(A['fo_x0']+A['fo_x1'])/2,A['fo_y'],A['fo_z']),'cream',bevel=A['fo_bev'],seg=5))
yf=A['fo_y']-A['fo_d']/2; zt=A['fo_z']+A['fo_h']/2; s_=A['bt_s']
mx(rbox('ForearmButton',(A['bt_x1']-A['bt_x0'],s_,s_),(-(A['bt_x0']+A['bt_x1'])/2,yf+s_/2-0.006,zt-s_/2+0.006),'yellow',bevel=0.016,seg=4))
mx(cyl('Cuff',A['cu_r'],A['cu_x1']-A['cu_x0'],(-(A['cu_x0']+A['cu_x1'])/2,A['y'],A['z']),'red',rot=(0,90,0),bevel=0.025,seg=4))
mx(rbox('Palm',(A['pa_x1']-A['pa_x0'],A['pa_w'],A['pa_h']),(-(A['pa_x0']+A['pa_x1'])/2,A['y'],A['pa_z']),'cream',bevel=0.04,seg=4))
ys=[-0.066,-0.022,0.022,0.066]
for i,dy in enumerate(ys):
    L=A['fi_len']-(0.012 if i in (0,3) else 0.0)
    mx(rbox(f'Finger{i}',(L,A['fi_w'],A['fi_h']),(-(A['fi_x1']-L/2)+(0.006 if i in (0,3) else 0.0),A['y']+dy,A['fi_z']),'cream',bevel=0.02,seg=4,rot=(0,0,dy*60)))
mx(rbox('Thumb',(A['th_len'],A['th_w'],A['th_h']),(-(A['th_x1']-A['th_len']/2),A['y']+A['th_y'],A['th_z']),'cream',bevel=0.027,seg=4,rot=(0,-15,-20)))
