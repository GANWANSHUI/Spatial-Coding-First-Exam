import bpy, math, random, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(19)
json.dump({'K_rgb':[[1120,0,800],[0,1120,450],[0,0,1]]},open('camera_estimate.json','w'))
def mat(n,c,rough=.7,metal=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
asphalt=mat('weathered asphalt',(.19,.20,.195)); paving=mat('gray pavers',(.39,.40,.38)); curbmat=mat('curbs',(.55,.53,.48)); concrete=mat('warm gray stone facade',(.46,.44,.39)); trim=mat('stone window borders',(.56,.54,.49)); glass=mat('blue gray office glazing',(.25,.31,.32),.24,.25); dark=mat('very dark recesses',(.055,.068,.065)); bark=mat('bark',(.27,.25,.19)); black=mat('rubber',(.018,.022,.022)); chrome=mat('brushed metal',(.39,.42,.41),.24,.7); paint=mat('black green car paint',(.033,.047,.044),.22,.55); cg=mat('dark reflective vehicle windows',(.065,.095,.10),.14,.4); red=mat('red taillights',(.55,.045,.022),.22); amber=mat('amber lamps',(.8,.30,.06),.25); white=mat('offwhite',(.7,.72,.69)); polemat=mat('traffic signal ochre',(.5,.37,.13)); leaves=[mat('foliage'+str(i),c) for i,c in enumerate([(.25,.28,.13),(.32,.34,.19),(.38,.39,.23),(.21,.25,.14),(.43,.43,.26),(.28,.32,.19)])]
def box(n,loc,scale,m,sem=15,bev=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);o['semantic_id']=sem
 if bev: mod=o.modifiers.new('rounded edges','BEVEL');mod.width=bev;mod.segments=2;o.modifiers.new('weighted normals','WEIGHTED_NORMAL')
 return o
def mesh(n,v,f,m,sem):
 d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.materials.append(m);o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);o['semantic_id']=sem;return o
def cyl(n,a,b,r,m,sem=15,verts=10):
 d=Vector(b)-Vector(a);mid=(Vector(a)+Vector(b))/2;bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=mid);o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);o['semantic_id']=sem;return o
# ground in optical camera coordinates, gently pitched
mesh('street', [(-150,1.6,0),(150,1.6,0),(150,3.1,160),(-150,3.1,160)],[(0,1,2,3)],asphalt,11)
box('crossing paving',(0,1.625,7.8),(30,.025,3),paving,11)
# subtle rectangular paving joints
joint=mat('paver joints',(.31,.32,.30))
for z in [6.3+i*.32 for i in range(10)]:
 box('paving seam',(0,1.602,z),(27,.006,.013),joint,11)
 for x in range(-22,23): box('paving joint',(x*.61+(int(z*10)%2)*.3,1.598,z+.16),(.012,.008,.32),joint,11)
for x in [-15,16]:box('sidewalk',(x,1.72,59),(19,.3,69),curbmat,13)
box('park sidewalk',(-19,1.71,26),(28,.22,3.0),paving,13)
box('park terrain',(-22,1.8,56),(34,.3,57),mat('soil',(.23,.24,.16)),14)
# right block along street
box('main highrise',(17,-14,47),(16,32,57),concrete)
# facade x=9, spans z
for z in [20.1+i*3 for i in range(19)]:
 for h in range(10):
  yy=-.7-h*2.8
  box('office window',(8.975,yy,z),(.06,1.95,1.85),glass)
  box('vertical window edge',(8.92,yy,z-1),(.12,2.13,.11),trim)
for h in range(11):box('horizontal facade band',(8.90,1-h*2.8,47),(.22,.17,57),trim)
# near perpendicular front building at z18 with large panes
box('near front block',(18,-10,17),(15,23,3),concrete)
for xx in [10.9+i*2.4 for i in range(6)]:
 for yy in [-1.3,-5.2,-9.1,-13,-16.9,-20.8]:
  box('large glazed front',(xx,yy,15.45),(2.15,3.45,.08),glass)
  box('window mullion',(xx,yy,15.37),(.07,3.45,.07),trim)
