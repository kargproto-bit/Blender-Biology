import bpy as b, math, random, os, sys
from math import pi,cos,sin,sqrt
from mathutils import Vector, Matrix
from pathlib import Path
if not b.app.background: raise RuntimeError("Use blender -b -P cell_v2.py")
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.name='动物细胞 V2 · 斜切面'
root=Path(__file__).resolve().parent.parent
out=Path(__file__).resolve().parent/'Cell-V2-build'
out.mkdir(exist_ok=True)
if (out/'AnimalCell-V2.blend').exists():raise FileExistsError('Move the previous build before generating again')
rng=random.Random(53)
U=Vector((1,0,0)); V=Vector((0,1,0)); W=U.cross(V)
def group(name):
 global g
 g=b.data.collections.new(name);s.collection.children.link(g)
def link(o,m):
 g.objects.link(o)
 if m:o.data.materials.append(m)
 return o
def mat(name,h,rough=.34,emit=0):
 m=b.data.materials.new(name);m.use_nodes=True
 c=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
 m.diffuse_color=c
 p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=rough
 p.inputs['Emission Color'].default_value=c;p.inputs['Emission Strength'].default_value=emit
 return m
cy=mat('细胞质基质','237286',.52);mem=mat('细胞膜','0C485B',.26);rim=mat('膜边缘','73E3D8')
purple=mat('核膜','7248A6');light=mat('核质','AE89D2',.48);pink=mat('核仁','E55391')
dark=mat('染色质','76368D');lav=mat('核孔','E4C0FF')
blue=mat('粗面内质网','366DC3');sky=mat('内质网边缘','5EB3F8');navy=mat('核糖体','192143')
gold=mat('高尔基体','EF902F');sun=mat('囊泡','FFCC53');green=mat('光面内质网','19A790')
red=mat('线粒体外膜','D94031');coral=mat('线粒体基质','FF8660');cream=mat('嵴','FFD198')
berry=mat('溶酶体','CB3B77');mint=mat('中心粒','146D78');pale=mat('微管','96F6E6')
def mesh(n,verts,faces,m):
 me=b.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
 for f in me.polygons:f.use_smooth=True
 return link(b.data.objects.new(n,me),m)
def tube(n,pts,r,m,closed=False):
 d=b.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=2;d.use_fill_caps=True
 sp=d.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,v in zip(sp.points,pts):p.co=(*v,1)
 sp.use_cyclic_u=closed
 return link(b.data.objects.new(n,d),m)
cache={}
def ball(n,p,r,m):
 k=(m,r if isinstance(r,float) and r>.25 else 0)
 if k not in cache:
  b.ops.mesh.primitive_ico_sphere_add(subdivisions=4 if k[1] else 2,radius=1)
  o=b.context.object;s.collection.objects.unlink(o);link(o,m);cache[k]=o.data
  for f in o.data.polygons:f.use_smooth=True
 else:o=link(b.data.objects.new(n,cache[k]),None)
 o.name=n;o.location=p;o.scale=(r,r,r) if type(r) in (int,float) else r
 return o
def circle(n,c,x,y,r,w,m):
 tube(n,[Vector(c)+r*(x*cos(i*pi/32)+y*sin(i*pi/32)) for i in range(64)],w,m,True)
def shell(n,c,x,y,z,m,cut=.28):
 # Ellipsoid with an exposed elliptical section
 c=Vector(c);top=math.acos(cut);pts=[];fs=[]
 for j in range(33):
  a=top+(pi-top)*j/32
  for i in range(96):
   t=i*pi/48;pts.append(c+sin(a)*(x*cos(t)+y*sin(t))+z*cos(a))
   q=j*96+i;u=j*96+(i+1)%96
   if j:fs.append((q-96,q,u,u-96))
 obj=mesh(n,pts,fs,m);return c+z*cut, x*sqrt(1-cut**2),y*sqrt(1-cut**2)
def disk(n,c,x,y,m):
 mesh(n,[c+x*cos(i*pi/48)+y*sin(i*pi/48) for i in range(96)],[tuple(range(96))],m)

