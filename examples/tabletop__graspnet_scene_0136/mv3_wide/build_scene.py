import bpy, math, random, numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(8)
K=np.array([[927.1697388,0,651.3150635],[0,927.3668823,349.6213379],[0,0,1]])
R=np.array([[.81973893,-.40699265,-.40297031],[.50733840,.84249248,.18114682],[.26577403,-.35293541,.89710689]])
t=np.array([.15495758,-.07394786,.04125526])
def tri(a,b):
 r=np.linalg.inv(K)@np.array([*a,1]); s=R@np.linalg.inv(K)@np.array([*b,1]); v=np.linalg.lstsq(np.column_stack([r,-s]),t,rcond=None)[0]; return Vector(r*v[0])
def ray(u,v,z): return Vector(((u-651.315)/927.17*z,(v-349.621)/927.367*z,z))
N=Vector((0,.34,-.9404)).normalized(); X=Vector((1,0,0)); D=N.cross(X).normalized(); D=-D if D.y<0 else D
C=Vector((0,0,.482))
def mat(name,color,rough=.45,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal; return m
teal=mat('green felt',(0.015,.225,.196),.95); red=mat('glazed deep crimson',(.32,.008,.015),.19); orange=mat('orange plastic',(1,.30,.002),.24); gold=mat('tin gold',(.56,.49,.24),.3,.65); blue=mat('navy label',(.008,.035,.13),.4); yellow=mat('golden print',(1,.79,.025)); white=mat('paper',(.89,.92,.89)); ink=mat('dark blue ink',(.02,.075,.18)); black=mat('black',(.009,.012,.014),.4); silver=mat('aluminium',(.61,.68,.66),.3,.7); pink=mat('pink soap',(.88,.54,.57),.31); cream=mat('label cream',(.8,.79,.59)); brown=mat('elephant brown',(.21,.18,.115),.83)
def mesh(name,verts,faces,ma,sem):
 me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.data.materials.append(ma); ob['semantic_id']=sem; return ob
def smooth(ob):
 for p in ob.data.polygons:p.use_smooth=True
 return ob
def box(name,p,axes,dims,ma,sem,bevel=0):
 a,b,c=axes; verts=[p+a*dims[0]*i/2+b*dims[1]*j/2+c*dims[2]*k/2 for i,j,k in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
 ob=mesh(name,verts,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],ma,sem)
 if bevel: m=ob.modifiers.new('soft moulded edges','BEVEL');m.width=bevel;m.segments=3;ob.modifiers.new('normals','WEIGHTED_NORMAL')
 return ob
def ell(name,p,scale,ma,sem,axes=None):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=p);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(ma);o['semantic_id']=sem
 if axes:o.rotation_euler=Matrix(axes).transposed().to_euler()
 return smooth(o)
def segment(name,a,b,r1,r2,ma,sem):
 axis=(b-a).normalized(); u=axis.cross(Vector((1,0,0)))
 if u.length<.1:u=axis.cross(Vector((0,1,0)))
 u.normalize();v=axis.cross(u);vs=[]
 for p,r in [(a,r1),(b,r2)]:vs += [p+r*(u*math.cos(i*math.tau/48)+v*math.sin(i*math.tau/48)) for i in range(48)]
 return smooth(mesh(name,vs,[tuple(range(47,-1,-1)),tuple(range(48,96))]+[(i,(i+1)%48,(i+1)%48+48,i+48) for i in range(48)],ma,sem))
def lathe(name,origin,axis,u,profile,ma,sem,n=96):
 axis=axis.normalized();u=u.normalized();v=axis.cross(u).normalized();vs=[]
 for r,h in profile:
  vs.extend([origin+axis*h+r*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n)) for j in range(n)])
 fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(profile)-1) for j in range(n)]
 return smooth(mesh(name,vs,fs,ma,sem))
def text(name,body,p,u,v,size,ma,sem,align='CENTER'):
 cv=bpy.data.curves.new(name,'FONT');cv.body=body;cv.align_x=align;cv.align_y='CENTER';cv.size=size;cv.extrude=0;ob=bpy.data.objects.new(name,cv);bpy.context.collection.objects.link(ob);ob.location=p;ob.rotation_euler=Matrix((u,v,u.cross(v))).transposed().to_euler();ob.data.materials.append(ma);ob['semantic_id']=sem;return ob
