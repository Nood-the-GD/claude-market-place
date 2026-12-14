# ---- NECK / TORSO(vest) / SHIRT FRONT / COLLAR / BOWTIE / TAG / BELT / SHOULDER PADS ---- (needs bh.py)
B=dict(neck_r=0.075,neck_z0=0.96,neck_z1=1.09,neck_y=-0.03,
       t_w=0.452,t_y0=-0.150,t_y1=0.160,t_z0=0.786,t_z1=1.00,t_bev=0.035,t_taper=0.95,
       sh_w=0.288,sh_y0=-0.205,sh_y1=-0.13,sh_z0=0.781,sh_z1=1.012,
       col_x=0.108,col_w=0.075,col_z1=1.048,
       tag_x=0.081,tag_z=0.868,tag_w=0.146,tag_h=0.066,
       bt_z=0.976,bt_y=-0.207,bt_wx=0.080,bt_ww=0.088,bt_wh=0.126,bt_k=0.052,
       belt_rx=0.176,belt_ry=0.155,belt_y=-0.029,belt_z0=0.760,belt_z1=0.792,
       pad_x=0.263,pad_z=0.951,pad_r=(0.086,0.105,0.102),dot_x=0.250,dot_z=0.959,dot_r=0.024)
cyl('Neck',B['neck_r'],B['neck_z1']-B['neck_z0'],(0,B['neck_y'],(B['neck_z0']+B['neck_z1'])/2),'dark',bevel=0.0)
rbox('Torso',(B['t_w'],B['t_y1']-B['t_y0'],B['t_z1']-B['t_z0']),(0,(B['t_y0']+B['t_y1'])/2,(B['t_z0']+B['t_z1'])/2),'red',bevel=B['t_bev'],seg=5,taper=(B['t_taper'],0.97))
rbox('ShirtFront',(B['sh_w'],B['sh_y1']-B['sh_y0'],B['sh_z1']-B['sh_z0']),(0,(B['sh_y0']+B['sh_y1'])/2,(B['sh_z0']+B['sh_z1'])/2),'cream',bevel=0.012,seg=3)
c=rbox('Collar',(B['col_w'],0.07,B['col_z1']-B['sh_z1']+0.03),(-B['col_x'],(B['sh_y0']+B['sh_y1'])/2+0.005,(B['col_z1']+B['sh_z1']-0.03)/2),'cream',bevel=0.018,seg=3); mirror(c)
rbox('TagRim',(B['tag_w'],0.010,B['tag_h']),(B['tag_x'],B['sh_y0']-0.004,B['tag_z']),'yellow',bevel=0.012,seg=3)
rbox('TagFace',(B['tag_w']-0.026,0.006,B['tag_h']-0.024),(B['tag_x'],B['sh_y0']-0.008,B['tag_z']),'cream',bevel=0.006,seg=2)
w=sph('BowWing',(B['bt_ww']/2,0.030,B['bt_wh']/2),(-B['bt_wx'],B['bt_y'],B['bt_z']),'red')
for v in w.data.vertices:
    t=max(0.0,(v.co.x)/(B['bt_ww']/2)); v.co.z*=1.0-0.45*t
mirror(w)
sph('BowKnot',(B['bt_k']/2,0.032,0.036),(0,B['bt_y']-0.004,B['bt_z']),'red')
cyl('Belt',B['belt_rx'],B['belt_z1']-B['belt_z0'],(0,B['belt_y'],(B['belt_z0']+B['belt_z1'])/2),'dark',ry=B['belt_ry'],bevel=0.006,seg=2)
p=sph('ShoulderPad',B['pad_r'],(-B['pad_x'],-0.01,B['pad_z']),'cream'); mirror(p)
d=cyl('PadDot',B['dot_r'],0.02,(-B['dot_x'],-0.01-B['pad_r'][1]+0.006,B['dot_z']),'yellow',rot=(90,0,0),bevel=0.006,seg=3); mirror(d)
