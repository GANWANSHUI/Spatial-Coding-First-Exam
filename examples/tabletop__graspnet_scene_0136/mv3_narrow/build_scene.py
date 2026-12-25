import bpy, math, random
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(8)
U=Vector((1,0,0)); V=Vector((0,.714,-.700)); N=Vector((0,-.700,-.714)); O=Vector((0,0,.58))
M=Matrix((U,V,N)).transposed()
def rot(m):
 m=m.copy()
 if m.determinant()<0:
  for i in range(3):m[i][2]=-m[i][2]
 return m.to_euler()
def mat(name,col,rough=.45):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;return m
teal=mat('green teal felt',(.009,.125,.115),.95); red=mat('glazed dark red',(.34,.008,.012),.17); orange=mat('orange plastic',(.98,.31,.002),.24); yellow=mat('lemon yellow',(1,.72,.006),.48); fruit=mat('orange skin',(.72,.16,.018),.36); pink=mat('pink soap',(.86,.57,.61),.32); white=mat('paper',(.88,.91,.85)); blue=mat('navy ink',(.008,.045,.17)); gold=mat('tin rim',(.57,.51,.23),.25); black=mat('black',(.012,.015,.017),.35); grey=mat('silver',(.53,.59,.59),.25); brown=mat('brown toy',(.17,.14,.095),.65); cream=mat('cream',(.91,.82,.57)); ham=mat('ham',(.62,.24,.18)); green=mat('lettuce',(.16,.32,.06)); yellabel=mat('yellow label',(1,.76,.015)); tubeorange=mat('tube orange',(.76,.22,.055)); canred=mat('red can',(.53,.012,.018),.3)
def coord(a,b,h=0):return O+U*a+V*b+N*h
def atpixel(x,y,h=0):
 r=Vector(((x-651.315)/927.17,(y-349.62)/927.37,1));t=(N.dot(O)+h)/N.dot(r);p=t*r;return p

def objmesh(name,verts,faces,ma,sid):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(ma);ob['semantic_id']=sid;return ob

def cube(name,loc,size,ma,sid,axes=None,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;o.rotation_euler=rot(axes or M);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);o['semantic_id']=sid
 if bevel:mod=o.modifiers.new('soft edges','BEVEL');mod.width=bevel;mod.segments=4;o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o

def ell(name,loc,size,ma,sid,axes=None):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24, radius=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size;o.rotation_euler=rot(axes or M);o.data.materials.append(ma);o['semantic_id']=sid
 for p in o.data.polygons:p.use_smooth=True
 return o

def cyl(name,loc,r,depth,ma,sid,axis=N):
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=depth,location=loc);o=bpy.context.object;o.name=name;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);o['semantic_id']=sid
 for p in o.data.polygons:p.use_smooth=True
 return o

def link(name,a,b,r1,r2,ma,sid):
 d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r1,radius2=r2,depth=d.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);o['semantic_id']=sid
 for p in o.data.polygons:p.use_smooth=True
 return o

def lathe(name,center,profile,ma,sid):
 vs=[];fs=[];n=96
 for r,h in profile:
  for i in range(n):vs.append(center+U*(r*math.cos(i*2*math.pi/n))+V*(r*math.sin(i*2*math.pi/n))+N*h)
 for j in range(len(profile)-1):
  for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
 ob=objmesh(name,vs,fs,ma,sid)
 for p in ob.data.polygons:p.use_smooth=True
 return ob

def text(name,string,loc,size,ma,sid,axes=None):
 cu=bpy.data.curves.new(name,'FONT');cu.body=string;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.00003;ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(axes or Matrix((U,-V,N)).transposed()).to_euler();ob.data.materials.append(ma);ob['semantic_id']=sid;return ob
