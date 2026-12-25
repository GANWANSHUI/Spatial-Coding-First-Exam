import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(21)
# all coordinates are in the optical frame
G=1.65
def mat(n,c,rough=.75,metal=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
asphalt=mat('weathered charcoal asphalt',(.105,.115,.118)); concrete=mat('warm pavement',(.34,.335,.30));stone=mat('limestone facade',(.43,.415,.36));trim=mat('stone ledges',(.34,.34,.30));glass=mat('blue grey reflective window',(.30,.38,.42),.25,.35); dark=mat('shadowed storefront',(.065,.088,.085),.27,.2);black=mat('black paint',(.018,.025,.025),.25,.55); vanpaint=mat('dark olive grey paint',(.065,.079,.073),.28,.5); rubber=mat('tires',(.015,.018,.019));chrome=mat('silver metal',(.38,.42,.42),.24,.75); red=mat('red tail lamp',(.64,.055,.025),.26); amber=mat('amber lamps',(.88,.39,.08));white=mat('ivory',(.73,.74,.70));trunkmat=mat('bark',(.26,.245,.19)); yellow=mat('traffic signal ochre',(.52,.38,.12)); leaves=[mat('leaf%d'%i,c) for i,c in enumerate([(.25,.27,.16),(.34,.34,.20),(.40,.40,.27),(.29,.31,.19),(.46,.44,.29),(.17,.21,.13)])]
# asphalt grain
for m,scale in [(asphalt,85),(concrete,60),(stone,15)]:
 nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2;b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.22;b.inputs['Distance'].default_value=.025;nt.links.new(n.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
def mesh(n,v,f,m,s):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);o.data.materials.append(m);o['semantic_id']=s;return o
def box(n,loc,dim,m,s=15,bev=0):
 x,y,z=loc;a,b,c=[v/2 for v in dim];v=[(x+u*a,y+w*b,z+t*c) for u,w,t in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]];o=mesh(n,v,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],m,s)
 if bev: mod=o.modifiers.new('rounded edges','BEVEL');mod.width=bev;mod.segments=2;o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def cyl(n,a,b,r,m,s=15,verts=10):
 d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);o['semantic_id']=s;return o
def ground_y(z):return G-.014*z
# sloping plane
mesh('road', [(-150,ground_y(-10),-10),(150,ground_y(-10),-10),(150,ground_y(240),240),(-150,ground_y(240),240)],[(0,1,2,3)],asphalt,11)
# paved near crossing
mesh('paved crossing',[(-30,ground_y(6.6)-.012,6.6),(30,ground_y(6.6)-.012,6.6),(30,ground_y(11.5)-.012,11.5),(-30,ground_y(11.5)-.012,11.5)],[(0,1,2,3)],concrete,11)
# subtle block paving joint mesh
verts=[];faces=[]
for z in [6.6+i*.30 for i in range(17)]:
 for x in [ -18+i*.34 for i in range(108)]:
  x+=.17*(int((z-5.7)/.30)%2);y=ground_y(z)-.016;k=len(verts);verts.extend([(x,y,z),(x+.003,y,z),(x+.003,ground_y(z+.30)-.016,z+.30),(x,ground_y(z+.30)-.016,z+.30)]);faces.append((k,k+1,k+2,k+3))
for z in [6.6+i*.30 for i in range(17)]:
 k=len(verts);verts.extend([(-20,ground_y(z)-.016,z),(20,ground_y(z)-.016,z),(20,ground_y(z)-.016,z+.003),(-20,ground_y(z)-.016,z+.003)]);faces.append((k,k+1,k+2,k+3))
