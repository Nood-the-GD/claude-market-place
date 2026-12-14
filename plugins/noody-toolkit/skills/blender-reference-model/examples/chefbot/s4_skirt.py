# ---- SKIRT / APRON / POCKET / TAB / SIDE BOW ---- (needs bh.py)
K=dict(nf=1.6, yc=-0.025, yc_bot=-0.008, z_top=0.760, z_hem=0.531, dip=0.074, ap_dx=3.5,
       rx_top=0.205, ry_top=0.175, rx_bot=0.282, ry_bot=0.212,
       ap_A=52.0, ap_ztop=0.706, ap_zbot=0.476, ap_off=0.010, ap_t=0.012,
       pk_w=0.235, pk_z0=0.525, pk_z1=0.665, pk_x=0.008,
       bow_x=0.228, bow_y=-0.008, bow_z=0.691)
def sk_r(z):
    t=(K['z_top']-z)/(K['z_top']-K['z_hem']); t=max(0.0,min(1.2,t))
    return K['rx_top']+(K['rx_bot']-K['rx_top'])*t, K['ry_top']+(K['ry_bot']-K['ry_top'])*t
def sk_yc(z):
    t=(K['z_top']-z)/(K['z_top']-K['z_hem']); t=max(0.0,min(1.2,t))
    return K['yc']+(K['yc_bot']-K['yc'])*t
def _se(c,e): return math.copysign(abs(c)**e,c)
def sk_pt(theta,z,off=0.0):
    rx,ry=sk_r(z); c,s_=math.cos(theta),math.sin(theta)
    e=2.0/K['nf'] if s_<0 else 1.0   # pointier front half (superellipse), round back half
    return ((rx+off)*_se(c,e), sk_yc(z)+(ry+off)*_se(s_,e), z)
def front_y(x,z,off=0.0):
    rx,ry=sk_r(z); rx+=off; ry+=off; e=2.0/K['nf']
    c=min(0.999,(abs(x)/rx)**(1/e)); s_=math.sqrt(1-c*c)
    return sk_yc(z)-ry*s_**e
def hem_z(theta):
    s_=math.sin(theta); f=abs(s_)**(2.0/K['nf']) if s_<0 else 0.0; g=f; return K['z_hem']-K['dip']*g
# skirt: closed flared shell with caps
NU,NV=LOD['grid'].get('skirt',[48,8])
P=[]
for i in range(NU):
    th=2*math.pi*i/NU
    zb=hem_z(th)
    P.append([sk_pt(th,K['z_top']-(K['z_top']-zb)*j/(NV-1)) for j in range(NV)])
sk=grid_mesh('Skirt',P,NU,NV,closed_u=True,cap=[0,NV-1])
sk.data.materials.append(mat('red'))
bv=sk.modifiers.new('Bevel','BEVEL'); bv.width=0.015; bv.segments=4; bv.limit_method='ANGLE'; bv.angle_limit=math.radians(50)
# apron: curved panel on the front
NU2,NV2=LOD['grid'].get('apron',[21,8]); A=math.radians(K['ap_A'])
P=[]
for i in range(NU2):
    u=-1+2*i/(NU2-1); th=-math.pi/2+math.radians(K['ap_dx'])+u*A
    zb=K['ap_zbot']+0.072*u**2 + (hem_z(th)-hem_z(-math.pi/2))*0.0
    col=[]
    for j in range(NV2):
        z=K['ap_ztop']-(K['ap_ztop']-zb)*j/(NV2-1)
        col.append(sk_pt(th,z,K['ap_off']))
    P.append(col)
ap=grid_mesh('Apron',P,NU2,NV2)
ap.data.materials.append(mat('cream'))
so=ap.modifiers.new('Solidify','SOLIDIFY'); so.thickness=K['ap_t']; so.offset=1.0
bv=ap.modifiers.new('Bevel','BEVEL'); bv.width=0.006; bv.segments=3; bv.limit_method='ANGLE'
# pocket: smaller curved panel on the apron
NU3,NV3=LOD['grid'].get('pocket',[13,4])
P=[]
for i in range(NU3):
    u=-1+2*i/(NU3-1); x=K['pk_x']+u*K['pk_w']/2
    col=[]
    for j in range(NV3):
        z=K['pk_z1']-(K['pk_z1']-K['pk_z0'])*j/(NV3-1)
        col.append((x, front_y(x,z,K['ap_off']+K['ap_t']), z))
    P.append(col)
pk=grid_mesh('Pocket',P,NU3,NV3); pk.data.materials.append(mat('cream'))
so=pk.modifiers.new('Solidify','SOLIDIFY'); so.thickness=0.008; so.offset=1.0
bv=pk.modifiers.new('Bevel','BEVEL'); bv.width=0.004; bv.segments=2; bv.limit_method='ANGLE'
# strap tab (left, top of apron)
x_t=-0.13
rbox('ApronTab',(0.045,0.014,0.05),(x_t,front_y(x_t,0.728,0.012),0.728),'cream',bevel=0.006,seg=2,rot=(0,0,-math.degrees(math.atan((front_y(x_t+0.01,0.728)-front_y(x_t-0.01,0.728))/0.02))))
# side bow on +X hip
bx,by,bz=K['bow_x'],K['bow_y'],K['bow_z']
sph('BowSideKnot',(0.035,0.042,0.04),(bx+0.012,by,bz),'red')
sph('BowSideLoopF',(0.045,0.065,0.042),(bx+0.04,by-0.052,bz-0.007),'red',rot=(35,0,-12))
sph('BowSideLoopB',(0.045,0.065,0.042),(bx+0.04,by+0.06,bz-0.007),'red',rot=(-35,0,12))
rbox('BowSideTailF',(0.022,0.05,0.19),(bx+0.07,by-0.03,bz-0.11),'red',bevel=0.012,seg=3,rot=(-12,-22,0))
rbox('BowSideTailB',(0.022,0.05,0.19),(bx+0.085,by+0.03,bz-0.125),'red',bevel=0.012,seg=3,rot=(14,-28,0))
