import bpy, math, random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(5)
X=Vector((1,0,0)); Y=Vector((0,.925,-.38)); N=-X.cross(Y); O=Vector((0,0,.88))
fx=927.1697; fy=927.3669; cx=651.315; cy=349.621

def mat(name,color,rough=.5):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; return m
teal=mat('green teal felt',(.012,.14,.125),.92); white=mat('paper white',(.87,.91,.87)); yellow=mat('sugar yellow',(.95,.72,.025)); blue=mat('ink navy',(.018,.073,.20)); orange=mat('cup vivid orange',(1,.34,.006),.28); orangein=mat('cup inside',(.73,.23,.005),.42); red=mat('red glossy bowl',(.39,.009,.017),.15); canred=mat('red printed can',(.57,.015,.018),.33); black=mat('black packaging',(.014,.018,.021),.32); gold=mat('tin brass',(.61,.54,.25),.3); pink=mat('pink soap',(.9,.57,.60),.32); silver=mat('aluminium',(.65,.7,.68),.22); brown=mat('rhino brown grey',(.23,.22,.155)); dark=mat('dark details',(.015,.012,.009)); cream=mat('cream label',(.85,.83,.62)); bun=mat('hamburger bread',(.70,.45,.20)); meat=mat('pink ham',(.63,.28,.20)); lettuce=mat('lettuce',(.22,.38,.04)); lemonmat=mat('yellow lemon',(1,.71,.006),.46); orangemat=mat('orange fruit',(.84,.19,.025),.33)
# subtle micro relief on felt and fruit
for m,scale,strength in [(teal,330,.15),(lemonmat,170,.18),(orangemat,190,.14)]:
 nt=m.node_tree; p=nt.nodes.get('Principled BSDF'); tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=2; bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=.001; nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])
def point(u,v,h=0):return O+X*u+Y*v+N*h
def anchor(px,py,h=0):
 r=Vector(((px-cx)/fx,(py-cy)/fy,1)); t=(N.dot(O)+h)/N.dot(r); q=r*t-O-N*h; return Vector((q.dot(X),q.dot(Y),h))
def axes(a):
 a=math.radians(a); return X*math.cos(a)+Y*math.sin(a),-X*math.sin(a)+Y*math.cos(a)
def addmesh(name,vs,fs,m,sem):
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(vs,[],fs); mesh.update(); ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(m); ob['semantic_id']=sem; return ob
def box(name,c,size,m,sem,a=0,bevel=0):
 A,B=axes(a); C=point(*c); vs=[C+A*i*size[0]/2+B*j*size[1]/2+N*k*size[2]/2 for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]; ob=addmesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,sem)
 if bevel: mod=ob.modifiers.new('soft edges','BEVEL'); mod.width=bevel; mod.segments=4; ob.modifiers.new('normals','WEIGHTED_NORMAL')
 return ob
def ell(name,c,sz,m,sem,a=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=point(*c)); ob=bpy.context.object; ob.name=name; A,B=axes(a); from mathutils import Matrix; ob.rotation_euler=Matrix((A,-B,N)).transposed().to_euler(); ob.scale=sz; ob.data.materials.append(m); ob['semantic_id']=sem
 for f in ob.data.polygons:f.use_smooth=True
 return ob
def local(c,dx,dy,dh=0,a=0):
 aa=math.radians(a); return (c[0]+dx*math.cos(aa)-dy*math.sin(aa),c[1]+dx*math.sin(aa)+dy*math.cos(aa),c[2]+dh)
def txt(name,text,c,size,m,sem,a=0,align='CENTER'):
 cv=bpy.data.curves.new(name,'FONT'); cv.body=text; cv.align_x=align; cv.size=size; cv.extrude=.00007; ob=bpy.data.objects.new(name,cv); bpy.context.collection.objects.link(ob); A,B=axes(a); from mathutils import Matrix; ob.matrix_world=Matrix(((A.x,-B.x,N.x,0),(A.y,-B.y,N.y,0),(A.z,-B.z,N.z,0),(0,0,0,1))); ob.location=point(*c); ob.data.materials.append(m); ob['semantic_id']=sem; bpy.context.view_layer.objects.active=ob; ob.select_set(True); bpy.ops.object.convert(target='MESH'); ob.select_set(False); return ob
