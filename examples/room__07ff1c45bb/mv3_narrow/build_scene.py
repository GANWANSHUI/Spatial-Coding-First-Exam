import bpy, math, random
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(9)
R=Vector((.9848,-.17365,0)); D=Vector((.1686,.9562,.239)); F=R.cross(D).normalized(); D=F.cross(R).normalized(); O=D*1.29
M=Matrix(((R.x,F.x,-D.x),(R.y,F.y,-D.y),(R.z,F.z,-D.z)))
offset=0
def pos(p): return O+R*p[0]+F*(p[1]+offset)-D*p[2]
def mat(n,c,rough=.65):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1); bs.inputs['Roughness'].default_value=rough; return m
white=mat('warm white plaster',(.79,.78,.735)); grey=mat('grey metal',(.32,.36,.39)); blue=mat('cobalt door',(.012,.065,.29)); wood=mat('pale birch',(.67,.45,.22)); tablemat=mat('maple table',(.73,.54,.28)); black=mat('black tubular steel',(.018,.021,.023),.3); red=mat('red woven upholstery',(.40,.012,.025)); navy=mat('navy upholstery',(.019,.035,.10)); shelfmat=mat('ivory shelf frame',(.72,.76,.69)); screen=mat('dark screen',(.006,.009,.017),.16); silver=mat('chrome',(.58,.61,.61),.22); glass=mat('frosted door pane',(.29,.34,.37)); paper=mat('white paper',(.94,.94,.9)); carpet=mat('blue grey carpet',(.23,.28,.32))
# fine irregular carpet coloration
nt=carpet.node_tree; bs=nt.nodes.get('Principled BSDF'); tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=150; tex.inputs['Detail'].default_value=2; ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.14,.18,.22,1); ramp.color_ramp.elements[1].color=(.32,.37,.40,1); nt.links.new(tex.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
nt=tablemat.node_tree; bs=nt.nodes.get('Principled BSDF'); tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=4; tex.inputs['Detail'].default_value=2; coord=nt.nodes.new('ShaderNodeTexCoord'); mapping=nt.nodes.new('ShaderNodeVectorMath'); mapping.operation='MULTIPLY'; mapping.inputs[1].default_value=(5,60,5); nt.links.new(coord.outputs['Generated'],mapping.inputs[0]); nt.links.new(mapping.outputs[0],tex.inputs[0]); ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.67,.44,.18,1); ramp.color_ramp.elements[1].color=(.78,.59,.31,1); nt.links.new(tex.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
def box(n,p,s,ma,sem,bevel=0,rz=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos(p)); ob=bpy.context.object; ob.name=n; ob.dimensions=s; ob.rotation_euler=(M@Matrix.Rotation(rz,3,'Z')).to_euler(); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); ob.data.materials.append(ma); ob['semantic_id']=sem
 if bevel: mod=ob.modifiers.new('soft edges','BEVEL'); mod.width=bevel; mod.segments=3; ob.modifiers.new('weighted normals','WEIGHTED_NORMAL')
 return ob
def rod(n,a,b,r,ma,sem):
 a=pos(a); b=pos(b); bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=(b-a).length,location=(a+b)/2); ob=bpy.context.object; ob.name=n; ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); ob.data.materials.append(ma); ob['semantic_id']=sem; return ob
