import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(8)
R=Vector((.9744,-.2249,0)); D=Vector((.2189,.9482,.23)); F=R.cross(D).normalized(); O=D*1.25
# room coordinates: x right, depth away, height above floor
M=None
def p(x,y,h): return O+R*x+F*y-D*h
def mat(n,c,rough=.65):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=rough;return m
white=mat('warm white paint',(.79,.79,.75)); edge=mat('grey edges',(.41,.45,.45)); blue=mat('blue door',(.012,.065,.29)); glass=mat('frosted grey window',(.39,.45,.48)); wood=mat('light birch wood',(.48,.30,.13)); top=mat('honey maple table',(.61,.41,.18)); black=mat('black metal',(.015,.019,.022)); red=mat('red fabric',(.48,.009,.035)); navy=mat('blue upholstery',(.025,.043,.12)); silver=mat('silver',(.55,.58,.58),.25); screen=mat('dark television',(.009,.012,.017),.16); paper=mat('paper',(.94,.94,.92)); carpet=mat('blue grey carpet',(.23,.28,.32)); beige=mat('coat beige',(.49,.47,.37)); green=mat('green sign',(.06,.22,.14))
# subtle procedural carpet and wood
for m,scale,strength in [(carpet,160,.22),(red,180,.08),(navy,180,.08),(wood,7,.07),(top,8,.05)]:
 nt=m.node_tree; bs=nt.nodes.get('Principled BSDF'); n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2
 ramp=nt.nodes.new('ShaderNodeValToRGB'); base=m.diffuse_color[:3];ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*(v*.75 for v in base),1);ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*(min(v*1.2,1) for v in base),1);nt.links.new(n.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
def box(n,x,y,h,sx,sy,sh,ma,sem,bevel=0):
 verts=[p(x+a*sx/2,y+b*sy/2,h+c*sh/2) for a,b,c in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]);mesh.update();o=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(ma);o['semantic_id']=sem
 if bevel: mod=o.modifiers.new('rounded edges','BEVEL');mod.width=bevel;mod.segments=3;o.modifiers.new('weighted normals','WEIGHTED_NORMAL')
 return o
def rod(n,a,b,r,ma,sem):
 a=p(*a);b=p(*b);v=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=v.length,location=(a+b)/2);o=bpy.context.object;o.name=n;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);o['semantic_id']=sem;return o
box('floor',0,1.7,-.07,7,7,.14,carpet,2)
box('rear wall',0,3.82,1.4,6,.15,2.8,white,1)
box('left wall',-1.94,1.5,1.4,.12,4.7,2.8,white,1)
box('right wall',2.15,1.7,1.4,.12,4.5,2.8,white,1)
box('ceiling',0,1.8,2.8,5,5,.12,white,1)
box('rear skirting',0,3.72,.045,4.2,.05,.09,edge,1)
box('left skirting',-1.86,1.5,.045,.045,4.5,.09,edge,1)
# blue door
box('door frame',-1.10,3.707,1.065,1.04,.07,2.18,edge,8)
box('blue door',-1.10,3.66,1.045,.96,.065,2.09,blue,8)
box('window brass trim',-.94,3.615,1.22,.275,.028,1.53,wood,8)
box('frosted door pane',-.94,3.592,1.22,.226,.017,1.474,glass,8)
box('handle back plate',-.70,3.59,1.02,.055,.024,.17,silver,8,.012)
rod('door lever',(-.69,3.55,1.075),(-.83,3.55,1.075),.012,silver,8)
for h in [.3,1.03]: box('switch',-.47,3.699,h,.075,.03,.075,paper,20,.005)
# bookcase cabinet: two units, pale edging and birch cupboards
for x in [.035,.785]:
 box('cabinet body',x,3.53,.43,.75,.43,.86,edge,3)
 for dx in [-.186,.186]:
  box('wood cupboard door',x+dx,3.297,.45,.365,.035,.79,wood,3,.008)
  rod('knob',(x+dx+(.13 if dx<0 else -.13),3.26,.72),(x+dx+(.13 if dx<0 else -.13),3.23,.72),.018,silver,3)
 box('bookshelf back',x,3.727,1.63,.75,.028,1.55,white,10)
 for dx in [-.365,.365]:box('shelf upright',x+dx,3.51,1.62,.027,.45,1.57,white,10)
 for h in [.87,1.24,1.61,1.98,2.40]:box('shelf',x,3.51,h,.75,.45,.028,white,10)
 colors=[(.12,.28,.33),(.14,.26,.43),(.38,.43,.46),(.65,.64,.53),(.25,.34,.28),(.47,.12,.15),(.08,.36,.34),(.67,.68,.67)]
 for row,h in enumerate([.89,1.26,1.63,2.]):
  xx=x-.33
  while xx<x+.31:
   w=random.uniform(.025,.075);hh=random.uniform(.23,.34);c=random.choice(colors);bm=mat('book',c)
   box('book spine',xx+w/2,3.405,h+hh/2,w,.22,hh,bm,20,.002)
   if random.random()<.5:box('book spine label',xx+w/2,3.290,h+.055,w*.82,.003,.021,paper,20)
   xx+=w+.008