T=2*pi
def arc(f,num=72):return [Vector(f(i/num)) for i in range(num+1)]
def grid(n,f,a,bn,m,th=0):
 vs=[f(i/a,j/bn) for i in range(a+1) for j in range(bn+1)]
 o=mesh(n,vs,[(q,q+bn+1,q+bn+2,q+1) for q in range(len(vs)-bn-1) if q%(bn+1)<bn],m)
 if th:o.modifiers.new('膜厚','SOLIDIFY').thickness=th
 return o
def radial(t,r=1,z=0):
 d=r*(1+.039*cos(3*t+.4)+.027*sin(5*t)+.012*sin(8*t+.2))
 return Vector((5.02*cos(t)*d,3.92*sin(t)*d,z))
def see(m,fac):
 t=m.node_tree; p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 x=t.nodes.new('ShaderNodeMixShader');x.location=(300,100);x.inputs[0].default_value=fac
 tr=t.nodes.new('ShaderNodeBsdfTransparent');tr.location=(0,440)
 t.links.new(tr.outputs[0],x.inputs[1]);t.links.new(p.outputs[0],x.inputs[2])
 o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');o.location=(550,100);t.links.new(x.outputs[0],o.inputs[0])
 m.diffuse_color=(*m.diffuse_color[:3],fac)
group('01  细胞膜  |  外侧与切缘')
def wall(u,v):
 a=T*u;f=v*1.89
 return radial(a,sin(f)/sin(1.89),3.04*(cos(1.89)-cos(f)))+V*(v-1)*1.32
grid('斜剖细胞膜',wall,192,36,mem)
for r,w,m in [(1,.065,rim),(.977,.05,mem),(.958,.04,rim)]:
 tube('膜切缘',arc(lambda t:radial(t*T,r),240),w,m,True)
for j in range(300):
 t=j*T/300
 for r in (1,.961):ball('磷脂头部示意',radial(t,r,.048),.043,rim)
group('02  细胞质  |  半透明切面')
gel=mat('水合细胞质','76DBDF',.36);see(gel,.083)
grid('细胞质基质',lambda u,v:radial(u*T,v*.963,.04+.08*sin(3*T*u)*v*(1-v)),160,24,gel)
grid('细胞质深层',lambda u,v:radial(u*T,v*.965,-2.16+2.12*v**4),160,24,cy)
for i in range(350):
 t=rng.random()*T;r=.92*sqrt(rng.random())
 ball('细胞质颗粒',radial(t,r,rng.uniform(-1.14,-.25)*(1-r)),rng.uniform(.009,.028),rim)
group('03  细胞核  |  核膜、核孔与核纤层')
C=Vector((-1.05,.48,.16));A=Vector((.947,0,.321)).normalized();B=V;D=A.cross(B)
P,X,Y=shell('外核膜',C,A*1.51,B*1.48,D*1.39,purple,.57)
shell('内核膜',C,A*1.434,B*1.404,D*1.32,lav,.57)
disk('核质',P,X*.934,Y*.934,light)
circle('外核膜切缘',P,X,Y,1,.037,lav);circle('内核膜切缘',P,X,Y,.94,.032,purple)
for k in range(3):
 tube('核纤层',arc(lambda u:P+(X*cos(T*u)+Y*sin(T*u))*(.899+.016*cos(39*T*u+k*T/3))+D*.033,400),.011,lav)
for j in range(2):
 for i in range(17):
  t=(i+.45*j)*T/17;h=.375-.32*j;R=sqrt(1-h*h)
  n=(A*cos(t)+B*sin(t))*R+D*h
  p=C+A*1.51*R*cos(t)+B*1.48*R*sin(t)+D*1.39*h
  a=-A*sin(t)+B*cos(t);v=n.cross(a)
  disk('核孔通道',p+n*.016,a*.074,v*.074,navy)
  for k in range(8):ball('核孔复合体',p+.077*(a*cos(k*pi/4)+v*sin(k*pi/4))+n*.024,.032,lav)
group('04  核仁与染色质')
nuc=P+A*.105+B*.03
ball('核仁',nuc,.417,pink)
for i in range(92):
 t=rng.uniform(0,T);r=.38*sqrt(rng.random())
 ball('核仁颗粒',nuc+A*r*cos(t)+B*r*sin(t)+D*sqrt(.417**2-r**2),rng.uniform(.011,.029),berry)