def panel(name,p,u,v,w,h,ma,sem):return mesh(name,[p-u*w/2-v*h/2,p+u*w/2-v*h/2,p+u*w/2+v*h/2,p-u*w/2+v*h/2],[(0,1,2,3)],ma,sem)
# Felt tabletop and a visible machine frame below its front edge.
box('table',C-D*.36-N*.015,(X,D,N),(1.8,1.07,.03),teal,0)
# fine mottling in the felt
bs=teal.node_tree.nodes.get('Principled BSDF');nd=teal.node_tree.nodes;lk=teal.node_tree.links;noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=650;noise.inputs['Detail'].default_value=2; ramp=nd.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.008,.12,.105,1);ramp.color_ramp.elements[1].color=(.025,.25,.215,1);lk.new(noise.outputs['Fac'],ramp.inputs[0]);lk.new(ramp.outputs[0],bs.inputs['Base Color']);bum=nd.new('ShaderNodeBump');bum.inputs['Strength'].default_value=.17;bum.inputs['Distance'].default_value=.00025;lk.new(noise.outputs['Fac'],bum.inputs['Height']);lk.new(bum.outputs[0],bs.inputs['Normal'])
box('black frame lip',Vector((0,.180,.553)),(X,Vector((0,1,0)),Vector((0,0,1))),( .69,.038,.035),black,0,.002)
box('silver front',Vector((0,.255,.576)),(X,Vector((0,1,0)),Vector((0,0,1))),(.69,.12,.024),silver,0)
for i in range(29):box('frame groove',Vector((-.335+i*.024,.255,.560)),(X,Vector((0,1,0)),Vector((0,0,1))),(.004,.12,.004),black if i%4==0 else white,0)
# Sugar carton: measured front face from corresponding corners.
pts=[tri((318,132),(303,326)),tri((505,247),(506,326)),tri((294,505),(510,547)),tri((135,410),(353,535))]
p=sum(pts,Vector())/4;u=((pts[1]-pts[0])+(pts[2]-pts[3])).normalized();v=((pts[0]-pts[3])+(pts[1]-pts[2]));v=(v-u*v.dot(u)).normalized();normal=u.cross(v); normal=-normal if normal.z>0 else normal
w=((pts[1]-pts[0]).length+(pts[2]-pts[3]).length)/2;h=((pts[0]-pts[3]).length+(pts[1]-pts[2]).length)/2
print('carton',p[:],w,h,'normal',normal[:])
box('Domino sugar carton',p-normal*.022,(u,v,normal),(w,h,.044),white,8,.001)
pf=p+normal*.0008
panel('yellow lower half',pf-v*h*.22,u,v,w*.99,h*.56,yellow,8)
panel('recipe white paper',pf-v*h*.23+normal*.00025,u,v,w*.86,h*.48,white,8)
panel('blue separator',pf+v*h*.055+normal*.0003,u,v,w,.003,ink,8)
text('Domino','Domino',pf+v*h*.27+normal*.0004,u,v,w*.24,ink,8)
text('SUGAR','S U G A R',pf+v*h*.18+normal*.0004,u,v,w*.064,ink,8)
text('pure cane','PURE CANE GRANULATED',pf+v*h*.12+normal*.0004,u,v,w*.033,ink,8)
text('recipe title','FROZEN MOCHA LATTE PARFAIT',pf-v*h*.028+normal*.0005,u,v,w*.030,ink,8)
for j in range(32):
 yy=-h*.065-j*h*.0122
 for side in [-1,1]:
  ww=w*random.uniform(.25,.39);panel('fine recipe print',pf+u*(side*w*.215)+v*yy+normal*.00055,u,v,ww,.00030,ink,8)
