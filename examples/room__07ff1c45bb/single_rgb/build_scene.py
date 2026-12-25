import bpy, math, random, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
print(open('input/task.json').read())
random.seed(8)
json.dump({'K_rgb':[[690,0,480],[0,690,360],[0,0,1]]},open('camera_estimate.json','w'))
# Room coordinate system, transformed into target optical coordinates.
pitch=.28; roll=.21
cp=math.cos(pitch); sp=math.sin(pitch); cr=math.cos(roll); sr=math.sin(roll)
def P(v):
 x,d,h=v; y=cp*(1.46-h)-sp*d; z=sp*(1.46-h)+cp*d
 return (cr*x+sr*y,-sr*x+cr*y,z)
def mat(n,c,rough=.65):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough
 return m
wall=mat('warm white walls',(.76,.755,.70)); carpet=mat('grey blue carpet',(.20,.245,.29)); wood=mat('light honey maple',(.71,.49,.245)); tabletop=mat('blond table top',(.86,.66,.34)); white=mat('shelf cream',(.8,.82,.76)); blue=mat('blue door',(.018,.065,.25)); glass=mat('opaque grey inset',(.24,.31,.36)); red=mat('red upholstery',(.56,.012,.035)); navy=mat('blue upholstery',(.023,.045,.12)); black=mat('dark grey metal',(.025,.029,.032),.35); screen=mat('black television screen',(.008,.012,.018),.21); silver=mat('satin metal',(.47,.5,.48),.3); paper=mat('white paper',(.94,.95,.9)); gold=mat('window frame',(.57,.42,.21));
# Subtle procedural flooring and wood variation
for m,scale,strength in [(carpet,180,.22),(tabletop,5,.07),(wood,4,.09)]:
 nt=m.node_tree; p=nt.nodes.get('Principled BSDF'); tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=2
 bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=.015
 nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])
def box(n,c,s,m,sem,bev=0):
 x,d,h=c; a,b,e=[v/2 for v in s]
 verts=[P((x+i*a,d+j*b,h+k*e)) for i,j,k in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
 me=bpy.data.meshes.new(n); me.from_pydata(verts,[],[(2,6,4,0),(5,7,3,1),(4,5,1,0),(3,7,6,2),(1,3,2,0),(6,7,5,4)]); me.update(); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); o.data.materials.append(m); o['semantic_id']=sem
 if bev:
  mod=o.modifiers.new('soft edges','BEVEL'); mod.width=bev; mod.segments=3; o.modifiers.new('weighted normals','WEIGHTED_NORMAL')
 return o
def rod(n,a,b,r,m,sem):
 a=Vector(P(a)); b=Vector(P(b)); v=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=v.length,location=(a+b)/2); o=bpy.context.object; o.name=n; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(m); o['semantic_id']=sem
box('floor',(0,2,-.055),(7,8,.11),carpet,2)
box('back wall',(0,3.50,1.55),(6,.12,3.1),wall,1)
box('left wall',(-1.98,1.4,1.55),(.12,4.2,3.1),wall,1)
box('right wall',(2.7,1.5,1.55),(.12,4.2,3.1),wall,1)
box('ceiling',(0,2,2.85),(6,7,.12),white,1)
box('back skirting',(0,3.412,.055),(6,.045,.11),silver,1)
# Door and glazed tall insert
box('door frame',(-1.04,3.405,1.10),(1.14,.065,2.20),silver,8)
box('blue door',(-1.04,3.35,1.075),(1.04,.07,2.13),blue,8)
box('narrow gold window surround',(-.89,3.302,1.18),(.29,.021,1.53),gold,8)
box('grey door inset',(-.89,3.285,1.18),(.235,.012,1.47),glass,8)
box('handle plate',(-.64,3.28,1.0),(.05,.025,.16),silver,8)
rod('door handle',(-.64,3.23,1.02),(-.78,3.23,1.02),.013,silver,8)
box('switch',(-.39,3.39,1.0),(.075,.025,.09),white,20)
# Built-in storage beneath bookcase
box('cabinet carcass',(.47,3.19,.43),(1.86,.48,.86),wood,3)
for x in [-.22,.25,.72,1.19]:
 box('cabinet door',(x,2.936,.435),(.455,.025,.82),wood,3,.006)
 rod('cabinet knob',(x+.15,2.92,.72),(x+.15,2.88,.72),.019,silver,3)
# open shelving, backs and vertical divisions
box('bookcase backing',(.47,3.408,1.79),(1.88,.025,1.85),white,10)
for x in [-.49,.43,1.41]: box('bookcase upright',(x,3.18,1.79),(.045,.46,1.85),white,10)
for h in [.87,1.28,1.70,2.12,2.55,2.73]: box('shelf',(.46,3.16,h),(1.92,.49,.035),white,10)
bookm=[mat('book '+str(i),c) for i,c in enumerate([(.06,.26,.35),(.12,.38,.45),(.14,.22,.24),(.6,.59,.49),(.53,.17,.2),(.18,.24,.45),(.76,.76,.7),(.25,.42,.32),(.6,.42,.12)])]
for lo,hi in [(-.44,.39),(.47,1.36)]:
 for h in [.9,1.31,1.73,2.15,2.58]:
  x=lo+.02
  while x<hi-.05:
   w=random.uniform(.035,.08); hh=random.uniform(.24,.35)
   box('book spine',(x+w/2,3.02,h+hh/2),(w-.006,.28,hh),random.choice(bookm),20,.002)
   if random.random()<.45: box('spine label',(x+w/2,2.875,h+.055),(w*.8,.004,.025),paper,20)
   x+=w+random.choice([0,0,.012,.025])