for j in range(6):
 h=rng.random()*T
 def dna(u):
  t=u*T+j*.89+.115*sin(10*T*u+h)
  r=.57+.075*j+.074*sin(17*T*u+h)+.045*cos(29*T*u)
  return P+(A*cos(t)+B*sin(t))*r+D*(.065+.045*sin(12*T*u+h))
 tube('间期染色质',arc(dna,320),.015+.002*j,dark if j%2 else purple)
 for i in range(32):ball('染色质颗粒',dna(rng.random()),rng.uniform(.023,.039),dark)
group('05  粗面内质网  |  膜与核糖体')
def er(u,w):
 t=2.26+2.65*u+.1*sin(k)
 r=1.51+.17*k+.055*sin(12*u+k)+.05*sin(23*u+.3*k)+.08*w
 return C+Vector((r*cos(t),.927*r*sin(t),-.45+.92*w+.09*cos(11*u+k)-.062*k))
for k in range(5):
 grid('扁平膜囊',er,84,8,blue,.071)
 tube('扁囊边缘',arc(lambda u:er(u,1),108),.057,sky)
 for i in range(30):
  ball('附着核糖体',er((i+.5)/30,1)+W*.054,.046,navy)
for j in range(3):
 tube('与外核膜相接的膜管',arc(lambda u:C+Vector((-(1.29+.88*u),.48-.46*j+.038*sin(u*8),.16-.19*u))),.099,blue)
group('06  光面内质网  |  管状网络')
jade=mat('光滑膜面','37D7A4')
def ser(i,u):
 return Vector((-.22+2.18*u+.105*sin(14*u+i),1.58+.157*i+.15*cos(12*u+i*.55)+.34*sin(3.8*u),.10+.14*sin(10*u+.6*i)))
for i in range(6):
 tube('光面内质网',arc(lambda u:ser(i,u)),.069,jade)
 if i==5:break
 for j in range(4):
  u=.12+.218*j+.06*sin(i+j)
  tube('网状分支',arc(lambda t:ser(i,u).lerp(ser(i+1,u+.086),t)+W*.09*sin(pi*t),16),.054,jade)
tube('内质网连通部',arc(lambda u:Vector((-2.04+1.95*u,1.61+.34*u+.59*sin(pi*u),.09+.14*(1-u)))),.084,green)

group('07  线粒体  |  内外膜、嵴与线粒体 DNA')
rust=mat('膜间隙','992932');mtd=mat('线粒体 DNA','73214B')
def mito(c,a,L,H,tilt):
 c=Vector(c);x=U*cos(a)+V*sin(a);y0=V*cos(a)-U*sin(a);y=y0*cos(tilt)+W*sin(tilt);z=x.cross(y)
 p,X,Y=shell('线粒体外膜',c,x*L,y*H,z*H,red,.36)
 disk('膜间隙',p,X,Y,rust);circle('外膜边缘',p,X,Y,1,.037,coral)
 p=p+z*.012;X*=.924;Y*=.845
 disk('基质',p,X,Y,coral)
 # The contour of the inner membrane folds inward and returns to the same side.
 points=[]
 for side in (1,-1):
  for j in range(481):
   t=pi*j/480;u=-side*cos(t);fold=0
   for k in range(4):
    center=-.72+k*.412+(.206 if side==-1 else 0)
    fold+=math.exp(-((u-center)/.080)**4)*(1.19+.24*sin(7*k+tilt))
   points.append(p+X*u+Y*(side*sin(t)*(1-fold))+z*.046)
 grid('内膜及其折叠',lambda i,j:points[round(i*(len(points)-1))]+z*(j-.5)*.085,len(points)-1,1,red,.013)
 tube('内膜嵴截面',points,.021,cream,True)
 tube('环状线粒体 DNA',arc(lambda t:p+X*(.306+.066*cos(T*t))+Y*(.578+.121*sin(T*t))+z*.104,48),.012,mtd,True)