mesh('paver seams',verts,faces,trim,11)
# opposite sidewalks / park
box('left sidewalk',(-22,ground_y(33)-.10,34),(53,.20,3.6),concrete,13)
box('right sidewalk',(22,ground_y(33)-.10,34),(26,.20,3.6),concrete,13)
box('park soil',(-24,.93,63),(48,.2,55),mat('soil',(.20,.22,.15)),14)
box('side street walk',(11,.58,78),(3,.2,87),concrete,13)
box('park edge',(-3,.65,83),(2.5,.2,95),concrete,13)
# distant street marking
for z in range(45,150,12):box('lane dash',(3,ground_y(z)-.02,z),(.12,.015,4),white,11)
# main long building with street-facing side
box('main hotel',(28,-21,70),(27,44,98),stone)
# facade on x=14.4, repeats receding
for z in range(24,119,5):
 for row in range(11):
  y=-2.8-row*3.5
  if row<2:
   box('tall retail glazing',(14.45,y,z),( .035,3.0,3.7),dark if row==0 else glass)
  else:box('hotel window',(14.45,y,z),(.045,2.45,2.85),glass)
 for y in [-.0,-7.0,-14.0,-21,-28,-35,-42]:box('floor stringcourse',(14.34,y,z),(.20,.13,5),trim)
 box('facade pier',(14.25,-4,z+2.2),(.36,9,.38),stone)
box('ground floor canopy',(13.95,-2.4,70),(1.3,.4,98),trim)
# front facade right edge
for x in range(16,43,4):
 for row in range(11):
  y=-2.7-row*3.5;box('front window',(x,y,20.96),(3.2,2.6,.05),glass)
for y in [-.5,-7,-14,-21,-28,-35,-42]:box('front floor band',(28,y,20.85),(27,.18,.24),trim)
# darker vertical corner feature
box('corner glazing',(14.25,-14,23),(.12,24,2),dark)
# background architecture
for x,z,w,h in [(8,170,8,9),(0,240,9,10),(15,145,18,20),(-8,170,7,8)]:
 box('distant building',(x,ground_y(z)-h/2,z),(w,h,8),stone)
 for yy in range(2,int(h),3):
  for xx in range(int(x-w/2)+1,int(x+w/2),2):box('distant window',(xx,ground_y(z)-yy,z-4.03),(1,1.5,.05),dark)
# efficient leaf clusters: irregular triangulated little ellipsoids
vv=[];ff=[];mi=[]
def blob(cx,cy,cz,r,idx):
 k=len(vv)
 for j in range(5):
  th=math.pi*(j+1)/6
  for i in range(7):
   a=2*math.pi*i/7;rr=r*random.uniform(.75,1.2);vv.append((cx+rr*math.sin(th)*math.cos(a),cy+rr*math.cos(th),cz+rr*math.sin(th)*math.sin(a)))
 for j in range(4):
  for i in range(7):ff.append((k+j*7+i,k+j*7+(i+1)%7,k+(j+1)*7+(i+1)%7,k+(j+1)*7+i));mi.append(idx)
 ff.extend([tuple(k+i for i in range(6,-1,-1)),tuple(k+28+i for i in range(7))]);mi.extend([idx,idx])
def tree(x,z,h=11,r=3.7):
 h*=.88
 gy=ground_y(z)-.15;cyl('tree trunk',(x,gy,z),(x+.15,gy-h*.72,z),.16,trunkmat,16)
 for q in range(7):
  a=random.uniform(0,6.28);dx=math.cos(a)*r*.7;dz=math.sin(a)*r*.7;cyl('branch',(x,gy-h*.43,z),(x+dx,gy-h*.8,z+dz),.07,trunkmat,16)
 for q in range(3200):
  dx=random.uniform(-r,r);dy=random.uniform(-r*1.02,r*1.02);dz=random.uniform(-r,r)
  if (dx/r)**2+(dy/(r*1.02))**2+(dz/r)**2<1:blob(x+dx,gy-h+r*.91+dy,z+dz,random.uniform(.16,.31),random.randrange(6))
for x,z,h,r in [(-20,34,14,4.6),(-13,34,12.5,4.5),(-6.3,35,12,4.4),(-25,40,14,5),(-17,45,13,4),(-9,45,12,4),(-5,49,12,3.3),(-4,58,11,3),(-3,68,11,3),(-4,82,12,3),(11.8,32,9,2.4),(13,39,11,2.7),(12,56,8,2.6),(11,78,8,2.5)]:tree(x,z,h,r)
for q in range(550):
 x=random.uniform(-28,-3);z=random.uniform(33,38);blob(x,ground_y(z)-random.uniform(.2,.65),z,random.uniform(.15,.4),random.randrange(6))