# support
cube('felt tabletop',coord(0,-.08,-.012),(1.7,1.18,.024),teal,0)
# front edge located at y image 615
edge=atpixel(640,620);edge_b=(edge-O).dot(V)
table=bpy.data.objects['felt tabletop']
table.location=coord(0,(edge_b-.70)/2,-.012)
table.dimensions=(1.7,edge_b+.70,.024)
cube('black aluminum table edge',coord(0,edge_b+.024,-.025),(1.25,.048,.05),black,0)
cube('metal case underneath',coord(0,edge_b+.025,-.115),(1.2,.045,.16),grey,0)
for x in range(-12,13):cube('case ribs',coord(x*.047,edge_b+.051,-.115),(.004,.006,.16),white,0,bevel=.001)
# texture microvariation
for ma,scale,strength in [(teal,480,.14),(fruit,220,.18),(yellow,200,.12),(brown,150,.15)]:
 nt=ma.node_tree;n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=.001;nt.links.new(n.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
# sugar box rotated on tabletop
ang=math.radians(25);A=U*math.cos(ang)+V*math.sin(ang);B=-U*math.sin(ang)+V*math.cos(ang);R=Matrix((A,B,N)).transposed();T=Matrix((A,-B,N)).transposed()
p=atpixel(325,300,.027)
cube('Domino sugar carton',p,(.106,.203,.054),white,8,R,.002)
cube('yellow lower carton panel',p+B*.042+N*.0274,(.105,.113,.0008),yellabel,8,R)
cube('recipe paper panel',p+B*.043+N*.028,(.093,.098,.0006),white,8,R)
cube('blue divider',p-B*.016+N*.028,(.106,.004,.0006),blue,8,R)
text('brand','Domino',p-B*.058+N*.0285,.019,blue,8,T);text('sugar','S U G A R',p-B*.041+N*.0286,.009,blue,8,T)
text('pure cane','PURE CANE GRANULATED',p-B*.028+N*.0286,.0036,blue,8,T)
text('recipe title','FROZEN MOCHA LATTE PARFAIT',p+B*.004+N*.0287,.0041,blue,8,T)
for j in range(23):
 for c in [-1,1]:
  w=random.uniform(.025,.042);cube('printed recipe',p+B*(.017+j*.0032)+A*(c*.023)+N*.0286,(w,.0006,.00015),blue,8,R)
# orange open cup
base=atpixel(668,240,0)
lathe('orange cup',base,[(0,0),(.027,0),(.030,.008),(.034,.090),(.038,.092),(.038,.096),(.034,.098),(.032,.094),(.029,.012),(0,.012)],orange,13)
# spam rounded rectangular can
ang=math.radians(-13);A=U*math.cos(ang)+V*math.sin(ang);B=-U*math.sin(ang)+V*math.cos(ang);R=Matrix((A,B,N)).transposed()
p=atpixel(625,365,.027)
cube('SPAM can',p,(.094,.108,.053),gold,10,R,.012)
cube('blue wrapped label',p+N*.001,(.088,.105,.053),blue,10,R,.010)
for a in [-1,1]:cube('gold can seam',p+A*a*.045,(.004,.108,.054),gold,10,R,.010)
# label text vertical reading from bottom to top
TX=Matrix((-B,-A,N)).transposed()
text('SPAM large','SPAM',p-A*.023+N*.029,.026,yellabel,10,TX)
# sandwich illustration as raised flat shapes
ell('sandwich bread',p+A*.015+N*.029,(.013,.044,.0012),cream,10,R)
cube('ham slice',p+A*.034+N*.030,(.016,.079,.001),ham,10,R,.004)
cube('cheese',p+A*.022+N*.031,(.006,.078,.001),yellabel,10,R,.001)
for i in range(30):
 ell('sesame seed',p+A*random.uniform(.003,.023)+B*random.uniform(-.039,.039)+N*.031,(.0006,.001,.00015),white,10,R)
for j in range(8):cube('nutrition lines',p-B*.043+A*(-.029+j*.006)+N*.030,(.0006,.017,.0003),white,10,R)
# bowl
base=atpixel(945,510,0)
lathe('red bowl',base,[(0,.004),(.040,.004),(.046,.009),(.060,.017),(.079,.035),(.094,.055),(.096,.061),(.093,.064),(.089,.060),(.076,.040),(.060,.025),(.040,.016),(0,.015)],red,7)
# lemon and orange
p=atpixel(946,389,.074);ell('lemon',p,(.038,.029,.029),yellow,22)
ell('lemon pointed end',p+U*.034,(.007,.008,.008),yellow,22)
p=atpixel(590,551,.035);ell('orange fruit',p,(.035,.035,.035),fruit,28)
# soap bar rounded, pinched silhouette
p=atpixel(488,498,.019);ang=.40;A=U*math.cos(ang)+V*math.sin(ang);B=-U*math.sin(ang)+V*math.cos(ang);R=Matrix((A,B,N)).transposed()
# rings varying widths
vs=[];fs=[]
for j in range(21):
 t=-1+j/10;w=.026*(.84+.16*abs(t));z=.017*max(0,1-t*t)**.24
 for k in range(32):
  a=k*2*math.pi/32;vs.append(p+B*(t*.043)+A*(w*math.cos(a))+N*(z*math.sin(a)))
for j in range(20):
 for k in range(32):a=j*32+k;b=j*32+(k+1)%32;fs.append((a,b,b+32,a+32))
o=objmesh('pink soap bar',vs,fs,pink,41)
for f in o.data.polygons:f.use_smooth=True
# red pringles can lying toward camera
p1=atpixel(719,493,.039);p2=atpixel(753,785,.039);axis=(p2-p1).normalized();L=(p2-p1).length
cyl('Pringles red tube',(p1+p2)/2,.037,L,canred,10,axis)
cyl('silver end rim',p1,.038,.003,grey,10,axis)
cyl('red circular end',p1-axis*.0017,.035,.0006,canred,10,axis)
A=U;B=axis;C=-A.cross(B).normalized();R=Matrix((A,B,C)).transposed();T=Matrix((-A,B,C)).transposed()
p=(p1+p2)/2+C*.037
text('Pringles','Pringles',p+B*.036,.018,yellabel,10,T)
cube('nutrition label',p-A*.023+B*.025,(.025,.085,.001),cream,10,R,.001)
for j in range(17):cube('nutrition type',p-A*.023+B*(-.013+j*.004)+C*.0008,(.022,.0007,.0003),black,10,R)
# long orange and black squeeze tube at upper right
bottom=atpixel(829,308,.013);top=atpixel(934,-30,.027);axis=(top-bottom).normalized();A=U;C=A.cross(axis).normalized();R=Matrix((A,axis,C)).transposed()
L=(top-bottom).length
cube('flattened black crimp',bottom,(.070,.012,.018),black,42,R,.002)
# custom flattened tube transitioning width
vs=[];fs=[]
for j,(t,w,d) in enumerate([(0,.034,.010),(.04,.034,.018),(.15,.030,.026),(.80,.029,.027),(.88,.026,.026),(1,.026,.025)]):
 for k in range(48):a=2*math.pi*k/48;vs.append(bottom+axis*L*t+A*w*math.cos(a)+C*d*math.sin(a))
for j in range(5):
 for k in range(48):a=j*48+k;b=j*48+(k+1)%48;fs.append((a,b,b+48,a+48))
o=objmesh('orange squeeze tube body',vs,fs,tubeorange,42)
# black lower wrapper and black upper cap
cube('black tube lower label',bottom+axis*.025+C*.018,(.064,.056,.003),black,42,R,.002)
cyl('black tube cap',top-axis*.026,.030,.058,black,42,axis)
for j in range(24):
 pp=bottom+axis*(.058+j*.004)+C*.027
 cube('tube fine label writing',pp,(random.uniform(.025,.048),.0006,.0003),cream,42,R)
cube('white barcode sticker',bottom+axis*(L*.65)-A*.015+C*.026,(.014,.045,.001),white,42,R)
for j in range(15):cube('barcode',bottom+axis*(L*.65-.020+j*.0025)-A*.015+C*.027,(.010,.0007,.0003),black,42,R)
# zebra toy: procedural stripe material
zebra=mat('zebra white and black',(.88,.88,.81),.48);nt=zebra.node_tree;tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=17;tex.inputs['Detail'].default_value=2;wave=nt.nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=3;wave.inputs['Distortion'].default_value=2;wave.inputs['Detail Scale'].default_value=2;r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.43;r.color_ramp.elements[0].color=(.012,.02,.021,1);r.color_ramp.elements[1].position=.50;r.color_ramp.elements[1].color=(.88,.9,.85,1);nt.links.new(wave.outputs['Color'],r.inputs[0]);nt.links.new(r.outputs[0],nt.nodes.get('Principled BSDF').inputs['Base Color'])
# toy on its side: head in foreground and legs stretch rearward
p=atpixel(353,561,.025);D=(U*.45-V*.893);E=U*.893+V*.45;R=Matrix((E,D,N)).transposed()
ell('zebra torso',p,(.017,.040,.018),zebra,47,R)
neck=p-D*.039+N*.010;ell('zebra neck',neck,(.010,.027,.013),zebra,47,R)
head=p-D*.061+E*.009;ell('zebra head',head,(.013,.018,.011),zebra,47,R)
for s in [-1,1]:
 for q in [-1,1]:
  a=p+D*(q*.025)+E*(s*.012);b=a+D*.027+E*s*.008;c=b+D*.022;link('zebra leg',a,b,.005,.0035,zebra,47);link('zebra shin',b,c,.0035,.0027,zebra,47);ell('hoof',c,(.004,.005,.004),grey,47,R)
for s in [-1,1]:link('ears',head+E*s*.006,head-D*.015+E*s*.009,.004,.001,white,47)
link('tail',p+D*.035,p+D*.054-E*.012,.002,.001,black,47)
# brown small dinosaur/animal figure
p=atpixel(516,153,.025);R=Matrix((U,V,N)).transposed()
ell('brown animal body',p,(.016,.031,.020),brown,15,R)
ell('animal head',p+V*.027,(.016,.021,.018),brown,15,R)
link('long tapering tail',p-V*.023,p-V*.075+N*.006,.012,.0015,brown,15)
for s in [-1,1]:
 a=p+U*s*.010;b=p+U*s*.025-V*.010;link('animal arm',a,b,.007,.003,brown,15)
 a=p-V*.013+U*s*.012;b=p-V*.035+U*s*.021;link('animal rear leg',a,b,.009,.004,brown,15)
# final proportion refinements
for ob in list(bpy.data.objects):
 if ob.type=='MESH' and ob.get('semantic_id')==15:
  pivot=atpixel(516,153,.025);ob.location=pivot+(ob.location-pivot)*1.15;ob.scale*=1.15
# Image-space proportion refinements
from mathutils import Matrix
def affine_group(sid,pivot,linear,delta=Vector((0,0,0))):
 bpy.context.view_layer.update()
 g=linear.to_4x4();g.translation=pivot+delta-linear@pivot
 for ob in list(bpy.data.objects):
  if ob.get('semantic_id')==sid:ob.matrix_world=g@ob.matrix_world
# broaden the orange cup without changing its lip height
base=atpixel(668,240,0)
# cup original placement retained
# carton: longer panel and a more diagonal orientation on the felt
ang=math.radians(25);aa=U*math.cos(ang)+V*math.sin(ang);bb=-U*math.sin(ang)+V*math.cos(ang)
frame=Matrix((aa,bb,N)).transposed()
turn=Matrix.Rotation(0,3,N)
bpy.context.view_layer.update()
affine_group(8,atpixel(325,300,.027),frame@Matrix.Diagonal((1.04,1.23,1))@frame.inverted())
# bring the bowl silhouette into the observed boundary
affine_group(7,atpixel(984,450,.04),Matrix.Diagonal((.88,.88,.88)),Vector((-.009,-.002,0)))
# widen the flattened squeeze-tube body and its printing
pivot=atpixel(875,150,.025)
# preserve tube centerline
for ob in list(bpy.data.objects):
 if ob.name=='orange squeeze tube body':
  for v in ob.data.vertices:
   d=v.co-bottom;t=d.dot(axis);center=bottom+axis*t;v.co=center+(v.co-center)
# stripes use one shared metric coordinate system rather than each sphere's UV coordinates
empty=bpy.data.objects.new('zebra stripe coordinates',None);bpy.context.collection.objects.link(empty)
empty.location=atpixel(353,561,.025);empty.rotation_euler=rot(M)
nt=zebra.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');tc.object=empty
nt.links.new(tc.outputs['Object'],wave.inputs['Vector'])
wave.bands_direction='Y';wave.inputs['Scale'].default_value=56;wave.inputs['Distortion'].default_value=3.5
# expose the silver front apron beneath the black edge
bpy.data.objects['metal case underneath'].location+=V*.035
for ob in bpy.data.objects:
 if ob.name.startswith('case ribs'):ob.location+=V*.035
# lights and render
world=bpy.data.worlds.new('World');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.73,.74,1);world.node_tree.nodes['Background'].inputs[1].default_value=.5
bpy.ops.object.light_add(type='AREA',location=(-.3,-.35,-.1));bpy.context.object.data.energy=9;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=.55;bpy.context.object.rotation_euler=(Vector((0,0,.5))-bpy.context.object.location).to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