mito((-3.85,.54,.21),1.28,.949,.405,-.38)
mito((-2.32,-2.17,.09),-.36,.97,.435,.37)
mito((2.68,2.03,.18),-.55,.958,.438,-.26)
mito((2.27,-2.37,.16),.41,1.065,.465,.37)
group('08  高尔基体  |  顺面与反面')
G=Vector((2.18,-.18,.08));gx=Vector((.77,.638,0));gy=Vector((.638,-.77,0))
gms=[mat('高尔基体 · 顺面至反面',h) for h in ['FFD984','FFC453','FFAD41','F98C35','E66832','D7542F']]
for k in range(6):
 def gol(u,w):
  d=2*u-1
  return G+gx*(d*(1-.045*k+.08*sin(k))+.066*cos(k))+gy*(.184*k-.54+.34*d*d+.042*sin(8*u+k*.79))+W*(.54*w+.11*d+.079*cos(k+5*u))
 grid('顺面扁囊' if k<2 else '反面扁囊' if k>=4 else '中间扁囊',gol,72,7,gms[k],.085)
 tube('扁囊边缘',arc(lambda u:gol(u,1)),.073,gms[k])
 for i in (0,1):ball('扁囊膨大端',gol(i,1),.105,gms[k])
for i in range(26):
 t=rng.uniform(-1.48,1.53)
 ball('运输囊泡',G+gx*1.13*sin(t)+gy*(1.02*cos(t)+rng.uniform(-.06,.23))+W*rng.uniform(.19,.55),rng.uniform(.05,.118),gold if i%2 else sun)
group('09  中心体  |  两个正交中心粒与中心粒周物质')
M=Vector((.34,-1.52,.32))
def centriole(c,d,v,scale=1):
 a=d.cross(v)
 for j in range(9):
  t=T*j/9;r=v*cos(t)+a*sin(t);tang=a*cos(t)-v*sin(t)
  for k in range(3):
   q=c+scale*(r*(.183+.027*k)+tang*.037*(k-1))
   tube('三联微管 · ABC'[0:4]+'ABC'[k],[q-d*.336*scale,q+d*.336*scale],.024*scale,mint if k==0 else pale)
   circle('管口',q+d*.337*scale,r,tang,.018*scale,.008*scale,rim)
ax=Vector((.50,.28,.819)).normalized();by=Vector((-.28,.50,0)).normalized()
centriole(M+Vector((-.24,.08,0)),ax,by)
centriole(M+Vector((.28,-.07,0)),by,ax)
for i in range(42):
 t=rng.random()*T
 ball('中心粒周物质',M+Vector((.55*cos(t),.36*sin(t),rng.uniform(-.29,-.17))),rng.uniform(.022,.05),rim)
group('10  微管  |  中心体向外放射')
mt=mat('微管青','73D4C9',.38,.09);act=mat('肌动蛋白','FF916A');inter=mat('中间纤维','A28BCD')
for j in range(22):
 t=T*j/22+.15
 start=M+Vector((.46*cos(t),.34*sin(t),-.17));dest=radial(t,.89,-.12)
 def track(u):
  return start.lerp(dest,u)+Vector((.43*sin(pi*u)*cos(3*t),sin(pi*u)*.35*sin(4*t),-(.57+.3*cos(t))*sin(pi*u)))
 tube('微管',arc(track),.017,mt)
group('11  微丝  |  膜下皮质网')
for j in range(32):
 t=T*j/32
 for k in range(2):
  tube('微丝',arc(lambda u:radial(t+.51*u,.907+.031*cos(7*u+k*pi+j)+.012*sin(22*u),-.034+.026*sin(14*u)),38),.011,act)
group('12  中间纤维  |  核周支撑网')
for i in range(16):
 t=T*i/16
 a=C+Vector((1.57*cos(t),1.58*sin(t),-.36));c=radial(t+.79,.864,-.29)
 tube('中间纤维',arc(lambda u:a.lerp(c,u)+Vector((.22*sin(10*u+i),.19*cos(12*u+i),-.26*sin(pi*u)))),.015,inter)
group('13  溶酶体')
for c,r in [((-2.46,2.28,.18),.304),((3.94,-.79,.21),.264),((-.64,-2.78,.16),.23)]:
 ball('溶酶体',c,r,berry)
 for i in range(24):
  t=T*rng.random();h=rng.random()
  ball('膜表面颗粒',Vector(c)+r*Vector((cos(t)*sqrt(1-h*h),sin(t)*sqrt(1-h*h),h)),.034,pink)