for q in range(1800):
 x=random.uniform(-35,-4);z=random.uniform(40,54);blob(x,ground_y(z)-random.uniform(.3,2.1),z,random.uniform(.22,.55),5 if random.random()<.7 else 0)
o=mesh('all foliage',vv,ff,leaves[0],16)
for m in leaves[1:]:o.data.materials.append(m)
for p,i in zip(o.data.polygons,mi):p.material_index=i
# traffic lights and poles
for x,z in [(-6.4,32),(-2.7,34),(-19,33)]:
 gy=ground_y(z);cyl('signal pole',(x,gy,z),(x,gy-3.9,z),.065,yellow);box('pole base',(x,gy-.1,z),(.3,.25,.3),concrete)
 box('signal housing',(x+.18,gy-3.7,z),(.30,1.03,.25),yellow,15,.06)
 for j in range(3):cyl('traffic lens',(x+.18,gy-4.03+j*.30,z-.13),(x+.18,gy-4.03+j*.30,z-.17),.095,amber if j==0 else dark,15,16)
# left overhead arm
cyl('overhead arm',(-12,-3.4,14),(-6.4,-2.9,14),.10,trim)
for x in [-9.1,-7.6]:
 box('hanging light',(x,-2.40,14),(.43,1.05,.30),black,15,.05)
 for y in [-2.73,-2.42,-2.11]:cyl('signal hood',(x,y,13.8),(x,y,13.61),.15,black)
# tall streetlamp right
cyl('streetlamp',(10.5,ground_y(32),32),(10.4,-5.65,32),.075,white)
cyl('lamp arm',(10.4,-5.65,32),(10,-5.85,32),.06,white);box('lamp head',(9.9,-5.83,32),(.38,.12,.25),white)
# cars: layered body geometry, windows, wheels
def car(name,x,z,L=4.5,W=1.9,H=1.8,paint=vanpaint,suv=False):
 gy=ground_y(z)
 box(name+' lower',(x,gy-.66,z),(W,.79,L),paint,4,.13)
 # upper tapered cabin ring
 front=z+L/2;rear=z-L/2
 bot=gy-.95;top=gy-H;cb=rear+.15;cf=front-1.0
 verts=[(x-W*.48,bot,cb),(x+W*.48,bot,cb),(x+W*.48,bot,cf+.4),(x-W*.48,bot,cf+.4),(x-W*.43,top,cb+.16),(x+W*.43,top,cb+.16),(x+W*.43,top,cf-.13),(x-W*.43,top,cf-.13)]
 mesh(name+' cabin',verts,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],paint,4)
 # back glass
 mesh(name+' rear glass',[(x-W*.39,bot-.13,cb-.012),(x+W*.39,bot-.13,cb-.012),(x+W*.38,top+.13,cb+.12),(x-W*.38,top+.13,cb+.12)],[(0,1,2,3)],dark,4)
 # windscreen
 mesh(name+' windscreen',[(x-W*.4,bot-.1,cf+.35),(x+W*.4,bot-.1,cf+.35),(x+W*.38,top+.10,cf-.12),(x-W*.38,top+.10,cf-.12)],[(0,1,2,3)],dark,4)
 for side in [-1,1]:
  for a,b in [(cb+.26,cb+1.27),(cb+1.38,cf-.1)]:
   mesh(name+' side window',[(x+side*W*.484,bot-.11,a),(x+side*W*.484,bot-.11,b+.15),(x+side*W*.436,top+.12,b-.08),(x+side*W*.436,top+.12,a+.08)],[(0,1,2,3)],dark,4)
  for zz in [rear+.78,front-.82]:
   cyl('tire',(x+side*(W/2-.08),gy-.39,zz),(x+side*(W/2+.13),gy-.39,zz),.39,rubber,4,24)
   cyl('alloy wheel',(x+side*(W/2+.135),gy-.39,zz),(x+side*(W/2+.15),gy-.39,zz),.28,chrome,4,16)
   cyl('hub',(x+side*(W/2+.152),gy-.39,zz),(x+side*(W/2+.16),gy-.39,zz),.10,trim,4)
   for j in range(5):
    a=j*math.pi*2/5;cyl('wheel spokes',(x+side*(W/2+.167),gy-.39,zz),(x+side*(W/2+.167),gy-.39+.25*math.cos(a),zz+.25*math.sin(a)),.033,chrome,4,6)
  box('side mirror',(x+side*(W/2+.13),gy-1.14,cf),(.25,.18,.30),paint,4,.06)
  box('body molding',(x+side*(W/2+.015),gy-.75,z),(.035,.05,L-.3),chrome if suv else paint,4)
  for zz in [cb+1.15,cf-.2]:box('door handle',(x+side*(W/2+.025),gy-1.0,zz),(.035,.045,.18),chrome,4)
  cyl('roof rail',(x+side*.65,top-.09,cb+.3),(x+side*.65,top-.09,cf-.15),.045,trim,4)
  box('tail light',(x+side*(W*.42),gy-.95,rear-.035),(.24,.54,.065),red,4,.04)
  box('tail amber',(x+side*(W*.42),gy-1.06,rear-.078),(.21,.17,.015),amber,4)
 box('rear bumper',(x,gy-.38,rear-.08),(W,.18,.18),paint,4,.05)
 box('license plate',(x,gy-.85,rear-.09),(.47,.19,.02),mat(name+' plate',(.35,.40,.39)),4)
 box('brake strip',(x,top+.08,rear+.1),(.48,.045,.03),red,4)
 if suv:
  for zz in [rear+.2,z,front-1]:box('roof rack',(x,top-.17,zz),(W+.12,.10,.10),black,4)
  box('running board',(x+W/2+.08,gy-.23,z),(.2,.1,L-.6),chrome,4)
