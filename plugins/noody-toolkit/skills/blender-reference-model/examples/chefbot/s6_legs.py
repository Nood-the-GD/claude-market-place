# ---- LEGS / ANKLE CUFFS / SHOES / SOLES (built on -X, mirrored) ---- (needs bh.py)
G=dict(leg_x=0.166,leg_y=-0.003,leg_r=0.082,leg_z0=0.36,leg_z1=0.64,
       cf_x=0.178,cf_y=-0.010,cf_rx=0.142,cf_ry=0.148,cf_z0=0.248,cf_z1=0.392,
       fp_x=0.190,fp_w=0.127,fp_z0=0.277,fp_z1=0.323,
       sp_y=0.047,sp_w=0.060,sp_z0=0.275,sp_z1=0.340,
       sh_x=0.192,sh_y=-0.031,sh_rx=0.172,sh_ry=0.200,sh_z0=0.140,sh_rz=0.118,
       so_x=0.185,so_y=-0.033,so_w=0.356,so_d=0.414,so_z0=0.073,so_z1=0.142)
def mx(ob): return mirror(ob)
mx(cyl('Leg',G['leg_r'],G['leg_z1']-G['leg_z0'],(-G['leg_x'],G['leg_y'],(G['leg_z0']+G['leg_z1'])/2),'dark',bevel=0.0))
mx(cyl('AnkleCuff',G['cf_rx'],G['cf_z1']-G['cf_z0'],(-G['cf_x'],G['cf_y'],(G['cf_z0']+G['cf_z1'])/2),'cream',ry=G['cf_ry'],bevel=0.03,seg=4))
# front patch (follows cuff front, thin)
yfr=G['cf_y']-G['cf_ry']*math.sqrt(max(0.0,1-((G['fp_x']-G['cf_x'])/G['cf_rx'])**2))
mx(rbox('CuffPatchF',(G['fp_w'],0.012,G['fp_z1']-G['fp_z0']),(-G['fp_x'],yfr+0.001,(G['fp_z0']+G['fp_z1'])/2),'yellow',bevel=0.008,seg=3))
mx(rbox('CuffPatchS',(0.012,G['sp_w'],G['sp_z1']-G['sp_z0']),(-(G['cf_x']+G['cf_rx']*math.sqrt(max(0.0,1-((G['sp_y']-G['cf_y'])/G['cf_ry'])**2)))-0.001,G['sp_y'],(G['sp_z0']+G['sp_z1'])/2),'yellow',bevel=0.008,seg=3))
mx(sph('Shoe',(G['sh_rx'],G['sh_ry'],G['sh_rz']),(-G['sh_x'],G['sh_y'],G['sh_z0']),'red',cut_below=0.0))

