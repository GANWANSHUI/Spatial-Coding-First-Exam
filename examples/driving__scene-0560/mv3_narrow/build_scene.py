import bpy, math, random, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(31)
# Optical coordinates: x right, y down, z forward.
def mat(name,c,rough=.7,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; return m
def noise_mat(name,c1,c2,scale=20,rough=.8,bump=.02):
 m=mat(name,c1,rough); n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF'); tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3; ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.2; ramp.color_ramp.elements[0].color=(*c1,1); ramp.color_ramp.elements[1].position=.8; ramp.color_ramp.elements[1].color=(*c2,1); l.new(tex.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs[0],p.inputs['Base Color']); bn=n.new('ShaderNodeBump'); bn.inputs['Strength'].default_value=.3; bn.inputs['Distance'].default_value=bump; l.new(tex.outputs['Fac'],bn.inputs['Height']); l.new(bn.outputs[0],p.inputs['Normal']); return m
def mesh(name,v,f,m,s):
 me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(m); ob['semantic_id']=s; return ob
def box(name,loc,dim,m,s=15,bevel=0):
 x,y,z=loc; a,b,c=[q/2 for q in dim]; v=[(x+i*a,y+j*b,z+k*c) for i,j,k in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]; ob=mesh(name,v,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],m,s)
 if bevel: mod=ob.modifiers.new('soft edges','BEVEL'); mod.width=bevel; mod.segments=2; ob.modifiers.new('normals','WEIGHTED_NORMAL')
 return ob
def rod(name,a,b,r,m,s=15,n=10):
 a=Vector(a); b=Vector(b); d=(b-a).normalized(); u=d.cross(Vector((0,1,0)))
 if u.length<.01:u=d.cross(Vector((1,0,0)))
 u.normalize(); v=d.cross(u); verts=[]
 for p in [a,b]:
  for i in range(n): verts.append(tuple(p+r*(math.cos(i*2*math.pi/n)*u+math.sin(i*2*math.pi/n)*v)))
 return mesh(name,verts,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,s)
def ell(name,p,sc,m,s=16,sub=1):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=p); o=bpy.context.object; o.name=name; o.scale=sc; o.data.materials.append(m); o['semantic_id']=s; return o
def gy(z):return 1.65-.012*z
asphalt=noise_mat('charcoal asphalt',(.075,.081,.08),(.15,.155,.15),85,bump=.025)
concrete=noise_mat('warm gray sidewalk',(.35,.34,.30),(.53,.51,.45),18,bump=.012)
curb=mat('curb stone',(.45,.43,.38))
road=mesh('continuous intersection', [(-150,gy(-10),-10),(150,gy(-10),-10),(150,gy(240),240),(-150,gy(240),240)],[(0,1,2,3)],asphalt,11)
pave=noise_mat('crossing pavers',(.23,.245,.24),(.36,.37,.35),28,bump=.02)
p=pave.node_tree.nodes; l=pave.node_tree.links; bs=p.get('Principled BSDF'); tex=p.new('ShaderNodeTexBrick'); tex.inputs['Color1'].default_value=(.20,.215,.20,1); tex.inputs['Color2'].default_value=(.28,.29,.265,1); tex.inputs['Mortar'].default_value=(.19,.20,.19,1); tex.inputs['Scale'].default_value=2.6; tex.inputs['Mortar Size'].default_value=.007; tex.inputs['Brick Width'].default_value=.5; tex.inputs['Row Height'].default_value=.27; coord=p.new('ShaderNodeTexCoord'); sep=p.new('ShaderNodeSeparateXYZ'); comb=p.new('ShaderNodeCombineXYZ'); l.new(coord.outputs['Object'],sep.inputs[0]); l.new(sep.outputs['X'],comb.inputs['X']); l.new(sep.outputs['Z'],comb.inputs['Y']); l.new(comb.outputs[0],tex.inputs['Vector']); l.new(tex.outputs['Color'],bs.inputs['Base Color'])
mesh('broad stone pedestrian crossing',[(-40,gy(6.6)-.012,6.6),(40,gy(6.6)-.012,6.6),(40,gy(11.2)-.012,11.2),(-40,gy(11.2)-.012,11.2)],[(0,1,2,3)],pave,11)
for z in [6.5,11.3]:box('crosswalk edge',(0,gy(z)-.01,z),(80,.025,.13),asphalt,11)
box('left plaza',(-29,gy(30)-.10,65),(55,.22,76),concrete,13)
box('left curb',(-28,gy(27)-.09,27),(55,.24,.28),curb,13)
box('right pavement',(24,gy(45)-.1,77),(31,.22,97),concrete,13)
box('right curb',(8.4,gy(65)-.03,77),(.25,.22,97),curb,13)
soil=noise_mat('plant bed',(.10,.12,.075),(.19,.20,.12),10)
box('park soil',(-23,gy(34)-.24,62),(40,.18,66),soil,14)
# Building on the right, long masonry facade receding down the street.
wall=noise_mat('warm gray beige limestone',(.39,.375,.33),(.51,.49,.435),5,bump=.018)
trim=mat('light limestone moldings',(.57,.55,.48)); frame=mat('window mullions',(.30,.315,.30),.6,.2)
glass=[noise_mat('window gray sky '+str(i),(.19+i*.014,.235+i*.017,.25+i*.02),(.38+i*.012,.43+i*.012,.45+i*.014),2,.3,.001) for i in range(4)]
lowglass=mat('dark ground floor glass',(.065,.09,.09),.3,.3)
box('large hotel building',(26,-15,69),(22,33,88),wall)
# west elevation x=15; front near z=25
for y in [-.3,-4.6,-10.0,-13.1,-16.3,-19.5,-22.7,-25.9,-29.1]:
 box('continuous cornice',(14.91,y,69),(.22,.18,88),trim)