group('14  过氧化物酶体')
lime=mat('过氧化物酶体','A3D949')
for c,r in [((3.82,.68,.14),.315),((-.87,2.97,.2),.255),((-3.52,-1.06,.04),.231)]:
 ball('过氧化物酶体',c,r,lime)
group('15  内体与脂滴')
ice=mat('内体膜','428CE4');see(ice,.42)
for c in [(1.14,-.82,.34),(-1.73,2.76,.1)]:
 ball('多泡内体',c,.285,ice)
 for j in range(8):ball('腔内小泡',Vector(c)+Vector((.15*cos(j*T/8),.15*sin(j*T/8),.083*sin(j*4))),.064,sky)
honey=mat('脂滴','F7C234',.2)
for c,r in [((.52,3.06,.12),.24),((.91,3.14,.08),.154),((.82,2.85,.1),.096),((.47,-2.86,.14),.19)]:ball('脂滴',c,r,honey)
group('16  游离核糖体')
for j in range(68):
 p=radial(T*rng.random(),rng.uniform(.45,.845),rng.uniform(-.25,.02))
 for k in range(rng.randint(2,5)):
  ball('游离核糖体',p+Vector((.066*k,.055*sin(2*k+j),.014*k)),.037,navy)

group('17  摄影与照明')
cam=link(b.data.objects.new('剖面视角',b.data.cameras.new('正交镜头')),None)
cam.data.type='ORTHO';cam.data.ortho_scale=11.42;cam.location=W*22;cam.rotation_euler=(0,0,0);s.camera=cam
def lamp(pos,power,size,color):
 l=b.data.lights.new('柔光','AREA');l.energy=power;l.shape='DISK';l.size=size;l.color=color
 o=link(b.data.objects.new('柔光',l),None);o.location=pos;o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
lamp((-4,4,9),1150,5,(1,.9,.83));lamp((6,-4,4),710,5,(.75,.91,1));lamp((-3,-6,3),630,4,(.71,1,1))
s.world=b.data.worlds.new('深海蓝');s.world.color=(.012,.032,.064)
world=s.world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.005,.016,.032,1)
s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True
s.view_settings.look='AgX - Medium High Contrast'
s.render.resolution_percentage=100;s.render.resolution_x=1200;s.render.resolution_y=1200
s.render.image_settings.file_format='PNG'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False;v.shading.color_type='MATERIAL';v.shading.show_cavity=True
b.ops.object.select_all(action='DESELECT')
def gpu():
 try:
  prefs=b.context.preferences.addons['cycles'].preferences
  prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  if any(d.use for d in prefs.devices):s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
 except Exception:pass

main=s;maincam=cam
s=b.data.scenes.new('动物细胞 V2 · 局部放大')
b.context.window.scene=s
s.world=main.world
s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True;s.view_settings.look='AgX - Medium High Contrast'
s.render.resolution_x=2560;s.render.resolution_y=1600;s.render.resolution_percentage=100
group('A  放大视角与灯光')
cam=link(b.data.objects.new('局部剖面',b.data.cameras.new('图版镜头')),None)
cam.data.type='ORTHO';cam.data.ortho_scale=16;cam.location=W*22;cam.rotation_euler=(0,0,0);s.camera=cam
lamp((-4,4,9),1180,5,(1,.9,.85));lamp((6,-2,6),780,5,(.74,.91,1));lamp((0,5,2),360,4,(.62,1,.89))
group('B  细胞膜 · 双层磷脂与胆固醇')
heads=mat('亲水头部','45CBD5');tails=mat('疏水尾部','39829A');sugar=mat('糖链','A3E352');chol=mat('胆固醇','F9C14E')
for i in range(39):
 x=(i-19)*.238
 for j in range(4):
  for sign in (-1,1):
   if abs(x+2.38)<.39 or abs(x-1.19)<.39:continue
   p=Vector((x+.028*sin(i+j),1.52+.059*sin(x*1.7)+.071*j+.635*sign,-.24*j))
   ball('磷脂亲水头',p,.115,heads)
   for k in (-1,1):
    tube('磷脂疏水尾',arc(lambda t:p+Vector((k*.05+.03*sin(7*t+i),-sign*.57*t,.012*sin(t*9))),10),.030,tails)