def lathe(name,c,profile,m,sem):
 vs=[]; ns=96
 for rad,h in profile:
  for j in range(ns):
   t=j*2*math.pi/ns
   if name=='orange cup':
    vs.append(point(*c)+X*(rad*1.18*math.cos(t))+Vector((0,.43,-.903))*(rad*1.18*math.sin(t))+Vector((0,-.903,-.43))*(h*1.34))
   else: vs.append(point(c[0]+rad*math.cos(t),c[1]+rad*math.sin(t),c[2]+h))
 fs=[]
 for i in range(len(profile)-1):
  for j in range(ns):fs.append((i*ns+j,i*ns+(j+1)%ns,(i+1)*ns+(j+1)%ns,(i+1)*ns+j))
 ob=addmesh(name,vs,fs,m,sem)
 for p in ob.data.polygons:p.use_smooth=True
 return ob
def rod(name,p1,p2,r,m,sem,r2=None):
 w1=point(*p1); w2=point(*p2); d=w2-w1; bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r if r2 is None else r2,depth=d.length,location=(w1+w2)/2); ob=bpy.context.object; ob.name=name; ob.rotation_euler=d.to_track_quat('Z','Y').to_euler(); ob.data.materials.append(m); ob['semantic_id']=sem
 for f in ob.data.polygons:f.use_smooth=True
 return ob
box('table', (0,-.42,-.018),(2,1.32,.035),teal,0)
box('black front frame',(0,.253,-.035),(1.10,.075,.065),black,0)
box('floor beyond table',(0,.70,-.12),(3,1,.04),mat('grey floor',(.57,.64,.60)),0)
for i in range(17):box('aluminum vertical slats',(-.52+i*.065,.295,-.12),(.045,.026,.19),silver,0,bevel=.003)
# sugar carton lying flat
c=anchor(321,306,.045); a=34
box('Domino sugar carton',c,(.18,.276,.065),white,8,a,.004)
top=(c[0],c[1],c[2]+.033)
box('yellow lower printing',local(top,0,.058,.0004,a),(.178,.152,.001),yellow,8,a)
box('white recipe panel',local(top,0,.064,.0012,a),(.157,.129,.001),white,8,a)
box('blue divider',local(top,0,-.018,.0015,a),(.179,.006,.001),blue,8,a)
txt('brand','Domino',local(top,0,-.073,.002,a),.033,blue,8,a)
txt('sugar','S U G A R',local(top,0,-.052,.002,a),.014,blue,8,a)
txt('pure','PURE CANE GRANULATED',local(top,0,-.038,.002,a),.006,blue,8,a)
txt('recipe','FROZEN MOCHA LATTE PARFAIT',local(top,0,.013,.002,a),.007,blue,8,a)
for k in range(22):
 line=' '.join(random.choice(['sugar','cream','mix','milk','and','stir','cup']) for j in range(random.randint(5,8)))
 txt('recipe text',line,local(top,-.070,.025+k*.0044,.002,a),.0033,blue,8,a,'LEFT')
# orange cup upright
c=anchor(666,267,0)
lathe('orange cup',c,[(0,0),(.043,0),(.047,.008),(.052,.105),(.057,.110),(.058,.115),(.053,.119),(.050,.114),(.047,.102),(.042,.010),(0,.010)],orange,13)
# spam tin
c=anchor(626,364,.041); a=-14
box('SPAM tin',c,(.131,.176,.068),gold,10,a,.016)
box('SPAM blue paper label',local(c,0,0,.035,a),(.117,.164,.003),blue,10,a,.009)
t=local(c,0,0,.038,a)
txt('SPAM title','SPAM',local(t,-.031,.065,.002,a),.036,yellow,10,a-90)
# stylized food photograph made of mesh components
box('bread base',local(t,.023,.018,.003,a),(.054,.114,.004),bun,10,a,.012)
box('lettuce fringe',local(t,.033,.016,.006,a),(.060,.111,.003),lettuce,10,a,.01)
box('ham slices',local(t,.023,.012,.008,a),(.047,.111,.003),meat,10,a,.008)
box('cheese',local(t,.010,.020,.010,a),(.014,.090,.002),yellow,10,a,.002)
ell('bread bun top',local(t,-.005,.019,.012,a),(.020,.052,.004),bun,10,a)
for k in range(40):
 dx=random.uniform(-.016,.016); dy=random.uniform(-.043,.043); ell('sesame',local(t,-.005+dx,.019+dy,.016,a),(.0009,.0016,.00035),cream,10,a)