offset=.80
box('floor',(0,1.6,-.06),(6,7,.12),carpet,2)
box('rear wall',(0,3.1,1.5),(5.2,.15,3),white,1); box('left wall',(-1.98,1.4,1.5),(.14,3.5,3),white,1); box('right wall',(2.35,1.5,1.5),(.12,3.3,3),white,1); box('ceiling',(0,1.5,2.85),(5,4,.1),white,1)
box('rear skirting',(0,2.997,.055),(4.7,.035,.11),grey,1)
# blue door and trim
box('door frame',(-1.14,2.98,1.04),(1.16,.075,2.16),grey,8)
box('blue door',(-1.14,2.923,1.025),(1.055,.055,2.05),blue,8)
box('gold window rim',(-.93,2.884,1.13),(.29,.028,1.47),wood,8)
box('obscure glass insert',(-.93,2.865,1.13),(.245,.014,1.415),glass,8)
box('handle plate',(-.70,2.869,.98),(.055,.02,.17),silver,8,.008); rod('door handle',(-.70,2.82,1.02),(-.86,2.82,1.02),.013,silver,8)
for z in [.25,1.06,1.81]: box('hinge',(-1.665,2.88,z),(.025,.02,.085),silver,8)
for z in [.22,1.05]: box('switch',(-.43,2.982,z),(.09,.03,.085),paper,20,.008)
# cabinetry
box('cabinet plinth',(.48,2.74,.045),(1.58,.42,.09),shelfmat,3)
box('cabinet body',(.48,2.76,.43),(1.62,.43,.78),wood,3)
for x in [-.13,.27,.67,1.07]:
 box('birch cabinet door',(x,2.528,.43),(.392,.035,.74),wood,3,.006); rod('knob',(x+.10,2.50,.67),(x+.10,2.47,.67),.018,silver,3)
box('shelf back',(.48,2.985,1.67),(1.64,.035,1.72),shelfmat,10)
for x in [-.34,.48,1.30]: box('bookcase upright',(x,2.755,1.68),(.036,.49,1.77),shelfmat,10)
for z in [.83,1.23,1.64,2.04,2.47]: box('bookcase shelf',(.48,2.755,z),(1.67,.49,.032),shelfmat,10)
bookm=[mat('book'+str(i),c) for i,c in enumerate([(.08,.23,.30),(.1,.32,.43),(.24,.36,.38),(.49,.12,.19),(.7,.72,.64),(.16,.18,.22),(.19,.38,.27),(.64,.45,.16),(.25,.3,.52)])]
for row,z in enumerate([.85,1.25,1.66,2.06]):
 for col in range(2):
  x=-.29+col*.82
  while x<.40+col*.82:
   w=random.uniform(.027,.065); h=random.uniform(.24,.355)
   box('book spine',(x+w/2,2.72,z+h/2),(w,.28,h),random.choice(bookm),20,.002)
   if random.random()<.5: box('spine label',(x+w/2,2.575,z+.055),(w*.82,.003,.018),paper,20)
   x+=w+.008
# table
offset=0
box('conference tabletop',(.87,1.32,.76),(1.53,1.84,.055),tablemat,7,.035)
for x in [.20,1.54]:
 for y in [.49,2.08]: rod('table leg',(x,y,.05),(x,y,.735),.028,grey,7)
# chairs local x width, y toward front

def chair(n,x,y,ang,ma,arms=True):
 def p(a,b,c): return (x+a*math.cos(ang)-b*math.sin(ang),y+a*math.sin(ang)+b*math.cos(ang),c)
 def cb(name,a,b,c,sz,material,bev=0): return box(n+name,p(a,b,c),sz,material,5,bev,ang)
 cb(' seat',0,0,.455,(.47,.45,.085),ma,.045)
 cb(' back',0,-.225,.70,(.48,.075,.40),ma,.045)
 for a in [-.205,.205]:
  for b in [-.185,.185]: rod(n+' leg',p(a,b,.03),p(a,b,.435),.014,black,5)
  rod(n+' back support',p(a,-.2,.31),p(a,-.25,.85),.013,black,5)
  if arms:
   rod(n+' arm upright',p(a,.15,.47),p(a,.12,.67),.014,black,5); rod(n+' armrest',p(a,-.23,.67),p(a,.13,.67),.018,black,5)