for x in (-3.68,-1.06,.34,2.72,3.82):
 for j in range(3):ball('胆固醇',Vector((x+.02*j,1.24+.14*j,.165)),.084,chol)
group('C  跨膜蛋白、糖蛋白与糖脂')
for i in range(6):
 t=i*T/6
 tube('跨膜蛋白亚基',arc(lambda u:Vector((-2.38+.26*cos(t+.89*u),.56+1.95*u,.24*sin(t+.89*u))),28),.176,purple)
for j in range(5):
 t=T*j/5
 ball('糖蛋白 · 蛋白质',Vector((1.19+.239*cos(t),1.55+.21*sin(t),.17*sin(t))),(.245,.845,.241),pink)
for x in (1.19,3.57):
 yy=2.51 if x<2 else 2.23
 for a in (-1,1):
  path=[(x,yy-.12,.06),(x,yy+.23,.06),(x+.201*a,yy+.44,.06),(x+.245*a,yy+.68,.06)]
  tube('糖链连接',path,.037,sugar)
  for p in path[1:]:ball('胞外糖基',p,.103,sugar)
group('D  中心粒横切 · 九组三联微管')
centriole(Vector((-4.5,-2.23,0)),W,U,4.68)
group('E  线粒体剖面 · 内膜与嵴')
mito((2.58,-2.22,0),.082,2.72,1.22,-.26)
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.camera=cam;a.spaces.active.region_3d.view_perspective='CAMERA'
s.render.filepath='//Cell-V2-Details.png'
b.context.window.scene=main
s=main;detailcam=cam;cam=maincam

group('18  中文标注')
s.render.resolution_x=2560;s.render.resolution_y=1600;cam.data.ortho_scale=16.0
font=b.data.fonts.load(os.path.join(os.environ['WINDIR'],'Fonts','msyh.ttc'))
def ink(name,col):
 m=mat(name,'FFFFFF');t=m.node_tree;e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1)
 t.links.new(e.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]);return m
txt=ink('标题文字',(1.9,2,2));accent=ink('提示文字',(.26,1.12,1.1));line=ink('指引线',(.8,1.38,1.6));shadow=ink('描边',(.005,.021,.045))
def xy(x,y,z=6):return x*U+y*V+z*W
def typeface(msg,x,y,h,m,side='LEFT'):
 d=b.data.curves.new(msg,'FONT');d.body=msg;d.font=font;d.align_x=side;d.align_y='CENTER';d.size=h
 o=link(b.data.objects.new(msg,d),m);o.rotation_euler=cam.rotation_euler;o.location=xy(x,y,6.4)

def call(msg,y,x0,y0,d):
 path=[xy(d*5.47,y),xy(d*5.18,y),xy(x0,y0)]
 tube('底线',path,.017,shadow);tube('引线',[p+.04*W for p in path],.008,line)
 ball('锚点',xy(x0,y0,6.09),.055,shadow);ball('锚点',xy(x0,y0,6.16),.032,txt)
 typeface(msg,d*5.59,y,.283,txt,'LEFT' if d>0 else 'RIGHT')
typeface('动物细胞  /  斜切面',-7.61,4.51,.435,txt)
typeface('01   •   ANIMAL CELL',7.58,4.51,.266,accent,'RIGHT')
typeface('间期细胞示意   ·   各结构不按同一比例绘制',-7.61,-4.58,.236,accent)
for n,y,x0,y0 in [('细胞膜',3.64,-2.29,3.29),('内体',2.98,-1.73,2.76),('溶酶体',2.33,-2.46,2.28),('核孔复合体',1.65,-.22,1.44),('染色质',1.14,-1.59,.91),('核仁',.71,-1.19,.51),('粗面内质网',.12,-3.22,.36),('过氧化物酶体',-.54,-3.52,-1.06),('附着核糖体',-1.24,-2.55,-1.08),('游离核糖体',-1.65,-3.16,-1.53),('中心体',-1.96,.05,-1.43),('线粒体',-2.78,-2.32,-2.17),('微丝',-3.81,-1.74,-3.42)]:
 call(n,y,x0,y0,-1)
