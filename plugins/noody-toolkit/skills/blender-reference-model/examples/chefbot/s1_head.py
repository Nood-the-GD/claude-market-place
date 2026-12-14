# ---- HEAD / FACE / EARS ----  (needs bh.py exec'ed first)
HEAD=dict(w=0.652,d=0.698,h=0.508,y=-0.024,z=1.310,bev=0.10,c=1.7,dt=0.25,db=0.18,sb=0.04)
rhead('Head',(HEAD['w'],HEAD['d'],HEAD['h']),(0,HEAD['y'],HEAD['z']),'cream',bev=HEAD['bev'],seg=4,cuts=5,c=HEAD['c'],dome_t=HEAD['dt'],dome_b=HEAD['db'],sback=HEAD['sb'])
yf=HEAD['y']-HEAD['d']/2
def face_y(x,out=0.0):  # world Y of the face surface at world x
    return yf+HEAD['c']*x*x-out
# face screen plate following the curve
kill('FaceScreen')
fs=rhead('FaceScreen',(0.52,0.02,0.37),(0,0,0),'cream',bev=0.009,seg=3,c=0.0,cuts=5)
for v in fs.data.vertices: v.co.y=v.co.y+face_y(v.co.x,0.004)+0.009
fs.location=(0,0,1.300)
EYE=dict(x=0.136,z=1.292,rx=0.035,rz=0.0635)
e=sph('Eye',(EYE['rx'],0.014,EYE['rz']),(-EYE['x'],face_y(EYE['x'],0.006),EYE['z']),'black',rot=(0,0,math.degrees(math.atan(-2*HEAD['c']*EYE['x'])))); mirror(e)
kill('Smile')
cu=bpy.data.curves.new('Smile','CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.0068; cu.bevel_resolution=LOD['curve_res']; cu.use_fill_caps=True
sp_=cu.splines.new('POLY'); SM=dict(hw=0.053,z=1.209,k=11.5)
n_=LOD['curve_pts']-1; xs=[-SM['hw']+2*SM['hw']*i/n_ for i in range(n_+1)]
pts=[(x,face_y(x,0.009),SM['z']+SM['k']*x*x) for x in xs]
sp_.points.add(len(pts)-1)
for p,c in zip(sp_.points,pts): p.co=(*c,1)
ob=bpy.data.objects.new('Smile',cu); coll().objects.link(ob); ob.data.materials.append(mat('black'))
EAR=dict(R=0.1787,x0=0.30,x1=0.42,rc=0.110,xc0=0.39,xc1=0.455,y=0.02,z=1.30)
r=cyl('EarRing',EAR['R'],EAR['x1']-EAR['x0'],((EAR['x0']+EAR['x1'])/2,EAR['y'],EAR['z']),'red',rot=(0,90,0),bevel=0.045,seg=5); mirror(r)
c=cyl('EarCap',EAR['rc'],EAR['xc1']-EAR['xc0'],((EAR['xc1']+EAR['xc0'])/2,EAR['y'],EAR['z']),'yellow',rot=(0,90,0),bevel=0.025,seg=5); mirror(c)
