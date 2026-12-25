import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(8)
R=Vector((.974,-.222,.035)); R.normalize()
U=Vector((-.205,-.94,-.273)); U= (U-R*U.dot(R)).normalized()
D=R.cross(U)*-1
# room coordinates: x right, d forward, h up
B=__import__('mathutils').Matrix(((R.x,D.x,U.x),(R.y,D.y,U.y),(R.z,D.z,U.z)))
def pos(x,d,h): return R*x+D*d+U*h
def mat(n,c,rough=.65):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough; return m
wall=mat('warm white plaster',(.65,.645,.61)); white=mat('off white shelving',(.78,.80,.76)); wood=mat('honey maple',(.67,.46,.23)); top=mat('light maple tabletop',(.66,.46,.22)); blue=mat('blue painted door',(.014,.065,.25)); frame=mat('grey metal',(.38,.41,.41),.35); glass=mat('frosted inset',(.33,.40,.44)); red=mat('crimson upholstered chairs',(.34,.009,.024)); navy=mat('navy upholstered chairs',(.018,.035,.105)); black=mat('black metal',(.018,.022,.023),.3); screen=mat('dark glossy television',(.009,.014,.020),.16); paper=mat('paper',(.92,.92,.86)); silver=mat('chrome',(.58,.60,.60),.22)
floor=mat('blue grey carpet',(.18,.22,.26)); nt=floor.node_tree; p=nt.nodes.get('Principled BSDF'); noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=160; noise.inputs['Detail'].default_value=2; ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.115,.145,.18,1); ramp.color_ramp.elements[1].color=(.26,.30,.34,1);nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
def box(n,loc,size,m,sem,bev=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos(*loc)); o=bpy.context.object;o.name=n;o.rotation_euler=B.to_euler();o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);o['semantic_id']=sem
 if bev: mod=o.modifiers.new('soft edges','BEVEL');mod.width=bev;mod.segments=3;o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def rod(n,a,b,r,m,sem):
 a=pos(*a);b=pos(*b);bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=(b-a).length,location=(a+b)/2);o=bpy.context.object;o.name=n;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(m);o['semantic_id']=sem;return o
F=-1.45; back=3.65
box('floor',(0,2,F-.04),(7,8,.08),floor,2)
box('back wall',(0,back+.08,.15),(7,.16,3.2),wall,1)
box('left wall',(-2.0,1,.15),(.13,5.5,3.2),wall,1)
box('ceiling',(0,2,1.7),(7,7,.12),wall,1)
box('baseboard',(0,back-.025,F+.045),(6,.045,.09),frame,1)
# blue door and narrow frosted window
box('door jamb',(-1.00,back-.045,-.29),(.98,.10,2.06),frame,8)
box('blue door',(-1.00,back-.109,-.31),(.88,.065,1.98),blue,8)
box('window brass edging',(-.84,back-.151,-.25),(.30,.025,1.54),wood,8)
box('frosted narrow window',(-.84,back-.17,-.25),(.247,.018,1.48),glass,8)
box('handle plate',(-.65,back-.17,-.41),(.06,.028,.18),silver,8)
rod('door handle',(-.65,back-.22,-.38),(-.81,back-.22,-.38),.015,silver,8)
box('light switch',(-.49,back-.04,-.37),(.09,.018,.10),white,20)
# storage bookcase lower cupboards
for i in range(3):
 x=-.055+i*.53
 box('wood cabinet door',(x,back-.27,F+.43),(.52,.085,.84),wood,3,.008)
 rod('cabinet knob',(x+.16,back-.33,F+.69),(x+.16,back-.37,F+.69),.022,silver,3)
box('cupboard top',(.47,back-.15,F+.87),(1.65,.48,.055),wood,3)
for x in [-.35,.48,1.31]: box('bookcase upright',(x+.18,back-.18,.60),(.045,.43,1.80),white,10)
for h in [-.56,-.02,.50,1.04,1.58]: box('bookcase shelf',(.66,back-.18,h),(1.70,.46,.045),white,10)
box('bookcase back',(.66,back+.005,.51),(1.7,.035,2.1),white,10)
bookcols=[(.03,.24,.31),(.03,.32,.40),(.10,.18,.31),(.30,.34,.33),(.60,.64,.59),(.64,.46,.16),(.29,.08,.12),(.08,.34,.24)]
bm=[mat('book color'+str(i),c) for i,c in enumerate(bookcols)]
for row,h in enumerate([-.535,.005,.525,1.065]):
 for col in range(2):
  x=-.12+col*.83
  while x<.61+col*.83:
   w=random.uniform(.035,.075); ht=random.uniform(.29,.46)
   box('book',(x+w/2,back-.20,h+ht/2),(w-.007,.29,ht),random.choice(bm),10,.002)
   if random.random()<.5:box('book spine label',(x+w/2,back-.352,h+.06),(w*.7,.003,.025),paper,10)
   x+=w
# table, extending out of foreground
box('conference tabletop',(1.02,1.43,F+.76),(1.51,2.60,.055),top,7,.025)
for x in [.36,1.68]:
 for d in [.28,2.58]:rod('table legs',(x,d,F+.73),(x,d,F+.03),.034,frame,7)