for n,y,x0,y0 in [('脂滴',3.67,.52,3.06),('光面内质网',2.96,1.05,2.35),('线粒体嵴',2.15,2.61,2.09),('中间纤维',1.32,3.40,1.39),('顺面',.53,1.86,.26),('高尔基体',-.10,2.24,-.09),('反面',-.69,2.50,-.48),('运输囊泡',-1.29,2.76,-1.23),('微管',-2.01,1.49,-1.89),('线粒体 DNA',-2.86,2.45,-2.07),('细胞质基质',-3.68,1.0,-2.47)]:
 call(n,y,x0,y0,1)
def fixed_text():
 b.context.view_layer.update()
 dg=b.context.evaluated_depsgraph_get()
 for o in list(g.objects):
  if o.type=='FONT':
   me=b.data.meshes.new_from_object(o.evaluated_get(dg))
   new=b.data.objects.new(o.name+' · 字形',me);g.objects.link(new);new.matrix_world=o.matrix_world.copy()
   if not me.materials:me.materials.append(o.active_material)
   b.data.objects.remove(o,do_unlink=True)
 return g
mainlabels=fixed_text()


s=detailcam.users_scene[0];b.context.window.scene=s;cam=detailcam
group('F  图版标注')
typeface('细胞结构  /  局部放大',-7.61,4.51,.435,txt)
typeface('02   •   STRUCTURAL DETAILS',7.58,4.51,.266,accent,'RIGHT')
typeface('细胞外侧',-4.62,3.21,.27,accent)
typeface('细胞质侧',-4.62,.10,.27,accent)
for n,y,x0,y0 in [('跨膜蛋白',2.83,-2.4,2.28),('亲水头部',2.21,-4.27,2.16),('疏水尾部',1.55,-4.02,1.62),('胆固醇',.79,-3.66,1.39)]:call(n,y,x0,y0,-1)
for n,y,x0,y0 in [('胞外糖链',3.47,1.43,3.18),('糖脂',2.73,3.57,2.21),('糖蛋白',.65,1.2,1.02)]:call(n,y,x0,y0,1)
tube('分隔线',[xy(-7.6,-.37),xy(7.6,-.37)],.006,mt)
typeface('中心粒横截面',-4.50,-3.82,.33,txt,'CENTER')
typeface('九组三联微管',-4.50,-4.28,.245,accent,'CENTER')
typeface('线粒体剖面',2.58,-3.82,.33,txt,'CENTER')
typeface('内膜向基质折叠形成嵴',2.58,-4.28,.245,accent,'CENTER')
for n,y,x0,y0 in [('外膜',-1.06,4.02,-1.25),('内膜嵴',-2.62,3.74,-2.14),('线粒体 DNA',-1.67,3.27,-1.60)]:call(n,y,x0,y0,1)

dlabels=fixed_text()
for scene,lab,name in [(main,mainlabels,'Cell-V2-CN'),(s,dlabels,'Cell-V2-Details')]:
 scene.render.filepath='//'+name+'.png'
 scene.render.resolution_percentage=100
 scene.cycles.samples=36
 lab.hide_viewport=True
 b.context.window.scene=scene
 for area in b.context.screen.areas:
  if area.type=='VIEW_3D':
   view=area.spaces.active
   view.camera=scene.camera
   view.region_3d.view_perspective='CAMERA'
   view.overlay.show_overlays=False
   view.shading.color_type='MATERIAL'
   view.shading.show_cavity=True
   view.region_3d.view_camera_zoom=12
 print(scene.name,len(scene.objects),len(scene.collection.children))
b.context.window.scene=main
for ob in main.objects:
 if ob.name.startswith("细胞质基质") and ob.type=="MESH" and ob.active_material and ob.active_material.name.startswith("水合细胞质"):ob.hide_set(True)
b.ops.wm.save_as_mainfile(filepath=str(out/'AnimalCell-V2.blend'))
def draw(scene,name):
 global s
 s=scene;b.context.window.scene=s;gpu()
 s.render.filepath=str(out/name)
 b.ops.render.render(write_still=True)
detail=detailcam.users_scene[0]
draw(detail,'Cell-V2-Details.png')
draw(main,'Cell-V2-CN.png')
mainlabels.hide_render=True
maincam.data.ortho_scale=11.45
main.render.resolution_x=2200;main.render.resolution_y=1840
draw(main,'Cell-V2.png')