for z in [27+i*3.9 for i in range(22)]:
 for row in range(10):
  if row==0: y=-1.75; h=2.65; w=3.25; gm=lowglass
  elif row==1:y=-7.05;h=5.25;w=3.14;gm=glass[1]
  else:y=-11.5-(row-2)*3.2;h=2.1;w=2.35;gm=glass[(row+int(z))%4]
  box('facade recessed window',(14.875,y,z),(.035,h,w),gm)
  for zz in [z-w/2,z+w/2]:box('window jamb',(14.83,y,zz),(.09,h+.12,.075),frame)
  if row==1:
   box('large window center mullion',(14.82,y,z),(.10,h,.055),frame)
   box('large window transom',(14.81,y+.7,z),(.10,.06,w),frame)
for z in [25.2,40.5,64.0,87.5,111]:box('stone pilaster',(14.65,-6.0,z),(.46,14,.6),trim)
for x in [17.0,20.9,24.8,28.7,32.6,36.5]:
 for j in range(9):
  y=-1.8-j*3.6
  box('front windows',(x,y,24.94),(3.25,2.9,.035),glass[j%4] if j else lowglass)
  box('front vertical frame',(x-1.62,y,24.85),(.13,3.6,.14),trim)
for y in [-.1,-3.7,-7.3,-10.9,-14.5,-18.1,-21.7,-25.3,-28.9]:box('front horizontal band',(26,y,24.8),(22,.35,.35),trim)
box('ground floor shade awning',(14.1,-2.25,52),(2.0,.18,48),mat('awning',(.10,.115,.10)))
# Distant town blocks.
for x,z,w,h,d in [(10,135,8,9,15),(14,155,13,13,20),(3,200,10,5,15),(-5,210,13,6,15)]:
 box('distant masonry',(x,gy(z)-h/2,z),(w,h,d),wall)
 for xx in range(4):
  for yy in range(int(h/2.8)):
   box('distant window',(x-w/2+1+xx*w/4,gy(z)-1.8-yy*2.8,z-d/2-.03),(1.1,1.7,.06),glass[0])