text('carton top branding','Domino  SUGAR',p+v*(h/2+.0002)-normal*.019,u,-normal,w*.10,ink,8)
# Cup lying with its foot on the tin.
rim=tri((665,114),(542,149));base=tri((663,251),(626,265));axis=(rim-base).normalized();length=(rim-base).length
print('cup',rim[:],base[:],length)
lathe('orange hollow tumbler',base,axis,X,[(0,0),(.023,0),(.025,.004),(.029,length-.003),(.032,length),(.032,length+.002),(.0295,length+.003),(.0275,length-.002),(.023,length*.10),(0,length*.10)],orange,13)
# SPAM rectangular can, laid on a broad side.
pc=tri((628,365),(662,343));spamu=Vector((.96,-.24,-.07)).normalized();spamv=Vector((-.24,-.91,-.33)).normalized();spamN=spamu.cross(spamv).normalized();spamN=-spamN if spamN.z>0 else spamN
spamv=spamN.cross(spamu).normalized(); sw=.075; sh=.100
box('SPAM can metal body',pc-spamN*.016,(spamu,spamv,spamN),(sw,sh,.036),gold,10,.009)
box('blue SPAM wrapper',pc+spamN*.0006,(spamu,spamv,spamN),(sw*.94,sh*.96,.002),blue,10,.006)
for sign in [-1,1]:box('can rolled rim',pc+spamu*sign*(sw/2-.002)-spamN*.014,(spamu,spamv,spamN),(.003,sh,.038),gold,10,.003)
# Label lettering running down the left of the label.
text('SPAM logo','SPAM',pc-spamu*.020+spamN*.002,spamv,-spamu,.021,yellow,10)
# sandwich illustration: shallow colored mesh patches, not a photograph
bun=mat('bread sesame bun',(.66,.39,.13)); ham=mat('pink luncheon meat',(.64,.23,.20)); lettuce=mat('green lettuce',(.24,.40,.045));cheese=mat('cheese',(.99,.66,.05))
for off,sz,ma in [(.022,(.013,.035,.0005),lettuce),(.015,(.009,.035,.0006),ham),(.006,(.007,.034,.0007),cheese),(-.003,(.008,.033,.0008),ham),(-.014,(.010,.033,.001),bun)]:
 ell('printed sandwich',pc+spamu*(.012+off*.46)+spamN*.002,sz,ma,10,(spamu,spamv,spamN))
for i in range(65):
 a=random.uniform(-.008,.008);b=random.uniform(-.028,.028)
 ell('sesame seed ink',pc+spamu*(.0055+a)+spamv*b+spamN*.0034,(.0006,.0013,.0001),cream,10,(spamu,spamv,spamN))
for j in range(7):panel('can small white print',pc+spamv*(.038-j*.002)+spamN*.0021,spamu,spamv,.055,.00045,white,10)
# Red shallow bowl.
bc=tri((963,464),(1063,263)); bottom=bc-N*.021
print('bowl center',bc[:])
lathe('deep red bowl',bottom,N,X,[(0,0),(.035,0),(.052,.005),(.070,.018),(.086,.033),(.091,.041),(.091,.044),(.087,.044),(.082,.036),(.067,.022),(.049,.012),(.025,.008),(0,.008)],red,7)
for ob in bpy.context.scene.objects:
 if ob.name=='deep red bowl':
  for vert in ob.data.vertices:
   delta=vert.co-bottom; vertical=N*delta.dot(N); vert.co=bottom+(delta-vertical)*.94+vertical*.92