for yy in [.5,-3.2,-7.2,-11,-15,-19,-23]:box('front belt',(18,yy,15.3),(15,.26,.23),trim)
# base dark shop frontage
for z in range(21,74,4):box('ground floor recess',(8.83,.05,z),(.1,2.6,3.4),dark)
# distant buildings
for x,z,w,h in [(9,95,8,13),(-6,110,6,10),(1,138,14,12)]:box('distant city',(x,1.6-h/2,z),(w,h,9),concrete)
# foliage shared ico mesh
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1); proto=bpy.context.object;leafmesh=proto.data;bpy.data.objects.remove(proto,do_unlink=True)
def leaf(loc,sc,mi):
 o=bpy.data.objects.new('leafy crown',leafmesh);bpy.context.collection.objects.link(o);o.location=loc;o.scale=sc;o['semantic_id']=16;o.data=leafmesh
 o.data.materials.clear() if False else None
 # per-object material via slot override
 if not leafmesh.materials:leafmesh.materials.append(leaves[0])
 o.material_slots[0].link='OBJECT';o.material_slots[0].material=leaves[mi]
def tree(x,z,height,r):
 ground=1.6+.01*z;top=ground-height
 cyl('tree trunk',(x,ground,z),(x,top+1.5,z),.16,bark,16)
 for j in range(8):
  ang=random.random()*6.28;dx=math.cos(ang)*r*.7;dz=math.sin(ang)*r*.7
  cyl('branches',(x,top+height*.35,z),(x+dx,top+random.uniform(.4,2),z+dz),.065,bark,16)
 for j in range(320):
  a=random.random()*math.tau; rr=r*math.sqrt(random.random());dx=math.cos(a)*rr;dz=math.sin(a)*rr;dy=random.uniform(-r*.9,r*.8)
  if (rr/r)**2+(dy/(r*1.2))**2>1.4:continue
  s=random.uniform(.22,.49);leaf((x+dx,top+dy,z+dz),(s,s*.8,s),random.randrange(len(leaves)))
for x,z,h,r in [(-15,24,8.5,4),(-10,26,7.4,3.5),(-6.7,28,7.4,3.2),(-19,26,9,4),(-6,38,8.5,3.5),(-6,47,8,3),(-6,57,7,2.8),(-7,70,10,3),(-22,37,12,5),(7.4,24,8.3,2.4),(7.7,36,7.8,2.2),(8,47,7,2),(-14,45,11,4)]:tree(x,z,h,r)
for j in range(180):
 x=random.uniform(-25,-5.2);z=random.uniform(25,28);s=random.uniform(.2,.55);leaf((x,1.2,z),(s,s*.6,s),random.randrange(6))
# dense lower park crowns
for x,z in [(-16,29),(-12,31),(-8,32),(-7,40),(-9,47),(-14,37),(-20,31)]:
 tree(x,z,4.6,2.5)
# signals and street lights
for x,z in [(-5,25),(-10,24),(8,24)]:
 cyl('signal pole',(x,1.8,z),(x,-3,z),.07,polemat)
 box('signal housing',(x,-2.8,z-.07),(.24,.85,.25),polemat)
 for yy,col in [(-3.06,red),(-2.8,amber),(-2.54,black)]:cyl('signal lens',(x,yy,z-.2),(x,yy,z-.23),.085,col)
for x,z in [(7,19),(8,36),(8,53)]:
 cyl('street lamp',(x,1.7,z),(x,-5,z),.055,white);cyl('lamp arm',(x,-5,z),(x-.55,-5.1,z),.05,white);box('lamp head',(x-.55,-5.08,z),(.35,.1,.16),white)
# upper left suspended signal
cyl('signal gantry',(-13,-4,13),(-6,-2.8,13),.11,dark)
for x,y in [(-9,-3.25),(-7.8,-2.95)]:
 box('hanging signal',(x,y+.45,13),(.43,1.1,.32),dark)
 for yy in [y+.1,y+.43,y+.76]:cyl('dark signal visor',(x,yy,12.8),(x,yy,12.58),.19,black)