for i in range(5):txt('tin small text','CLASSIC  SPAM  340g',local(t,-.045,-.058+i*.004,.003,a),.0038,white,10,a,'LEFT')
# red bowl
c=anchor(956,465,.025); c[2]=0
lathe('red ceramic bowl',c,[(0,.006),(.060,.006),(.072,.012),(.105,.027),(.131,.054),(.139,.072),(.139,.077),(.135,.081),(.130,.076),(.123,.057),(.101,.035),(.066,.018),(0,.018)],red,7)
l=anchor(948,387,.092); ell('lemon',l,(.057,.044,.040),lemonmat,22,-12)
ell('lemon end',local(l,.053,0,0,-12),(.009,.009,.009),lemonmat,22)
# fruit and soap
c=anchor(588,552,.056); ell('orange',c,(.057,.056,.055),orangemat,28)
ell('fruit stem',local(c,0,0,.054),(.006,.005,.001),brown,28)
c=anchor(488,500,.024)
# rounded pinched soap silhouette
vs=[]; fs=[]; rows=20; seg=64
for j in range(rows+1):
 v=-.064+.128*j/rows; w=.035*(1-.20*math.cos((v/.064)*math.pi/2)**2); taper=math.sqrt(max(.04,1-(abs(v)/.070)**6))
 for k in range(seg):
  q=k*2*math.pi/seg; cc=local(c,w*taper*math.cos(q),v,.022*math.sin(q),27); vs.append(point(*cc))
for j in range(rows):
 for k in range(seg):fs.append((j*seg+k,j*seg+(k+1)%seg,(j+1)*seg+(k+1)%seg,(j+1)*seg+k))
fs.extend([tuple(range(seg-1,-1,-1)),tuple(rows*seg+k for k in range(seg))]); ob=addmesh('pink soap bar',vs,fs,pink,41)
for p in ob.data.polygons:p.use_smooth=True
txt('soap emboss','Camay',local(c,0,.018,.023,27),.012,mat('soap lettering',(.83,.51,.53)),41,-63)
# orange black squeeze tube lying diagonally
c=anchor(866,144,.045); a=17
box('tube black sealed end',local(c,0,.106,0,a),(.108,.090,.036),black,42,a,.005)
box('orange squeeze tube',local(c,0,-.006,.006,a),(.101,.219,.052),mat('tube orange',(.83,.255,.07)),42,a,.018)
box('black cap',local(c,0,-.148,.005,a),(.082,.066,.061),black,42,a,.008)
box('black tube panel',local(c,0,.105,.024,a),(.097,.083,.002),black,42,a)
for i in range(24):txt('tube print','NUTRITION   100 ml   CARE',local(c,-.038,-.099+i*.008,.034,a),.0038,cream,42,a,'LEFT')
box('barcode backing',local(c,-.030,-.052,.034,a),(.022,.073,.001),white,42,a)
for i in range(24):box('barcode',local(c,-.030,-.085+i*.0027,.035,a),(.018,.0007 if i%3 else .0013,.001),black,42,a)
txt('tube footer','MEN',local(c,0,.125,.027,a),.018,silver,42,a)
# foreground red potato chip cylinder
c=anchor(742,640,.060); a=-8
p1=local(c,0,-.125,0,a); p2=local(c,0,.125,0,a)
rod('Pringles can',p1,p2,.058,canred,10)
for off in [-.126,.126]:
 pp=local(c,0,off,0,a); rod('can metal rim',local(pp,0,-.002,0,a),local(pp,0,.002,0,a),.059,silver,10)