# television on stand right
box('TV frame',1.36,3.04,1.76,1.43,.10,.83,black,20,.018)
box('TV dark screen',1.36,2.98,1.77,1.35,.008,.75,screen,20,.005)
rod('TV stand',(1.38,3.11,.1),(1.38,3.11,1.65),.035,silver,20)
box('stand foot',1.38,3.06,.065,.62,.45,.05,edge,20,.02)
for x in [1.02,1.37,1.72]:
 box('white packing block',x,2.98,.85,.30,.30,.30,paper,20,.04)
 box('packing upper lip',x,3.04,1.03,.28,.18,.12,paper,20,.03)
# table
box('conference table',1.02,1.40,.745,1.66,2.47,.055,top,7,.025)
for x in [.32,1.71]:
 for y in [.34,2.46]:box('table leg',x,y,.355,.055,.055,.71,black,7,.006)
# chairs oriented by room vectors
def chair(n,x,y,ang,ma,arms=True):
 # local a horizontal sideways, b forward toward occupant knees
 c=math.cos(ang);s=math.sin(ang)
 def q(a,b,h):return (x+c*a-s*b,y+s*a+c*b,h)
 def cb(name,a,b,h,w,d,t,material,bev=0):
  o=box(n+' '+name,0,0,0,w,d,t,material,5,bev)
  # replace coords with rotated room offsets
  for v in o.data.vertices:
   dv=v.co-O;aa=dv.dot(R);bb=dv.dot(F);hh=-dv.dot(D);v.co=p(*q(aa+a,bb+b,hh+h))
  return o
 cb('seat',0,0,.455,.46,.45,.085,ma,.04)
 cb('back',0,-.215,.73,.455,.065,.48,ma,.045)
 for a in [-.19,.19]:
  for b in [-.17,.17]:rod(n+' leg',q(a,b,.025),q(a,b,.43),.014,black,5)
  rod(n+' back support',q(a,-.2,.35),q(a,-.23,.83),.014,black,5)
  if arms:
   rod(n+' arm post',q(a*1.25,.14,.44),q(a*1.25,.14,.65),.013,black,5)
   rod(n+' arm',q(a*1.25,-.20,.66),q(a*1.25,.14,.65),.016,black,5)
chair('left far chair',.12,2.08,-1.83,red)
chair('left middle chair',.17,1.22,-1.83,red)
chair('left near chair',.17,.34,-1.83,red)
chair('end chair',.63,2.91,math.pi,red,False)
chair('right chair',1.97,2.47,math.pi/2,red,False)
chair('wall blue chair',-1.57,2.55,-math.pi/2,navy,False)
chair('wall blue chair',-1.57,1.96,-math.pi/2,navy,False)
chair('wall red chair',-1.57,.93,-math.pi/2,red)
# wall whiteboard and side door
box('whiteboard frame',-1.859,.70,1.55,.035,2.4,1.2,silver,20)
box('whiteboard',-1.836,.70,1.55,.012,2.34,1.14,paper,20)
box('side blue door',-1.866,2.7,1.05,.025,.78,2.1,blue,8)
# coat rack beside rear door
box('coat rack',-1.73,3.64,1.88,.23,.055,.075,black,20)
box('hanging beige coat',-1.74,3.50,1.21,.25,.16,.95,beige,20,.055)
box('hanging dark coat',-1.64,3.43,1.34,.24,.19,.85,black,20,.055)
box('red bag',-1.80,3.36,1.70,.24,.20,.25,red,20,.05)
box('leaning sign',-1.64,3.51,.42,.22,.06,.84,paper,20)
box('sign green',-1.64,3.47,.29,.11,.012,.49,green,20)
# table objects
box('sheet paper',1.16,1.98,.779,.30,.22,.004,paper,20)
box('remote control',1.46,1.15,.787,.065,.20,.02,black,20,.009)
for i in range(5):box('remote buttons',1.46,1.09+i*.024,.801,.033,.009,.003,edge,20,.003)
rod('cup',(.56,2.52,.78),(.56,2.52,.88),.043,paper,20)
# Align the conference group with its observed diagonal room orientation.
for ob in list(bpy.context.scene.objects):
 if ob.type != 'MESH': continue
 ischair=ob.name.startswith(('left far chair','left middle chair','left near chair'))
 group=ischair or ob.name.startswith(('conference table','table leg','sheet paper','remote','cup','end chair','right chair'))
 if not group: continue
 for v in ob.data.vertices:
  world=ob.matrix_world @ v.co
  dv=world-O
  xx=dv.dot(R); yy=dv.dot(F); hh=-dv.dot(D)
  if ischair: xx+=.06
  a=.08; dx=xx-.19; dy=yy-2.635
  target=p(.19+math.cos(a)*dx-math.sin(a)*dy,2.635+math.sin(a)*dx+math.cos(a)*dy,hh)
  v.co=ob.matrix_world.inverted() @ target
bpy.context.scene.cycles.use_denoising=True
# lights
world=bpy.data.worlds.new('World');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.78,.85,1);world.node_tree.nodes['Background'].inputs[1].default_value=.18
for x,y in [(-.7,1.3),(.8,2.9)]:
 bpy.ops.object.light_add(type='AREA', location=p(x,y,2.63));o=bpy.context.object;o.data.energy=45;o.data.shape='DISK';o.data.size=2;o.rotation_euler=D.to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