# Meeting table
box('large maple meeting table',(1.02,1.65,.755),(1.63,2.38,.065),tabletop,7,.025)
for x in [.32,1.73]:
 for d in [.61,2.66]: box('table metal leg',(x,d,.36),(.065,.065,.72),silver,7,.008)
# Chairs local geometry rotated in horizontal room plane

def chair(n,x,d,ang,color):
 ca=math.cos(ang); sa=math.sin(ang)
 def t(v):
  a,b,h=v; return (x+ca*a-sa*b,d+sa*a+ca*b,h)
 def cb(label,c,s,m):
  o=box(n+label,(0,0,0),s,m,5,.025 if m==color else .006)
  # rebuild local corners to rotate before camera transformation
  a,b,e=[v/2 for v in s]
  for vert,(i,j,k) in zip(o.data.vertices,[(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]): vert.co=P(t((c[0]+i*a,c[1]+j*b,c[2]+k*e)))
  return o
 cb(' seat',(0,0,.455),(.47,.44,.075),color)
 cb(' back',(0,.205,.73),(.47,.065,.47),color)
 for a in [-.205,.205]:
  for b in [-.17,.18]: rod(n+' leg',t((a,b,.04)),t((a,b,.44)),.018,black,5)
  rod(n+' back support',t((a,.19,.40)),t((a,.23,.89)),.016,black,5)
  rod(n+' arm',t((a*1.17,-.16,.65)),t((a*1.17,.21,.65)),.018,black,5)
  rod(n+' arm riser',t((a*1.17,-.13,.45)),t((a*1.17,-.13,.65)),.014,black,5)
chair('left back red',-.12,2.1,math.pi/2,red)
chair('left middle red',.0,1.32,math.pi/2,red)
chair('front red',.45,.46,0,red)
chair('far red',.75,3.0,0,red)
chair('right red',2.02,2.6,-math.pi/2,red)
chair('blue wall chair',-1.30,1.75,-math.pi/2,navy)
chair('blue near chair',-1.28,1.20,-math.pi/2,navy)
chair('red foreground',-1.25,-.18,0,red)
# Large television high at rear right
box('television outer frame',(1.64,3.005,1.99),(1.53,.10,.86),black,20,.018)
box('television dark screen',(1.64,2.947,2.0),(1.43,.015,.75),screen,20,.004)
box('television logo',(1.64,2.932,1.59),(.10,.006,.015),silver,20)
rod('TV pedestal',(1.65,3.07,.9),(1.65,3.07,1.58),.025,black,20)
# white storage bins below TV
for x in [1.48,1.83,2.17]:
 box('white bin',(x,3.03,.63),(.31,.36,.48),white,20,.035)
 box('white bin lid',(x,3.00,.89),(.34,.39,.08),paper,20,.03)
# tabletop objects
box('paper sheet',(1.2,2.18,.795),(.36,.30,.006),paper,20)
box('black remote',(1.56,1.25,.805),(.075,.24,.025),black,20,.009)
for k in range(7): box('remote button',(1.56,1.17+k*.025,.821),(.042,.01,.004),silver,20,.002)
rod('cup',(.56,2.62,.79),(.56,2.62,.89),.052,paper,20)
# Coats and hanging stand at left edge
rod('coat stand',(-1.80,2.55,.05),(-1.80,2.55,1.85),.025,silver,20)
coat=mat('black coat',(.035,.038,.043)); beige=mat('beige coat',(.57,.54,.44))
box('hanging beige coat',(-1.83,2.54,1.13),(.25,.18,.82),beige,20,.07)
box('hanging black coat',(-1.67,2.54,1.30),(.30,.20,.79),coat,20,.065)
# Turn the table and associated chairs obliquely across the room.
def inv(v):
 xx=cr*v.x-sr*v.y; yy=sr*v.x+cr*v.y
 dd=-sp*yy+cp*v.z; hh=1.46-(cp*yy+sp*v.z)
 return xx,dd,hh
for ob in list(bpy.context.scene.objects):
 if ob.type!='MESH': continue
 name=ob.name
 moving=(ob.get('semantic_id')==7 or name.startswith(('left back red','left middle red','front red','far red','right red','paper sheet','black remote','remote button','cup')))
 tv=name.startswith(('television','TV pedestal'))
 shelving=name.startswith(('bookcase','shelf','book spine','spine label','cabinet'))
 if moving or tv or shelving:
  # bake existing transforms before modifying target-space mesh vertices
  M=ob.matrix_world.copy()
  for ve in ob.data.vertices:
   x,d,h=inv(M@ve.co)
   if moving:
    dx=x-.20; dd=d-2.84; a=.24
    x=.20+math.cos(a)*dx-math.sin(a)*dd
    d=2.84+math.sin(a)*dx+math.cos(a)*dd
   if tv: x-=.35; h-=.40
   if shelving: x+=.22
   ve.co=P((x,d,h))
  ob.matrix_world.identity()

# Illumination
world=bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.75,.78,1); world.node_tree.nodes['Background'].inputs[1].default_value=.28
for name,loc,power,size in [('ceiling light',(0,1.8,2.68),70,2.8),('front fill',(-1,.1,2.35),40,2.2)]:
 bpy.ops.object.light_add(type='AREA',location=P(loc)); o=bpy.context.object; o.name=name; o.data.energy=power; o.data.shape='DISK'; o.data.size=size; direction=Vector(P((loc[0],loc[1],0)))-o.location; o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
