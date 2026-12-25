import bpy, math, json, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(4)
W,H=1280,720; f=960
json.dump({'K_rgb':[[f,0,640],[0,f,360],[0,0,1]]},open('camera_estimate.json','w'))
N=Vector((0,-.52,-.854)); X=Vector((1,0,0)); Y=Vector((0,.854,-.52)); O=Vector((0,0,.91))
def mat(name,c,rough=.5):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1); bs.inputs['Roughness'].default_value=rough; return m
teal=mat('green felt',(.014,.235,.215),.95); white=mat('paper white',(.84,.88,.86)); yellow=mat('yellow print',(.95,.73,.025)); blue=mat('navy ink',(.012,.07,.19)); red=mat('red lacquer',(.40,.009,.013),.19); orange=mat('orange plastic',(.98,.29,.004),.29); black=mat('black packaging',(.015,.019,.019),.35); gold=mat('tin brass',(.53,.47,.20),.32); pink=mat('rose soap',(.78,.50,.49),.36); gray=mat('metal',(.5,.56,.56),.3)
def mesh(name,verts,faces,m,sid):
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(m); ob['semantic_id']=sid; return ob
def uv(u,v,h=0):
 r=Vector(((u-640)/f,(v-360)/f,1)); return r*((N.dot(O)+h)/N.dot(r))
def box(name,c,dx,dy,dz,m,sid,angle=0):
 a=X*math.cos(angle)+Y*math.sin(angle); b=-X*math.sin(angle)+Y*math.cos(angle)
 vs=[c+a*i*dx/2+b*j*dy/2+N*k*dz/2 for k in [-1,1] for j in [-1,1] for i in [-1,1]]
 ob=mesh(name,vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,sid); return ob
# table
box('teal tabletop',O+Y*(-.22)-N*.022,1.9,.92,.045,teal,0)
# subtle felt noise
nt=teal.node_tree; bs=nt.nodes.get('Principled BSDF'); tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=350; bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.18; bump.inputs['Distance'].default_value=.001; nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
# lower table front frame from image plane
for u0,u1,v0,v1,mm in [(62,1190,617,682,black),(80,1190,680,790,gray)]:
 vs=[uv(u0,v0,-.005),uv(u1,v0,-.005),uv(u1,v1,-.005),uv(u0,v1,-.005)]; mesh('table front',vs,[(0,1,2,3)],mm,0)
for u in range(90,1180,75):
 mesh('frame slats',[uv(u,680,-.009),uv(u+11,680,-.009),uv(u+11,790,-.009),uv(u,790,-.009)],[(0,1,2,3)],white,0)
def ell(name,c,scale,m,sid):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=c); ob=bpy.context.object; ob.name=name; ob.scale=scale; ob.data.materials.append(m); ob['semantic_id']=sid; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for p in ob.data.polygons:p.use_smooth=True
 return ob
def lathe(name,c,profile,m,sid,axis=N,A=X):
 B=axis.cross(A).normalized(); vs=[]; n=72
 for r,h in profile:
  for i in range(n):
   t=i*2*math.pi/n; vs.append(c+axis*h+r*(A*math.cos(t)+B*math.sin(t)))
 fs=[]
 for j in range(len(profile)-1):
  for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
 ob=mesh(name,vs,fs,m,sid)
 for p in ob.data.polygons:p.use_smooth=True
 return ob