# chairs mesh built in local xy plan; back toward vector away from table
def chair(n,x,d,angle,m,arms=True):
 # coordinates local a sideways, b toward rear
 ca=math.cos(angle);sa=math.sin(angle)
 def t(a,b,h):return (x+ca*a-sa*b,d+sa*a+ca*b,h)
 def cb(label,a,b,h,siz,ma,be=.0):
  o=box(n+label,t(a,b,h),siz,ma,5,be); o.rotation_euler=(B@__import__('mathutils').Matrix.Rotation(angle,3,'Z')).to_euler();return o
 cb(' seat',0,0,F+.47,(.46,.45,.075),m,.045)
 cb(' back',0,.22,F+.76,(.46,.075,.50),m,.045)
 for a in [-.195,.195]:
  for b in [-.16,.17]: rod(n+' leg',t(a,b,F+.46),t(a*1.15,b*1.22,F+.02),.016,black,5)
  rod(n+' back rail',t(a,.20,F+.35),t(a,.235,F+.96),.014,black,5)
  if arms:
   rod(n+' arm',t(a*1.25,-.18,F+.67),t(a*1.25,.22,F+.67),.018,black,5)
   rod(n+' arm support',t(a*1.25,-.15,F+.47),t(a*1.25,-.15,F+.66),.012,black,5)
chair('far red chair',.80,3.04,0,red,False)
chair('left red chair',.04,2.20,math.pi/2,red)
chair('middle red chair',.04,1.32,math.pi/2,red)
chair('near red chair',.08,.45,math.pi/2,red)
chair('right red chair',1.92,2.32,-math.pi/2,red)
chair('blue wall chair',-1.24,1.40,math.pi/2,navy)
chair('blue wall chair',-1.24,2.03,math.pi/2,navy,False)
chair('foreground red chair',-1.45,.15,math.pi/2,red)
# television on rear right
box('television outer bezel',(1.65,3.13,.83),(1.65,.105,.95),black,20,.025)
box('television glass',(1.65,3.067,.84),(1.53,.012,.83),screen,20,.008)
box('television lower logo',(1.65,3.052,.387),(.08,.006,.013),silver,20)
rod('TV pedestal',(1.65,3.22,-.8),(1.65,3.22,.42),.037,black,20)
# three white waste sorting bins under TV
for i in range(3):
 x=1.20+i*.32
 box('white recycling bin',(x,3.15,F+.39),(.29,.37,.76),white,20,.04)
 box('bin lid',(x,3.13,F+.79),(.31,.39,.10),paper,20,.035)
 box('bin opening',(x,3.055,F+.833),(.19,.17,.014),frame,20,.014)
# tabletop accessories
box('paper sheet',(1.13,2.35,F+.793),(.30,.30,.003),paper,20)
box('remote control',(1.40,1.53,F+.809),(.065,.23,.025),black,20,.012)
for a in range(3):
 for b in range(5):box('remote button',(1.38+a*.018,1.45+b*.026,F+.825),(.009,.012,.004),frame,20,.002)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.046,depth=.085,location=pos(.66,2.79,F+.825));o=bpy.context.object;o.rotation_euler=U.to_track_quat('Z','Y').to_euler();o.data.materials.append(paper);o['semantic_id']=20
# coat hanging near left door
coat=mat('black coat',(.028,.031,.034)); cream=mat('beige coat',(.52,.49,.40))
box('wall coat rack',(-1.89,2.94,.22),(.10,.57,.09),wood,20)
for d,ma,hh in [(2.88,coat,.08),(2.65,cream,-.05)]:
 box('hanging coat',(-1.69,d,hh),(.20,.36,.88),ma,20,.06)
 rod('coat sleeve',(-1.68,d-.15,hh+.32),(-1.65,d-.26,hh-.23),.085,ma,20)
# lighting
world=bpy.data.worlds.new('room ambient');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.73,.77,.82,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
bpy.ops.object.light_add(type='AREA',location=pos(-.2,1.7,1.48));o=bpy.context.object;o.data.energy=125;o.data.shape='DISK';o.data.size=3.0;o.rotation_euler=(-U).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=pos(.5,-.5,.4));o=bpy.context.object;o.data.energy=45;o.data.size=2.5;o.rotation_euler=D.to_track_quat('-Z','Y').to_euler()

# Position the conference furniture obliquely to the rear storage wall.
from mathutils import Matrix
turn=Matrix.Rotation(math.radians(14),3,'Z')
worldturn=B@turn@B.inverted()
def rotate_group(obj,pivot):
    pivot=pos(*pivot)
    obj.location=pivot+worldturn@(obj.location-pivot)
    obj.rotation_euler=(worldturn@obj.rotation_euler.to_matrix()).to_euler()
for obj in list(bpy.data.objects):
    if obj.type!='MESH': continue
    n=obj.name
    if n.startswith(('conference tabletop','table legs','paper sheet','remote')):
        rotate_group(obj,(.265,2.73,F+.76))
        pivot=pos(.265,2.73,F+.76)
        extra=B@Matrix.Rotation(math.radians(-7),3,'Z')@B.inverted()
        obj.location=pivot+extra@(obj.location-pivot)
        obj.rotation_euler=(extra@obj.rotation_euler.to_matrix()).to_euler()
    elif n.startswith(('left red chair','middle red chair','near red chair')):
        rotate_group(obj,(.04,2.20,F))
        if n.startswith('near red chair'): obj.location += pos(.43,-.12,0)
        elif n.startswith('middle red chair'): obj.location += pos(.22,-.08,0)
        else: obj.location += pos(.12,0,0)
    elif n.startswith('far red chair'):
        rotate_group(obj,(.265,2.73,F))
    elif n.startswith('television'):
        obj.location += pos(.16,0,-.55)
    elif n.startswith('TV pedestal'):
        obj.location += pos(.16,0,-.28)
    elif n.startswith(('white recycling bin','bin lid','bin opening')):
        obj.location += pos(.05,0,-.10)

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