chair('red left far',.07,1.69,-math.pi/2,red)
chair('red left middle',.23,1.12,-math.pi/2,red)
chair('red near',.48,.64,-math.pi/2,red)
chair('far head',.76,2.43,math.pi,red,False)
chair('right far',1.98,1.85,math.pi/2,red)
chair('blue visitor1',-1.15,1.20,-math.pi/2,navy,False)
chair('blue visitor2',-1.15,1.77,-math.pi/2,navy,False)
chair('partial red',-1.04,-.48,0,red)
# large TV face hanging at upper right
offset=.5
box('TV case',(1.43,2.42,1.86),(1.48,.10,.85),black,20,.025)
box('TV display',(1.43,2.361,1.86),(1.405,.012,.775),screen,20,.005)
box('TV logo',(1.43,2.349,1.455),(.055,.003,.008),silver,20)
rod('TV stand',(1.43,2.48,.18),(1.43,2.48,1.53),.035,grey,20)
box('TV stand foot',(1.43,2.45,.10),(.8,.45,.06),grey,20,.02)
# pale nested plastic chairs under monitor
for x in [1.22,1.52,1.82]:
 box('stacked white chair back',(x,2.35,.98),(.28,.16,.34),paper,5,.065)
 box('white chair seat',(x,2.26,.83),(.30,.35,.10),paper,5,.04)
 for yy in [2.16,2.4]: rod('white chair leg',(x,yy,.10),(x,yy,.84),.014,silver,5)
# tabletop paper and remote
offset=0
box('paper sheets',(1.19,1.60,.795),(.34,.26,.006),paper,20,0,.15)
box('remote control',(1.35,.78,.805),(.18,.055,.023),black,20,.01,-.2)
for i in range(6): box('remote button',(1.29+i*.022,.78,.82),(.012,.025,.004),grey,20,.003,-.2)
# mug on far end
bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.047,depth=.073,location=pos((.65,2.12,.825))); ob=bpy.context.object; ob.rotation_euler=M.to_euler(); ob.data.materials.append(paper); ob['semantic_id']=20
coffee=mat('coffee',(.09,.045,.02)); bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.038,depth=.002,location=pos((.65,2.12,.863))); ob=bpy.context.object; ob.rotation_euler=M.to_euler(); ob.data.materials.append(coffee); ob['semantic_id']=20
# coat rack and hanging coats beside door
offset=.8
rod('coat pole',(-1.84,2.54,.04),(-1.84,2.54,1.87),.018,silver,20)
coat=mat('beige coat',(.56,.52,.40)); darkcoat=mat('black coat',(.025,.027,.027)); bag=mat('red bag',(.60,.025,.018))
box('beige coat',(-1.86,2.51,1.12),(.28,.12,1.0),coat,20,.05)
box('black coat',(-1.72,2.47,1.30),(.25,.18,.84),darkcoat,20,.06,-.11)
box('red bag',(-1.92,2.39,1.65),(.23,.18,.26),bag,20,.06)
# Rotate the meeting group to match the diagonal layout of the table.
offset=0
pivot=pos((.10,2.10,0))
rot=M @ Matrix.Rotation(.49,3,'Z') @ M.inverted()
for ob in list(bpy.context.scene.objects):
 if ob.type!='MESH': continue
 if (ob.name.startswith(('conference tabletop','table leg','red left','red near','far head','right far','paper sheets','remote control','remote button'))):
  ob.location=pivot+rot @ (ob.location-pivot)-F*.12
  ob.rotation_euler=(rot @ ob.rotation_euler.to_matrix()).to_euler()
# screen position and a visible remote on the table
for ob in bpy.context.scene.objects:
 if ob.type=='MESH' and ob.name.startswith(('TV case','TV display','TV logo')):
  ob.location += R*.09 + D*.07
box('remote on tabletop',(1.65,1.16,.805),(.19,.065,.024),black,20,.009,-.2)
for i in range(5):
 box('remote keys',(1.59+i*.023,1.16,.82),(.012,.025,.004),grey,20,.002)
# lighting
offset=0
world=bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.78,.82,1); world.node_tree.nodes['Background'].inputs[1].default_value=.32
for p,power,size in [((0,1.2,2.65),65,2.2),((-1,.2,2.25),35,1.8)]:
 bpy.ops.object.light_add(type='AREA',location=pos(p)); ob=bpy.context.object; ob.data.energy=power; ob.data.shape='DISK'; ob.data.size=size; ob.rotation_euler=D.to_track_quat('-Z','Y').to_euler()
bpy.context.scene.render.engine='CYCLES'
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