# Trees: branching trunks and many individually shaded, irregular leaf clumps.
bark=noise_mat('gray brown trunks',(.17,.16,.12),(.34,.32,.24),7,bump=.04)
leaves=[mat('foliage '+str(i),c) for i,c in enumerate([(.20,.23,.12),(.27,.29,.16),(.34,.35,.20),(.39,.39,.24),(.23,.26,.16),(.32,.33,.22),(.43,.42,.28)])]
# Batch leaf geometry into meshes to keep rebuilds efficient.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1); proto=bpy.context.object; tv=[v.co.copy() for v in proto.data.vertices]; tf=[list(f.vertices) for f in proto.data.polygons]; bpy.data.objects.remove(proto,do_unlink=True)
leafverts=[[] for _ in leaves]; leaffaces=[[] for _ in leaves]
def leaf(p,sc,idx):
 vv=leafverts[idx]; ff=leaffaces[idx]; off=len(vv)
 for v in tv:vv.append((p[0]+v.x*sc[0],p[1]+v.y*sc[1],p[2]+v.z*sc[2]))
 ff.extend([tuple(off+j for j in f) for f in tf])
def tree(x,z,h,r,seed):
 rr=random.Random(seed); base=gy(z)-.2; top=base-h; rod('tree trunk',(x,base,z),(x+.10,top+h*.42,z+.1),.14 if z<50 else .10,bark,16)
 for j in range(11):
  ang=rr.random()*math.tau; rad=r*rr.uniform(.2,.75); endpoint=(x+math.cos(ang)*rad,top+rr.uniform(.22,.62)*h,z+math.sin(ang)*rad)
  rod('forked tree limb',(x,base-h*rr.uniform(.22,.52),z),endpoint,.05,bark,16,7)
 for j in range(2600 if z<45 else 1100):
  az=rr.random()*math.tau; ct=rr.uniform(-1,1); rad=rr.random()**(1/3); sx=math.sqrt(1-ct*ct); px=x+r*rad*sx*math.cos(az); py=top+h*.36+rad*ct*h*.38; pz=z+r*.8*rad*sx*math.sin(az)
  size=rr.uniform(.08,.23)*(1 if z<65 else .85); leaf((px,py,pz),(size*rr.uniform(.7,1.7),size*rr.uniform(.7,1.3),size),rr.randrange(len(leaves)))
for i,(x,z,h,r) in enumerate([(-17,29,11.2,3.2),(-11.5,30,10.0,3.8),(-5.8,33,10.4,3.8),(-3.4,41,9.3,2.7),(-3.3,49,10,3),(-3.0,58,10.3,2.6),(-2.7,69,10,2.6),(-2,81,9.5,2.4),(-22,34,11,3.5),(-16,40,10,3.6),(-10,44,10,3.6),(-7,52,9,3),(-19,52,11,4),(12.3,39,10.1,3.1),(12,58,8,2.5),(12,76,8.0,2.3),(21,28,8,2.5)]):tree(x,z,h,r,100+i)
for j in range(18):
 tree(-32+j*1.65,48+(j%3)*7,6.5,2.8,410+j)
for i in range(750):
 x=random.uniform(-29,-2); z=random.uniform(28.4,32); y=gy(z)-random.uniform(.15,.7); leaf((x,y,z),(.25,.25,.25),random.randrange(len(leaves)))
