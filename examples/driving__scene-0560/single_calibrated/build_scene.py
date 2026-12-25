import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(12)
def mat(name,c,rough=.7,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
asphalt=mat('warm gray asphalt',(.115,.125,.125));paving=mat('gray block pavement',(.23,.24,.23));walk=mat('concrete',(.5,.48,.43));curb=mat('curb',(.62,.60,.54));stone=mat('beige gray building',(.43,.42,.37));trim=mat('light stone piers',(.60,.58,.50));glass=mat('muted sky reflected windows',(.29,.34,.35),.28,.35);darkglass=mat('dark glass',(.045,.065,.066),.19,.4);black=mat('charcoal car',(.028,.039,.039),.28,.55);rubber=mat('tires',(.017,.019,.019));chrome=mat('silver',(.4,.43,.42),.22,.8);red=mat('red tail lamps',(.6,.035,.012),.25);amber=mat('amber lamps',(.9,.35,.07),.2);white=mat('off white',(.75,.75,.68));bark=mat('trunks',(.23,.21,.16));leaves=[mat('leaf'+str(i),c) for i,c in enumerate([(.25,.27,.15),(.32,.34,.21),(.40,.41,.27),(.46,.45,.30),(.27,.31,.18)])];pole=mat('dark painted metal',(.10,.12,.11));gold=mat('yellow traffic poles',(.55,.40,.15));soil=mat('earth',(.22,.24,.16))
def box(n,loc,scale,m,sid=15,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);o['semantic_id']=sid
 if bevel:mod=o.modifiers.new('soft edges','BEVEL');mod.width=bevel;mod.segments=2;o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def mesh(n,v,f,m,sid):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);o['semantic_id']=sid;return o
def cyl(n,a,b,r,m,sid=15,vertices=12):
 d=Vector(b)-Vector(a);mid=(Vector(a)+Vector(b))/2;bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=mid);o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);o['semantic_id']=sid;return o