# Lemon resting inside the bowl.
lemon=mat('lemon peel',(1,.72,.005),.43)
bs=lemon.node_tree.nodes.get('Principled BSDF');nn=lemon.node_tree.nodes.new('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=210;bb=lemon.node_tree.nodes.new('ShaderNodeBump');bb.inputs['Strength'].default_value=.28;bb.inputs['Distance'].default_value=.00065;lemon.node_tree.links.new(nn.outputs['Fac'],bb.inputs['Height']);lemon.node_tree.links.new(bb.outputs[0],bs.inputs['Normal'])
lc=tri((944,386),(994,207));ell('lemon',lc,(.036,.027,.025),lemon,22,(X,D,N));ell('lemon point',lc+X*.034,(.005,.008,.007),lemon,22,(X,D,N))
# Orange.
oc=tri((589,552),(751,486));fruit=mat('orange peel',(.78,.167,.018),.34)
bs=fruit.node_tree.nodes.get('Principled BSDF');nd=fruit.node_tree.nodes;lk=fruit.node_tree.links;nn=nd.new('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=260;nn.inputs['Detail'].default_value=3;bb=nd.new('ShaderNodeBump');bb.inputs['Strength'].default_value=.3;bb.inputs['Distance'].default_value=.0007;lk.new(nn.outputs['Fac'],bb.inputs['Height']);lk.new(bb.outputs[0],bs.inputs['Normal'])
ell('orange',oc,(.036,.036,.035),fruit,28)
# pink bar of soap, curved hourglass profile.
sc=tri((486,499),(648,466));su=Vector((.91,.40,.14)).normalized();sv=Vector((.40,-.86,-.31)).normalized();sn=su.cross(sv).normalized();sn=-sn if sn.z>0 else sn;sv=sn.cross(su).normalized()
verts=[];rings=48
for z,scale in [(-.014,.78),(-.011,.95),(0,1),(.011,.93),(.015,.73)]:
 for i in range(rings):
  a=math.tau*i/rings; yy=.036*math.sin(a);xx=.027*math.cos(a)*(1-.19*math.cos(a)**2);verts.append(sc+su*xx*scale+sv*yy*scale+sn*z)
faces=[tuple(range(rings-1,-1,-1)),tuple(range(4*rings,5*rings))]+[(k*rings+j,k*rings+(j+1)%rings,(k+1)*rings+(j+1)%rings,(k+1)*rings+j) for k in range(4) for j in range(rings)]
soap=smooth(mesh('pink soap bar',verts,faces,pink,41));sub=soap.modifiers.new('rounded soap','SUBSURF');sub.levels=2
text('soap embossed lettering','Camay',sc+sn*.0156,sv,-su,.007,pink,41)
# Long black and orange squeeze tube.
capc=tri((920,13),(746,-28));end=tri((828,296),(841,180));ax=(capc-end).normalized();ln=(capc-end).length;tu=Vector((1,0,0));tu=(tu-ax*tu.dot(ax)).normalized();tv=ax.cross(tu).normalized()
print('tube',capc[:],end[:],ln)
# flattened bottom taper to round shoulder
vs=[];steps=[(0,.035,.008),(.015,.034,.011),(ln-.041,.028,.025),(ln-.029,.025,.024)]
for h,rx,ry in steps:
 for j in range(64):
  a=j*math.tau/64;vs.append(end+ax*h+tu*(rx*math.cos(a))+tv*(ry*math.sin(a)))
ob=smooth(mesh('squeeze tube body',vs,[tuple(range(63,-1,-1)),tuple(range(192,256))]+[(k*64+j,k*64+(j+1)%64,(k+1)*64+(j+1)%64,(k+1)*64+j) for k in range(3) for j in range(64)],orange,42));ob.data.materials.append(black)
for poly in ob.data.polygons:
 if poly.center.length<0:pass
# separate dark lower sleeve, front label and black cap
segment('black cap',capc-ax*.031,capc+ax*.009,.026,.026,black,42)
front=tv if tv.z<0 else -tv
panel('tube black bottom label',end+ax*.030+front*.014,tu,ax,.062,.057,black,42)
text('tube brand','N2',end+ax*.014+front*.015,tu,ax,.014,silver,42)
for j in range(23):
 hh=.050+j*.0036
 if hh<ln-.030:panel('tube fine pale print',end+ax*hh+front*(.014+hh/ln*.011),tu,ax,.039 if j%5 else .048,.00055,cream,42)
# white barcode sticker
panel('tube barcode paper',end+ax*(ln-.062)-tu*.014+front*.025,tu,ax,.014,.037,white,42)
for j in range(16):panel('barcode',end+ax*(ln-.062)-tu*(.020-j*.00075)+front*.0253,tu,ax,.0003,.027,black,42)
# Pringles cylindrical snack can, extending out the lower edge.
cc=tri((720,500),(856,392)); ca=Vector((.14,.931,.337)).normalized();radius=.037;cl=.245
canred=mat('Pringles red',(.60,.009,.018),.34)
segment('Pringles can',cc,cc+ca*cl,radius,radius,canred,10)
lathe('Pringles top rim',cc,ca,X,[(0,-.001),(.035,-.001),(.037,0),(.038,.001),(.038,.003),(.035,.003)],silver,10)
# curved wrapper patches on the near cylinder surface.
cu=(X-ca*X.dot(ca)).normalized();cv=ca.cross(cu).normalized();cv=-cv if cv.z>0 else cv
# outward near side is cv

def cylpatch(name,start,length,ang0,ang1,ma):
 vs=[]
 for h in [start,start+length]:
  for j in range(33):
   a=ang0+(ang1-ang0)*j/32;vs.append(cc+ca*h+(cv*math.cos(a)+cu*math.sin(a))*(radius+.0003))
 return mesh(name,vs,[(j,j+1,j+34,j+33) for j in range(32)],ma,10)
cylpatch('cream nutrition panel',.079,.117,-1.17,-.38,cream)
for j in range(29):cylpatch('nutrition lettering',.083+j*.0037,.0006,-1.12,-.43,ink)
text('Pringles','Pringles',cc+ca*.112+cv*.038+cu*.008,-cu,-ca,.019,yellow,10)
text('original','Original',cc+ca*.087+cv*.038+cu*.008,-cu,-ca,.011,white,10)
for k in range(3):ell('crisps illustration',cc+ca*(.055+k*.009)+cv*.037+cu*.019,(.014,.022,.001),bun,10,(cu,ca,cv))
# Zebra toy with black and ivory stripes.
zeb=mat('ivory zebra with stripes',(.83,.84,.76),.55)
nd=zeb.node_tree.nodes;lk=zeb.node_tree.links;bs=nd.get('Principled BSDF');tex=nd.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=7;tex.inputs['Detail'].default_value=2;wave=nd.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=2.7;wave.inputs['Distortion'].default_value=2.8;wave.inputs['Detail Scale'].default_value=1.5;ra=nd.new('ShaderNodeValToRGB');ra.color_ramp.elements[0].position=.45;ra.color_ramp.elements[0].color=(.018,.024,.023,1);ra.color_ramp.elements[1].position=.54;ra.color_ramp.elements[1].color=(.85,.88,.80,1);lk.new(wave.outputs['Color'],ra.inputs[0]);lk.new(ra.outputs[0],bs.inputs['Base Color'])
zc=tri((352,556),(578,555));za=Vector((.30,-.90,-.32)).normalized();zu=Vector((.95,.29,.10)).normalized();zn=zu.cross(za).normalized();zn=-zn if zn.z>0 else zn
ell('zebra body',zc,(.015,.030,.014),zeb,47,(zu,za,zn))
# four slender legs stretch away to upper right
for side in [-1,1]:
 for k in [-1,1]:
  a=zc+za*(k*.019)+zu*(side*.009);b=a+zu*.012+za*.030-zn*.003;c=b+za*.016+zu*.005
  segment('zebra leg',a,b,.0045,.0033,zeb,47);segment('zebra shin',b,c,.0033,.0029,zeb,47);ell('zebra hoof',c,(.004,.005,.003),black,47,(zu,za,zn))
neck=zc-za*.040-zu*.004
segment('zebra neck',zc-za*.022,neck,.009,.006,zeb,47)
head=neck-za*.017+zu*.007
ell('zebra head',head,(.009,.016,.007),zeb,47,(zu,za,zn));ell('zebra muzzle',head-za*.011,(.008,.008,.006),white,47,(zu,za,zn))
for side in [-1,1]:ell('zebra ear',head+za*.010+zu*side*.006+zn*.004,(.002,.006,.002),zeb,47,(zu,za,zn))
segment('zebra tail',zc+za*.028,zc+za*.039-zu*.012,.002,.001,black,47)
# Small elephant figurine on its side.
ec=tri((514,154),(447,245));ea=Vector((.13,-.93,-.34)).normalized();eu=Vector((.99,.12,.04)).normalized();en=eu.cross(ea).normalized();en=-en if en.z>0 else en
ell('elephant body',ec,(.015,.026,.015),brown,17,(eu,ea,en));hp=ec+ea*.026;ell('elephant head',hp,(.014,.015,.012),brown,17,(eu,ea,en))
for s in [-1,1]:
 ell('elephant ear',hp+eu*s*.012-ea*.004+en*.004,(.008,.015,.003),brown,17,(eu,ea,en))
 for k in [-1,1]:segment('elephant leg',ec+ea*k*.015+eu*s*.008,ec+ea*(k*.015+.012)+eu*s*.020,.005,.004,brown,17)
prev=hp+ea*.010
for i in range(5):
 nxt=prev+ea*.009+eu*(.0015*i)-en*(.001 if i<3 else -.002);segment('elephant curved trunk',prev,nxt,.006-i*.001,.005-i*.001,brown,17);prev=nxt
ell('elephant eye',hp+en*.011+eu*.008,(.0017,.0017,.0012),black,17)
# Lighting.
world=bpy.data.worlds.new('World');bpy.context.scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.78,.79,1);world.node_tree.nodes['Background'].inputs[1].default_value=.4
ld=bpy.data.lights.new('large softbox','AREA');lo=bpy.data.objects.new('large softbox',ld);bpy.context.collection.objects.link(lo);lo.location=(-.3,-.25,-.35);ld.energy=7;ld.shape='DISK';ld.size=.55;lo.rotation_euler=(Vector((0,0,.45))-lo.location).to_track_quat('-Z','Y').to_euler()
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from bridge import finish
finish()