car('black G wagon',-3.95,5.6,4.65,1.93,2.04,black,True)
car('Kia minivan',4.05,9.55,4.85,1.94,1.91,vanpaint)
for x,z in [(8.5,48),(7.0,56),(6.6,63),(11.7,51),(3.4,90),(2,110)]:car('parked sedan',x,z,4.3,1.7,1.45,white)
# distant walker
x,z=2.0,34;gy=ground_y(z);shirt=mat('pedestrian coat',(.30,.33,.34));pants=mat('blue trousers',(.21,.24,.26));skin=mat('skin',(.52,.40,.30))
box('person torso',(x,gy-1.12,z),(.36,.55,.23),shirt,7,.07)
cyl('leg',(x-.10,gy-.83,z),(x-.19,gy-.04,z-.08),.075,pants,7)
cyl('leg',(x+.10,gy-.83,z),(x+.22,gy-.05,z+.13),.075,pants,7)
cyl('arm',(x-.22,gy-1.3,z),(x-.28,gy-.74,z),.055,shirt,7)
cyl('arm',(x+.22,gy-1.3,z),(x+.29,gy-.8,z),.055,shirt,7)
blob0=len(vv)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.13,location=(x,gy-1.58,z));o=bpy.context.object;o.data.materials.append(skin);o['semantic_id']=7
# encode the slight street roll in all world geometry
from mathutils import Matrix
roll=Matrix.Rotation(-.027,4,'Z')
for ob in list(bpy.context.scene.objects):
 if ob.type=='MESH': ob.matrix_world=roll @ ob.matrix_world
# daylight
world=bpy.data.worlds.new('pale blue daylight');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.63,.72,.81,1);world.node_tree.nodes['Background'].inputs[1].default_value=.55
nt=world.node_tree
lightpath=nt.nodes.new('ShaderNodeLightPath')
sky=nt.nodes.new('ShaderNodeBackground');sky.inputs[0].default_value=(.64,.74,.87,1);sky.inputs[1].default_value=.95
mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(nt.nodes.get('Background').outputs[0],mix.inputs[1]);nt.links.new(sky.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes.get('World Output').inputs['Surface'])
bpy.ops.object.light_add(type='SUN',location=(-15,-30,20));o=bpy.context.object;o.rotation_euler=Vector((.4,.8,.3)).to_track_quat('-Z','Y').to_euler();o.data.energy=1.9;o.data.angle=.10
bpy.context.scene.render.engine='CYCLES';bpy.context.scene.cycles.samples=8
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