# cars, longitudinal z with rear toward camera
def car(x,z,w=1.9,L=4.6,kind='van',body=paint):
 ground=1.6+.01*z; bottom=ground-.3;rear=z-L/2;front=z+L/2
 box('car lower body',(x,bottom-.45,z),(w,.9,L),body,4,.12)
 box('rear bumper',(x,bottom-.13,rear-.04),(w+.03,.23,.13),body,4,.04)
 # cabin trapezoid narrowing toward roof
 ylow=bottom-.85;ytop=bottom-1.8
 v=[(x-w/2,ylow,rear+.1),(x+w/2,ylow,rear+.1),(x+w/2,ylow,front-.65),(x-w/2,ylow,front-.65),(x-w*.43,ytop,rear+.4),(x+w*.43,ytop,rear+.4),(x+w*.43,ytop,front-1.05),(x-w*.43,ytop,front-1.05)]
 mesh('car cabin',v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],body,4)
 mesh('rear windscreen',[(x-w*.40,ylow-.10,rear+.068),(x+w*.40,ylow-.10,rear+.068),(x+w*.39,ytop+.13,rear+.35),(x-w*.39,ytop+.13,rear+.35)],[(0,1,2,3)],cg,4)
 for side in [-1,1]:
  for a,b in [(rear+.47,z-.35),(z-.23,front-1.05)]:
   mesh('side glazing',[(x+side*(w*.5+.008),ylow-.07,a),(x+side*(w*.5+.008),ylow-.07,b+.20),(x+side*(w*.43+.01),ytop+.12,b),(x+side*(w*.43+.01),ytop+.12,a+.10)],[(0,1,2,3)],cg,4)
  box('mirror',(x+side*(w*.5+.1),ylow+.1,front-.9),(.26,.19,.28),body,4,.05)
  for zz in [rear+1,front-.8]:
   cyl('tire',(x+side*(w/2-.12),ground-.36,zz),(x+side*(w/2+.10),ground-.36,zz),.39,black,4,20)
   cyl('wheel alloy',(x+side*(w/2+.105),ground-.36,zz),(x+side*(w/2+.115),ground-.36,zz),.25,chrome,4,16)
   cyl('wheel hub',(x+side*(w/2+.12),ground-.36,zz),(x+side*(w/2+.13),ground-.36,zz),.105,dark,4)
  box('door handle',(x+side*(w/2+.015),bottom-.72,z-.25),(.04,.055,.22),chrome,4)
  box('roof rail',(x+side*w*.36,ytop-.06,z-.25),(.055,.075,L-1.1),chrome,4,.02)
 for side in [-1,1]:
  box('rear taillight',(x+side*w*.43,bottom-.60,rear-.075),(.23,.57,.055),red,4,.04)
  box('rear indicator',(x+side*w*.43,bottom-.68,rear-.112),(.19,.15,.025),amber,4)
  box('reversing light',(x+side*w*.43,bottom-.43,rear-.113),(.18,.12,.025),white,4)
 box('license plate',(x,bottom-.48,rear-.085),(.48,.23,.035),chrome,4)
 box('high brake lamp',(x,ytop+.11,rear+.305),(.48,.045,.035),red,4)
car(3.7,8.0,2.05,4.8)
car(-3.75,5.8,1.94,4.7,'suv')
# left SUV external trim and roof rack
for yy in [.35,-.15]:box('SUV side rubbing strip',(-2.265,yy,5.8),(.06,.06,4.3),chrome,4)
for zz in [4.3,5.3,6.3,7.3]:box('roof rack bar',(-3.25,-.57,zz),(2.05,.08,.09),black,4)
for x,z in [(6,35),(5.7,45),(6,54),(-2.7,77),(2,80)]:car(x,z,1.8,4.1,body=white)
# distant crossing pedestrian
cyl('pedestrian legs',(.9,1.95,31),(.8,1.2,31),.10,dark,7)
cyl('pedestrian other leg',(1.15,1.95,31),(1,1.2,31),.10,dark,7)
box('pedestrian torso',(.92,.92,31),(.38,.65,.24),mat('shirt',(.46,.48,.46)),7,.07)
leafdummy=0
bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=.145,location=(.92,.45,31));bpy.context.object.data.materials.append(mat('skin',(.48,.37,.28)));bpy.context.object['semantic_id']=7
# align right block farther from central vanishing line
for ob in list(bpy.context.scene.objects):
 if any(ob.name.startswith(n) for n in ['main highrise','office window','vertical window edge','horizontal facade band','near front block','large glazed front','window mullion','front belt','ground floor recess']):
  ob.location.x+=1.65
# lighting
world=bpy.data.worlds.new('pale blue sky');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.73,.84,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.7
bpy.ops.object.light_add(type='SUN',location=(-10,-20,0));sun=bpy.context.object;sun.rotation_euler=(math.radians(32),math.radians(-20),math.radians(-30));sun.data.energy=2.2;sun.data.angle=.08
bpy.context.scene.view_settings.view_transform='Standard';bpy.context.scene.view_settings.look='Medium High Contrast';bpy.context.scene.view_settings.exposure=0
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