for i,m in enumerate(leaves):mesh('clusters of leaves',leafverts[i],leaffaces[i],m,16)
# Street furniture.
dark=mat('dark painted metal',(.055,.065,.058),.5,.45); polemat=mat('ochre signal poles',(.51,.42,.18),.55,.35); white=mat('pale street lamp',(.63,.65,.61),.5,.35)
red=mat('red brake lenses',(.6,.045,.016),.22); amber=mat('amber lamp',(.95,.48,.10),.3)
def glow(m,c,p=1): bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Emission Color'].default_value=(*c,1); bs.inputs['Emission Strength'].default_value=p
lamp=mat('lit lamps',(1,.78,.42));glow(lamp,(1,.65,.29),2);glow(red,(.9,.025,.005),.6)
for x,z in [(-6.2,33),(-2.8,40)]:
 g=gy(z); rod('traffic signal post',(x,g,z),(x,g-3.6,z),.075,polemat); box('pole base',(x,g-.1,z),(.3,.2,.3),polemat)
 box('traffic light casing',(x+.22,g-3.2,z),(.34,.85,.25),polemat)
 for j in range(3):
  rod('signal lens',(x+.22,g-3.46+j*.25,z-.15),(x+.22,g-3.46+j*.25,z-.19),.095,lamp if j==1 else dark,15,12)
 ell('post globe',(x-.08,g-3.73,z),(.14,.14,.14),lamp,15,2)
# Tall white streetlight on right
x=12;z=47;g=gy(z)
rod('streetlamp mast',(x,g,z),(x-.14,g-9.5,z),.065,white)
rod('streetlamp arm',(x-.14,g-9.5,z),(x-.7,g-9.55,z),.055,white)
box('streetlamp fixture',(x-.75,g-9.48,z),(.45,.13,.23),white)
box('streetlamp plinth',(x,g-.18,z),(.45,.38,.45),white)
box('crossing pushbutton',(x-.1,g-2.3,z-.1),(.2,.4,.16),polemat)
box('pedestrian signal',(x+.18,g-4.5,z),(.28,.65,.25),dark)
box('pedestrian signal glowing bar',(x+.18,g-4.72,z-.135),(.20,.07,.025),red)
# upper-left overhead signal arm
rod('overhead traffic support',(-13,-4,20),(-13,gy(20),20),.13,dark)
rod('signal crossbar',(-16,-4.7,20),(-10.9,-3.7,20),.12,dark)
for x,y in [(-12.7,-3.65),(-11.2,-3.2)]:
 box('hanging traffic signal',(x,y,20),(.43,1.12,.37),dark,.0 if False else 15)
 for yy in [-.34,0,.34]:rod('traffic lamp hood',(x,y+yy,19.81),(x,y+yy,19.61),.18,dark,15,12)
# Vehicles
paint= noise_mat('black metallic car paint',(.014,.023,.022),(.045,.061,.055),5,.25,.001)
carwindow=noise_mat('dark reflected vehicle glass',(.018,.031,.030),(.09,.12,.115),3,.18,.001)
rubber=mat('tire rubber',(.012,.015,.014),.88); alloy=mat('silver wheel metal',(.30,.33,.33),.3,.75); chrome=mat('chrome trim',(.34,.37,.36),.24,.8); plate=mat('number plate',(.38,.43,.43),.6); clear=mat('headlamp',(.65,.69,.62),.2)
def panel(name,verts,m):return mesh(name,verts,[tuple(range(len(verts)))],m,4)
def wheel(x,z,g,r=.36):
 rod('tire',(x-.14,g-r,z),(x+.14,g-r,z),r,rubber,4,24)
 for side in [-1,1]:
  xx=x+side*.145; rod('wheel rim',(xx,g-r,z),(xx+side*.012,g-r,z),r*.72,alloy,4,20); rod('wheel dark inset',(xx+side*.014,g-r,z),(xx+side*.018,g-r,z),r*.59,dark,4,20)
  for a in range(5):
   ang=math.tau*a/5; rod('wheel spoke',(xx+side*.025,g-r,z),(xx+side*.025,g-r+math.sin(ang)*r*.62,z+math.cos(ang)*r*.62),.025,alloy,4,6)
  rod('hub',(xx+side*.025,g-r,z),(xx+side*.04,g-r,z),.08,alloy,4,12)