# ground
box('continuous road',(0,1.78,65),(220,.18,160),asphalt,11)
box('paved crossing',(0,1.665,9),(28,.035,3.3),paving,11)
# procedural micro asphalt
for m,scale,strength in [(asphalt,85,.12),(paving,4,.17),(stone,6,.06)]:
 nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2;b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=.05;nt.links.new(n.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
# paver seams visible across foreground
seam=mat('paver seams',(.20,.215,.205))
for z in [7.4+i*.25 for i in range(14)]:
 box('block course',(0,1.64,z),(26,.006,.012),seam,11)
 for i in range(-36,37):
  x=i*.36+(int(z*4)%2)*.18;box('short block joint',(x,1.638,z+.125),(.009,.006,.25),seam,11)
# far sidewalks and park
box('far sidewalk left',(-22,1.53,34),(48,.25,16),walk,13)
box('park earth',(-22,1.40,48),(42,.25,23),soil,14)
box('far curb',(-22,1.46,25.8),(46,.25,.28),curb,13)
box('right sidewalk',(12,1.50,64),(9,.3,90),walk,13)
box('right curb',(7.6,1.51,64),(.23,.32,90),curb,13)
# right building along street
box('main high building',(17,-13,53),(13,29,80),stone)
# facade on x=10.5 along z; articulated tall lower windows
for z in range(15,94,4):
 box('vertical pier',(10.42,-4,z),(.25,10,.4),trim)
 for yy in [-1.0,-4.5,-8.0]:box('large commercial glass',(10.31,yy,z+1.9),(.06,2.85,3.25),glass)
 for yy in [-11.0,-13.5,-16,-18.5,-21,-23.5,-26]:
  box('upper office window',(10.30,yy,z+1.8),(.07,1.8,2.65),glass)
for y in [0,-2.7,-6.3,-9.6,-12.3,-14.8,-17.3,-19.8,-22.3,-24.8]:box('horizontal facade belt',(10.24,y,53),(.35,.20,80),trim)
box('ground dark shopfront',(10.18,.05,53),(.07,2.4,79),darkglass)
for z in range(15,92,4):box('shop columns',(10.05,.0,z),(.5,3,.4),trim)
box('storefront canopy',(9.8,-1.7,53),(1.2,.25,80),stone)
# distant urban end
for x in [-6,-3,4,9]:
 box('distant blocks',(x,-.7,150),(5,5,12),trim)
 for y in [-1,-2]:
  for xx in [x-1.5,x,x+1.5]:box('distant windows',(xx,y,143.9),(.8,1.0,.05),glass)
# vegetation trees, clustered irregular leaf meshes
# leaf balls as triangulated octahedra elongated random
verts=[[],[],[],[],[]];faces=[[],[],[],[],[]]
def lump(x,y,z,rx,ry,rz,idx):
 v=verts[idx];f=faces[idx];k=len(v)
 # fuller ico-like 2 rings
 v.append((x,y-ry,z));
 for h in [-.45,.45]:
  for j in range(7):
   a=2*math.pi*j/7;v.append((x+rx*math.cos(a)*.9,y+ry*h,z+rz*math.sin(a)*.9))
 v.append((x,y+ry,z))
 for j in range(7):
  q=(j+1)%7;f.append((k,k+1+j,k+1+q));f.append((k+1+j,k+8+j,k+8+q,k+1+q));f.append((k+15,k+8+q,k+8+j))
def tree(x,z,h=9,r=3):
 ground=1.4;cyl('tree trunk',(x,ground,z),(x,ground-h*.68,z),.16,bark,16)
 for q in range(7):
  a=random.random()*6.28;bx=x+math.cos(a)*r*.7;bz=z+math.sin(a)*r*.7;by=ground-h*.8+random.random();cyl('branch',(x,ground-h*.45,z),(bx,by,bz),.06,bark,16)
 for q in range(3400):
  a=random.random()*6.28;u=random.uniform(-1,1);rad=random.random()**.333;rr=math.sqrt(1-u*u);xx=x+math.cos(a)*r*rr*rad;zz=z+math.sin(a)*r*rr*rad;yy=ground-h*.56+u*r*1.15*rad
  s=random.uniform(.10,.26);lump(xx,yy,zz,s,s*.8,s,random.randrange(5))
for x,z,h,r in [(-18,28,11,3.6),(-12,29,10,3.8),(-6.8,30,10.3,3.5),(-3.1,36,9.5,3),(-2.5,44,9,2.8),(-3.3,53,10,2.7),(-9,39,11,3.5),(-17,40,12,4),(-24,31,12,4),(8.4,26,8.5,2.2),(8.7,39,8,2.1),(8.4,57,8,2)]:tree(x,z,h,r)
for i in range(550):
 x=random.uniform(-28,-2);z=random.uniform(26.5,29);lump(x,random.uniform(.7,1.3),z,.22,.24,.25,random.randrange(5))
for i in range(5):mesh('tree foliage',verts[i],faces[i],leaves[i],16)
# traffic lights near far pavement
for x,z in [(-6,26),(-1.9,28)]:
 cyl('ochre signal mast',(x,1.5,z),(x,-2.4,z),.075,gold)
 box('signal base',(x,1.45,z),(.33,.22,.33),curb)
 cyl('signal arm',(x,-2.25,z),(x-.65,-2.25,z),.065,gold)
 box('signal housing',(x+.10,-2.0,z-.10),(.24,.65,.23),gold,15,.035)
 for y in [-2.20,-2.0,-1.80]:cyl('signal lenses',(x+.1,y,z-.24),(x+.1,y,z-.26),.073,amber if y==-2.20 else pole)
# close left overhead signal
cyl('traffic arm',(-8,-2.7,10),(-4.9,-2.0,10),.11,pole)
for x,y in [(-6.4,-1.9),(-5.1,-1.55)]:
 box('black hanging signal',(x,y,10),(.32,.9,.27),pole,15,.04)
 for dy in [-.28,0,.28]:cyl('dark signal light',(x,y+dy,9.84),(x,y+dy,9.73),.13,darkglass)
# silver street lamp right
cyl('light pole',(7.7,1.5,29),(7.7,-4.3,29),.065,white)
cyl('bent top',(7.7,-4.3,29),(7.35,-4.42,29),.065,white);box('street light',(7.22,-4.42,29),(.35,.10,.22),white)
# cars mesh cabin, wheels and detailing
def car(x,z,w=1.85,L=4.65,h=1.75,style='van',color=black):
 y=1.65
 box('car lower body',(x,y-.65,z),(w,.92,L),color,4,.13)
 # upper cabin tapered front at +z and rear -z
 z0=z-L*.45;z1=z+L*.25;bot=y-.85;top=y-h
 vs=[(x-w*.48,bot,z0),(x+w*.48,bot,z0),(x+w*.48,bot,z1+.4),(x-w*.48,bot,z1+.4),(x-w*.43,top,z0+.15),(x+w*.43,top,z0+.15),(x+w*.43,top,z1-.28),(x-w*.43,top,z1-.28)]
 mesh('car cabin',vs,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],color,4)
 # rear broad dark window
 mesh('rear window',[(x-w*.405,bot-.09,z0-.012),(x+w*.405,bot-.09,z0-.012),(x+w*.39,top+.16,z0+.12),(x-w*.39,top+.16,z0+.12)],[(0,1,2,3)],darkglass,4)
 for side in [-1,1]:
  xx=x+side*w*.485;xt=x+side*w*.435
  for a,b in [(z0+.28,z-.35),(z-.24,z1-.18)]:
   mesh('side window',[(xx,bot-.08,a),(xx,bot-.08,b),(xt,top+.13,b-.13),(xt,top+.13,a+.04)],[(0,1,2,3)],darkglass,4)
  box('body side molding',(xx,y-.63,z),(.032,.045,L*.88),chrome,4)
  for zz in [z-.35,z+.67]:box('door handle',(xx,y-.91,zz),(.045,.055,.20),chrome,4,.015)
  box('side mirror',(x+side*(w/2+.12),y-1.05,z+L*.20),(.28,.19,.27),color,4,.05)
  for zz in [z-L*.30,z+L*.30]:
   cyl('tire',(x+side*(w/2-.13),y-.37,zz),(x+side*(w/2+.08),y-.37,zz),.37,rubber,4,20)
   cyl('alloy wheel',(x+side*(w/2+.085),y-.37,zz),(x+side*(w/2+.095),y-.37,zz),.255,chrome,4,16)
   cyl('wheel hub',(x+side*(w/2+.1),y-.37,zz),(x+side*(w/2+.11),y-.37,zz),.09,pole,4)
 # rear lamps vertical on van
 for side in [-1,1]:
  box('rear red light',(x+side*w*.425,y-.90,z-L*.5-.025),(.18,.46,.045),red,4,.04)
  box('rear clear light',(x+side*w*.425,y-.87,z-L*.5-.052),(.17,.09,.025),amber,4)
 box('rear bumper',(x,y-.38,z-L*.5-.04),(w*.94,.18,.14),color,4,.05)
 box('license plate',(x,y-.68,z-L*.5-.12),(.48,.22,.025),chrome,4)
 box('rear badge',(x,y-.93,z-L*.5-.10),(.12,.045,.018),chrome,4)
 box('high brake light',(x,y-h+.10,z0+.06),(.42,.045,.04),red,4)
 for side in [-1,1]:box('roof rail',(x+side*w*.35,y-h-.04,z-.25),(.055,.075,L*.55),pole,4,.02)
