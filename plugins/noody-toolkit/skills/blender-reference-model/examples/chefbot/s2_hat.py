# ---- CHEF HAT ---- (needs bh.py)
HAT=dict(yc=0.018, rx=0.199, ry=0.208, zb0=1.585, zb_s=-0.135, zt0=1.637, zt_s=-0.14,
         ring_x=0.200,ring_y=0.123,lobe_r=0.14,lobe_rz=0.135,lobe_z=1.80,puff_x=-0.002,puff_y=0.05,top_z=1.868,top_r=0.14,top_rz=0.135)
kill('Hat',prefix=True)
piv=bpy.data.objects.new('Hat',None); coll().objects.link(piv); piv.location=(0,0,0)
def hp(ob): ob.parent=piv; return ob
# wedge band: elliptic cylinder whose bottom/top follow planes sloping front-to-back
b=cyl('HatBand',HAT['rx'],1.0,(0,0,0),'red',bevel=0.0,ry=HAT['ry'])
for v in b.data.vertices:
    y=v.co.y+HAT['yc']
    v.co.y=y
    v.co.z = (HAT['zt0']+HAT['zt_s']*(y-HAT['yc'])) if v.co.z>0 else (HAT['zb0']+HAT['zb_s']*(y-HAT['yc']))
bm_=b.modifiers.new('Bevel','BEVEL'); bm_.width=0.018; bm_.segments=4; bm_.limit_method='ANGLE'; bm_.harden_normals=True
hp(b)
px,py=HAT['puff_x'],HAT['puff_y']
hp(sph('HatCore',(0.25,0.20,0.13),(px,py,1.76),'cream'))
for i,ang in enumerate([30,90,150,210,270,330]):
    a=math.radians(ang)
    hp(sph(f'HatLobe{i}',(HAT['lobe_r'],HAT['lobe_r'],HAT['lobe_rz']),(px+HAT['ring_x']*math.cos(a),py+HAT['ring_y']*math.sin(a),HAT['lobe_z']),'cream'))
hp(sph('HatTop',(HAT['top_r'],HAT['top_r'],HAT['top_rz']),(px,py,HAT['top_z']),'cream'))