def car(name,x,z,L=4.8,W=1.95,H=1.85,suv=False,bodymat=paint):
 g=gy(z); rear=z-L/2; front=z+L/2; bot=g-.36; hood=g-1.05; roof=g-H
 box(name+' main body',(x,(bot+hood)/2,z),(W,bot-hood,L),bodymat,4,.12)
 # Cabin with shaped roof and windshield
 rz=rear+.13; fz=front-(1.0 if suv else 1.35); topfront=fz-(.13 if suv else .45); rw=W*.48; tw=W*.43
 v=[(x-rw,hood,rz),(x+rw,hood,rz),(x+rw,hood,fz),(x-rw,hood,fz),(x-tw,roof,rz+.12),(x+tw,roof,rz+.12),(x+tw,roof,topfront),(x-tw,roof,topfront)]
 o=mesh(name+' cabin',v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],bodymat,4); be=o.modifiers.new('rounded cabin','BEVEL');be.width=.08;be.segments=3;o.modifiers.new('smooth normals','WEIGHTED_NORMAL')
 # rear window
 panel('rear dark glass',[(x-tw+.10,roof+.14,rz+.087),(x+tw-.10,roof+.14,rz+.087),(x+rw-.13,hood-.10,rz-.015),(x-rw+.13,hood-.10,rz-.015)],carwindow)
 # windshield forward
 panel('front windshield',[(x-tw+.08,roof+.12,topfront+.025),(x+tw-.08,roof+.12,topfront+.025),(x+rw-.12,hood-.08,fz+.02),(x-rw+.12,hood-.08,fz+.02)],carwindow)
 for sign in [-1,1]:
  zz=[rz+.20,rz+(topfront-rz)*.46,topfront-.08]
  for j in range(2):
   za=zz[j]+.04;zb=zz[j+1]-.06
   panel('side tinted window',[(x+sign*(tw+.015),roof+.13,za),(x+sign*(tw+.015),roof+.13,zb),(x+sign*(rw+.016),hood-.09,zb+.11),(x+sign*(rw+.016),hood-.09,za)],carwindow)
  box('window belt chrome',(x+sign*(rw+.023),hood+.04,(rz+fz)/2),(.035,.035,fz-rz),chrome,4)
  for zz1 in [rz+.8,fz-.35]:
   box('door handle',(x+sign*(W/2+.025),hood+.18,zz1),(.05,.055,.22),chrome,4,.02)
   box('door panel seam',(x+sign*(W/2+.008),(hood+bot)/2,zz1-.42),(.012,bot-hood-.06,.018),dark,4)
  box('side mirror',(x+sign*(W/2+.14),hood-.10,fz-.10),(.3,.22,.34),bodymat,4,.07)
  box('lower side trim',(x+sign*(W/2+.015),bot-.06,z),(.07,.10,L-.3),dark,4)
  for wz in [rear+.82,front-.80]:wheel(x+sign*(W/2-.02),wz,g,.39 if suv else .36)
 # bumpers and rear details
 box('rear bumper',(x,bot-.03,rear-.035),(W+.03,.23,.18),bodymat,4,.06)
 box('rear license recess',(x,hood+.27,rear-.065),(.63,.29,.035),dark,4,.03)
 box('rear license plate',(x,hood+.27,rear-.09),(.48,.19,.02),plate,4,.02)
 for sign in [-1,1]:
  box('rear red taillight',(x+sign*(W/2-.14),hood+.10,rear-.08),(.23,.48 if not suv else .23,.10),red,4,.04)
  box('taillight pale strip',(x+sign*(W/2-.14),hood+.24,rear-.138),(.20,.08,.012),clear,4)
 box('upper brake light',(x,roof+.06,rz-.005),(.42,.035,.025),red,4)
 box('rear badge',(x,hood-.02,rear-.11),(.13,.06,.012),chrome,4)
 box('hood',(x,hood+.03,(fz+front)/2),(W-.08,.13,front-fz),bodymat,4,.07)
 for sx in [-1,1]:box('front lamp',(x+sx*(W*.34),hood+.20,front+.015),(.40,.2,.05),clear,4,.04)
 if suv:
  for sx in [-1,1]:box('roof rack rail',(x+sx*(W*.39),roof-.17,(rz+topfront)/2),(.10,.11,topfront-rz+.2),dark,4)
  for zz1 in [rz+.25,rz+.9,topfront-.1]:box('roof rack crossbar',(x,roof-.13,zz1),(W-.1,.10,.10),chrome,4)
 else:
  for sx in [-1,1]:box('roof rails',(x+sx*(W*.37),roof-.09,(rz+topfront)/2),(.06,.08,topfront-rz-.1),dark,4,.025)