# open orange cup
cp=uv(667,240,.018)
lathe('orange open cup',cp,[(0,0),(.047,0),(.052,.012),(.058,.122),(.062,.124),(.063,.130),(.058,.134),(.055,.127),(.049,.018),(0,.018)],orange,13)
# bowl shallow glossy red
bc=uv(967,499,.015)
lathe('red bowl',bc,[(0,0),(.050,0),(.073,.012),(.107,.035),(.130,.062),(.136,.074),(.134,.079),(.128,.078),(.121,.062),(.098,.036),(.067,.019),(0,.017)],red,7)
lemon=mat('lemon skin',(1,.75,.009),.64)
lc=uv(947,391,.088); ob=ell('lemon',lc,(.063,.045,.045),lemon,22); ob.rotation_euler[2]=-.25
for sign in [-1,1]:ell('lemon tip',lc+X*.057*sign,(.010,.014,.012),lemon,22)
# procedural fruit pores
for ma in [lemon]:
 nt=ma.node_tree; t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=160; b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.23; b.inputs['Distance'].default_value=.001; nt.links.new(t.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
fruit=mat('orange peel',(.81,.195,.035),.38); oc=uv(589,552,.057); ell('orange',oc,(.060,.057,.060),fruit,28)
nt=fruit.node_tree; t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=220; b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.3; b.inputs['Distance'].default_value=.0012; nt.links.new(t.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
# soap rounded waisted bar made stacked outline
c=uv(486,501,.024); a=(X*.84+Y*.54); bb=(-X*.54+Y*.84)
vs=[]; rings=[(-.019,.8),(-.012,1),(.012,1),(.023,.82)]
for h,s in rings:
 for i in range(64):
  t=2*math.pi*i/64; x=math.copysign(abs(math.cos(t))**.65,math.cos(t))*.037; y=math.copysign(abs(math.sin(t))**.65,math.sin(t))*.067; x*=1-.18*(1-abs(y)/.067); vs.append(c+a*x*s+bb*y*s+N*h)
fs=[tuple(range(63,-1,-1)),tuple(range(192,256))]
for j in range(3):
 for i in range(64):fs.append((j*64+i,j*64+(i+1)%64,(j+1)*64+(i+1)%64,(j+1)*64+i))
ob=mesh('pink soap',vs,fs,pink,41); mod=ob.modifiers.new('rounded','BEVEL');mod.width=.005;mod.segments=3
# textured printed boxes via opaque planar panels and text
# planar quadrilateral given image boundaries at fixed height
def panel(name,pts,h,m,sid):return mesh(name,[uv(u,v,h) for u,v in pts],[(0,1,2,3)],m,sid)
def text(name,body,pos,size,ma,sid,right=X,up=-Y):
 cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.size=size;cu.extrude=.00003;cu.align_x='CENTER'; ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.location=pos; ob.rotation_euler=__import__('mathutils').Matrix(((right.x,up.x,N.x),(right.y,up.y,N.y),(right.z,up.z,N.z))).to_euler();ob.data.materials.append(ma);ob['semantic_id']=sid;return ob
# sugar box face
pts=[(318,133),(505,252),(298,502),(139,412)]; top=[uv(u,v,.065) for u,v in pts]; bot=[p-N*.060 for p in top]
mesh('sugar box',top+bot,[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(4,7,6,5)],white,8)
panel('yellow sugar panel',[(243,247),(421,359),(298,501),(140,412)],.0656,yellow,8)
panel('recipe white',[(246,268),(397,365),(290,482),(153,409)],.0661,white,8)
r=(top[1]-top[0]).normalized(); up=(top[0]-top[3]).normalized()
text('brand','Domino',uv(368,256,.067),.034,blue,8,r,up);text('sugar','S U G A R',uv(358,283,.067),.014,blue,8,r,up); text('sub','PURE CANE GRANULATED',uv(343,301,.067),.005,blue,8,r,up)
text('recipe','FROZEN MOCHA LATTE PARFAIT',uv(309,323,.067),.007,blue,8,r,up)
for i in range(18):
 text('recipe fine print','Mix sugar and cream   Stir well and serve',uv(277-i*3,347+i*6,.067),.0033,blue,8,r,up)
# spam rounded can
sp=uv(625,367,.036); ang=-.22
ob=box('Spam tin',sp,.155,.178,.062,gold,10,ang); bevel=ob.modifiers.new('rounded tin corners','BEVEL');bevel.width=.012;bevel.segments=5
# face matches cover
panel('Spam blue label',[(539,275),(688,251),(725,434),(577,464)],.070,blue,10)
panel('food picture background',[(603,326),(688,302),(717,433),(643,450)],.071,mat('food background',(.43,.34,.17)),10)
# sandwich relief illustration
bun=mat('bun',(.65,.43,.20)); meat=mat('ham',(.62,.25,.18)); cheese=mat('cheese',(1,.65,.08))
for u,v,sx,sy,ma in [(648,375,.028,.055,bun),(671,373,.020,.059,meat),(681,372,.009,.05,cheese),(694,369,.012,.054,meat)]:
 ell('sandwich printed shape',uv(u,v,.073),(sx,sy,.002),ma,10)
r2=(uv(588,442,.074)-uv(554,309,.074)).normalized(); up2=(uv(681,300,.074)-uv(554,309,.074)).normalized();text('SPAM','SPAM',uv(588,410,.078),.039,yellow,10,-r2,up2)
for i in range(4):text('can small print','Nutrition Facts  180',uv(605,276+i*7,.073),.0045,white,10)
# foreground long cylindrical snack can, laid on table
p0=uv(724,500,.055); p1=uv(764,822,.055); axis=(p1-p0).normalized(); length=(p1-p0).length
lathe('Pringles red can',p0,[(0,0),(.059,0),(.061,.004),(.061,length), (0,length)],red,10,axis,X)
lathe('can silver rim',p0,[(.059,-.002),(.062,0),(.062,.005),(.059,.007)],gray,10,axis,X)
text('Pringles','Pringles',uv(783,693,.119),.027,yellow,10,Y,X)
panel('nutrition label',[(658,650),(716,632),(746,720),(661,720)],.116,white,10)
for i in range(10):text('tiny label','Nutrition  Calories 150',uv(694,657+i*6,.117),.0035,black,10)
# tall orange black squeeze tube lying lengthwise
p=[(860,-38),(982,-18),(908,316),(759,302)]
top=[uv(u,v,.035) for u,v in p];mesh('squeeze tube',top+[v-N*.045 for v in top],[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],black,42)
panel('orange tube label',[(855,36),(963,57),(919,245),(797,203)],.036,mat('burnt orange label',(.78,.23,.046)),42)
panel('white barcode',[(854,61),(878,70),(852,151),(832,140)],.037,white,42)
for i in range(13):panel('barcode ink',[(852-i*.5,75+i*4),(869-i*.5,80+i*4),(868-i*.5,82+i*4),(851-i*.5,77+i*4)],.038,black,42)
for i in range(16):text('tube tiny text','CREAM  natural formula',uv(902-i*2.7,80+i*9,.038),.004,white,42)
# toy zebra body and limbs with procedural stripes
zeb=mat('zebra ivory',(.80,.83,.78),.57);nt=zeb.node_tree; tx=nt.nodes.new('ShaderNodeTexNoise');tx.inputs['Scale'].default_value=15; wave=nt.nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=3;wave.inputs['Distortion'].default_value=4;wave.inputs['Detail Scale'].default_value=1.6; ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.43;ramp.color_ramp.elements[0].color=(.012,.018,.018,1);ramp.color_ramp.elements[1].position=.52;ramp.color_ramp.elements[1].color=(.87,.88,.80,1);nt.links.new(wave.outputs['Color'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],nt.nodes.get('Principled BSDF').inputs['Base Color'])
def rod(name,a,b,r,ma,sid,r2=None):
 axis=(b-a).normalized(); aa=axis.cross(Vector((0,0,1))).normalized()
 if aa.length<.1:aa=X
 return lathe(name,a,[(0,0),(r,0),(r if r2 is None else r2,(b-a).length),(0,(b-a).length)],ma,sid,axis,aa)
ell('zebra torso',uv(359,553,.036),(.032,.059,.028),zeb,47)
rod('zebra neck',uv(334,570,.04),uv(308,633,.062),.019,zeb,47,.012)
ell('zebra head',uv(323,650,.057),(.024,.016,.014),zeb,47)
for u,v,u2,v2 in [(342,527,385,468),(364,530,426,475),(348,568,315,600),(377,550,412,515)]:rod('zebra leg',uv(u,v,.034),uv(u2,v2,.018),.008,zeb,47,.005)
for u in [307,322]:rod('zebra ears',uv(u,648,.066),uv(u-9,670,.067),.006,zeb,47,.001)
ell('eye',uv(332,646,.073),(.003,.003,.003),black,47)
# small brown dragon figurine
brown=mat('brown toy',(.23,.20,.135),.85)
ell('dragon torso',uv(512,169,.035),(.026,.045,.027),brown,15)
rod('dragon neck',uv(524,142,.04),uv(537,88,.055),.016,brown,15,.010)
ell('dragon head',uv(537,81,.055),(.012,.022,.013),brown,15)
rod('dragon tail',uv(504,192,.02),uv(485,216,.012),.012,brown,15,.002)
for u,v,u2,v2 in [(515,136,478,134),(536,129,549,159),(505,175,484,199),(526,178,529,195)]:rod('dragon limbs',uv(u,v,.04),uv(u2,v2,.016),.008,brown,15,.004)
# lighting
world=bpy.data.worlds.new('World');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.55,.61,.62,1);world.node_tree.nodes['Background'].inputs[1].default_value=.45
bpy.ops.object.light_add(type='AREA',location=(-.4,-.45,.2));bpy.context.object.data.energy=4;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=.55;bpy.context.object.rotation_euler=(Vector((0,0,.9))-bpy.context.object.location).to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