car(3.85,9.2,2.0,4.8,2.0)
car(-3.35,4.2,1.9,4.75,2.05)
# left squared SUV roof luggage bars
for x in [-4.05,-2.66]:box('SUV roof rails',(x,-.47,4.1),(.08,.09,3.6),pole,4)
for zz in [2.8,3.4,4,4.6,5.2]:box('roof rack slats',(-3.35,-.51,zz),(1.55,.07,.07),chrome,4)
# distant parked cars
for x,z in [(6,35),(6,42),(6,51),(4.7,57),(1,70),(-.8,76)]:car(x,z,1.8,4.4,1.45,color=white if z%2 else chrome)
# crossing pedestrian at distance
coat=mat('pedestrian pale shirt',(.48,.5,.47));pants=mat('pedestrian trousers',(.20,.23,.23));skin=mat('skin',(.46,.34,.25))
x=2.0;z=36
box('person torso',(x,.40,z),(.36,.61,.23),coat,7,.06)
cyl('person head',(x,-.02,z),(x,-.23,z),.12,skin,7)
cyl('left leg',(x-.09,.68,z),(x-.18,1.55,z-.12),.075,pants,7);cyl('right leg',(x+.09,.68,z),(x+.23,1.55,z+.1),.075,pants,7)
cyl('arm',(x-.21,.16,z),(x-.27,.85,z),.055,coat,7);cyl('arm',(x+.21,.16,z),(x+.32,.78,z-.08),.055,coat,7)
# lighting
world=bpy.data.worlds.new('hazy pale blue sky');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.64,.73,.83,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.8
bpy.ops.object.light_add(type='SUN',location=(-20,-30,10));sun=bpy.context.object;sun.rotation_euler=Vector((.7,1,.2)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.0;sun.data.angle=.13
bpy.context.scene.view_settings.view_transform='Standard';bpy.context.scene.view_settings.look='Medium High Contrast';bpy.context.scene.view_settings.exposure=0;bpy.context.scene.view_settings.gamma=1
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