car('left black box SUV',-4.42,7.05,L=5.7,W=1.94,H=2.17,suv=True)
car('right dark minivan',4.25,9.7,L=4.85,W=2.03,H=1.80)
# parked cars along the far street
silver=mat('parked silver cars',(.47,.48,.44),.32,.25); offwhite=mat('parked white cars',(.62,.63,.58),.4,.15)
for i,(x,z) in enumerate([(5.4,46),(5.5,53),(5.6,60),(9.8,52),(9.8,64),(1.3,78),(4.6,89)]):car('distant parked car',x,z,L=4.4,W=1.8,H=1.5,bodymat=silver if i%2==0 else offwhite)
# pedestrian crossing at far curb
cloth=mat('pedestrian gray jacket',(.24,.26,.25)); pants=mat('blue gray pants',(.21,.26,.29)); skin=mat('skin',(.43,.32,.23)); x=2.65;z=49;g=gy(z)
ell('person head',(x,g-1.60,z),(.115,.14,.115),skin,7,2)
box('pedestrian torso',(x,g-1.17,z),(.34,.61,.22),cloth,7,.07)
rod('pedestrian left leg',(x-.10,g-.88,z),(x-.24,g-.06,z-.05),.078,pants,7)
rod('pedestrian right leg',(x+.09,g-.88,z),(x+.34,g-.08,z+.15),.075,pants,7)
rod('left arm',(x-.2,g-1.40,z),(x-.31,g-.91,z-.08),.065,cloth,7)
rod('right arm',(x+.19,g-1.4,z),(x+.28,g-.94,z+.04),.065,cloth,7)
# Gentle street roll encoded in all world geometry, with calibration unchanged.
from mathutils import Matrix
bpy.context.view_layer.update()
roll=Matrix.Rotation(math.radians(-1.6),4,'Z')
for ob in list(bpy.context.scene.objects):
 if ob.type=='MESH': ob.matrix_world=roll @ ob.matrix_world
# sky and lighting
world=bpy.data.worlds.new('pale blue daylight'); bpy.context.scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.63,.72,.82,1); world.node_tree.nodes['Background'].inputs[1].default_value=.65
ld=bpy.data.lights.new('sun','SUN');lo=bpy.data.objects.new('sun',ld);bpy.context.collection.objects.link(lo);ld.energy=2.5;ld.angle=math.radians(4);lo.rotation_euler=Vector((.4,.9,.4)).to_track_quat('-Z','Y').to_euler()
nodes=world.node_tree.nodes; links=world.node_tree.links
ambient=nodes.get('Background'); sky=nodes.new('ShaderNodeBackground'); sky.inputs[0].default_value=(.69,.79,.92,1); sky.inputs[1].default_value=.95
lp=nodes.new('ShaderNodeLightPath'); mix=nodes.new('ShaderNodeMixShader'); links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]); links.new(ambient.outputs[0],mix.inputs[1]); links.new(sky.outputs[0],mix.inputs[2]); links.new(mix.outputs[0],nodes.get('World Output').inputs['Surface'])
# broad sky fill
ld=bpy.data.lights.new('sky fill','AREA');lo=bpy.data.objects.new('sky fill',ld);bpy.context.collection.objects.link(lo);lo.location=(0,-14,18);ld.energy=1100;ld.shape='DISK';ld.size=30;lo.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