box('cream information label',local(c,-.035,.035,.046,a),(.033,.137,.001),cream,10,a,.002)
for i in range(18):box('nutrition print',local(c,-.035,-.025+i*.006,.047,a),(.027,.0009,.001),black,10,a)
txt('Pringles brand','Pringles',local(c,.012,.076,.059,a),.023,yellow,10,a+180)
txt('chips flavor','Original',local(c,.013,.035,.059,a),.012,white,10,a+180)
ell('chip graphic',local(c,.031,-.025,.052,a),(.018,.039,.008),bun,10,a-18)
# zebra toy: stripe material
zebra=mat('zebra ivory and black',(.85,.87,.80),.5)
nt=zebra.node_tree; p=nt.nodes.get('Principled BSDF'); tc=nt.nodes.new('ShaderNodeTexCoord'); noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=4; nt.links.new(tc.outputs['Generated'],noise.inputs['Vector']); wave=nt.nodes.new('ShaderNodeTexWave'); wave.wave_type='BANDS'; wave.bands_direction='Y'; wave.inputs['Scale'].default_value=6; wave.inputs['Distortion'].default_value=7; wave.inputs['Detail Scale'].default_value=1.5; nt.links.new(tc.outputs['Generated'],wave.inputs['Vector']); ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.41; ramp.color_ramp.elements[0].color=(.012,.019,.018,1); ramp.color_ramp.elements[1].position=.53; ramp.color_ramp.elements[1].color=(.86,.90,.85,1); nt.links.new(wave.outputs['Color'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
c=anchor(352,555,.027); a=28
ell('zebra torso',c,(.026,.061,.023),zebra,47,a)
ell('zebra neck',local(c,0,.060,.004,a),(.017,.044,.022),zebra,47,a-9)
ell('zebra head',local(c,.014,.096,.003,a),(.027,.016,.018),zebra,47,a)
for dx in [-.020,.018]:
 for dy in [-.038,.025]:
  p1=local(c,dx,dy,0,a); p2=local(c,dx+.017,dy-.052,-.006,a); rod('zebra leg',p1,p2,.006,zebra,47,.004); ell('hoof',p2,(.006,.009,.006),dark,47,a)
for dx in [-.01,.01]:ell('zebra ears',local(c,dx,.075,.024,a),(.004,.011,.007),zebra,47,a)
rod('zebra tail',local(c,0,-.059,0,a),local(c,-.012,-.084,.002,a),.0025,dark,47)
ell('zebra eye',local(c,.020,.087,.018,a),(.002,.002,.002),dark,47)
# small rhinoceros toy above sugar carton
c=anchor(520,140,.024); a=12
ell('rhino body',c,(.023,.048,.025),brown,38,a)
ell('rhino head',local(c,0,.048,-.002,a),(.025,.031,.022),brown,38,a)
ell('rhino muzzle',local(c,0,.067,-.006,a),(.021,.023,.018),brown,38,a)
for dx in [-.022,.021]:
 for dy in [-.025,.023]:rod('rhino legs',local(c,dx*.65,dy,0,a),local(c,dx*1.5,dy+.011,-.015,a),.007,brown,38,.005)
rod('rhino horn',local(c,-.010,.052,.014,a),local(c,-.030,.069,.041,a),.008,cream,38,.0003)
for dx in [-.017,.017]:ell('rhino ear',local(c,dx,.023,.024,a),(.007,.011,.005),brown,38,a)
rod('rhino tail',local(c,0,-.042,0,a),local(c,.004,-.069,.003,a),.003,brown,38,.001)
ell('rhino eye',local(c,-.019,.047,.016,a),(.002,.002,.002),dark,38)
# refine silhouettes
cc=anchor(321,306,.045); center=point(*cc); A,B=axes(34)
for ob in list(bpy.data.objects):
 if ob.type=='MESH' and ob.get('semantic_id')==8:
  inv=ob.matrix_world.inverted()
  for v in ob.data.vertices:
   w=ob.matrix_world@v.co; w+=B*((w-center).dot(B)*.15); v.co=inv@w
cc=anchor(956,465,.025); cc[2]=0; center=point(*cc)
for ob in list(bpy.data.objects):
 if ob.type=='MESH' and ob.name=='red ceramic bowl':
  for v in ob.data.vertices:
   d=v.co-center; v.co-=Y*(d.dot(Y)*.12)
# lighting
world=bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.75,.78,1); world.node_tree.nodes['Background'].inputs[1].default_value=.32
bpy.ops.object.light_add(type='AREA',location=(-.35,-.45,.22)); light=bpy.context.object; light.name='large overhead softbox'; light.data.energy=7; light.data.shape='DISK'; light.data.size=.65; light.rotation_euler=(Vector((0,0,.85))-light.location).to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
