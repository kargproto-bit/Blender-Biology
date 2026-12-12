"""Blender 5.3: blender -b --factory-startup --python-exit-code 1 -P AnimalCell-V2.1.py"""
import bpy as b, math, os
from math import pi, sin,cos
from pathlib import Path
from mathutils import Vector
if not b.app.background: raise RuntimeError("Run in background mode")
root=Path(__file__).resolve().parent
if not (root/'AnimalCell-V2.blend').is_file():root=root.parent/'outputs'
b.ops.wm.open_mainfile(filepath=str(root/'AnimalCell-V2.blend'))
s=b.context.scene
assert '斜切面' in s.name
s.name='动物细胞 V2.1 · 分解与重组'
groups={int(g.name[:2]):g for g in s.collection.children}
groups[18].hide_render=True
for ob in groups[2].objects:
 if ob.name.startswith('细胞质基质'):ob.hide_render=True
s.render.engine='BLENDER_WORKBENCH'
s.display.render_aa='8'
sh=s.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL';sh.show_specular_highlight=True
sh.show_cavity=True;sh.cavity_type='WORLD';sh.curvature_ridge_factor=1.25;sh.cavity_ridge_factor=1.12;sh.cavity_valley_factor=1.35
sh.show_object_outline=False;sh.background_type='WORLD'
s.world.color=(.004,.014,.033)
s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.fps=24;s.frame_start=1;s.frame_end=480;s.render.film_transparent=False
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath='//Cell-sequence/f'
cam=s.camera;cam.data.ortho_scale=20
def group(n):
 g=b.data.collections.new(n);s.collection.children.link(g);return g
rig=group('19  展示控制器');cards=group('20  动态教学标注')
def add(n,data=None,coll=rig):
 o=b.data.objects.new(n,data);coll.objects.link(o);return o
def mat(n,c):
 m=b.data.materials.new(n);m.diffuse_color=(*c,1);return m
white=mat('月白',(.92,.978,1));aqua=mat('水绿',(.24,.94,.82));muted=mat('浅蓝',(.47,.68,.85))
font=b.data.fonts.load(str(Path(os.environ['WINDIR'])/'Fonts'/'msyhbd.ttc'))
def caption(txt,x,y,size,color=white,align='CENTER'):
 d=b.data.curves.new(txt,'FONT');d.font=font;d.body=txt;d.size=size;d.align_x=align;d.align_y='CENTER';d.resolution_u=5
 o=add(txt,d,cards);o.location=(x,y,7.2);d.materials.append(color);return o
def key(o,k,f,val):
 setattr(o,k,val);o.keyframe_insert(data_path=k,frame=f)
def show(o,f1,f2):
 for f,size in [(f1-1,0),(f1+5,1),(f2-5,1),(f2+1,0)]:
  key(o,'scale',f,(size,)*3)
def parent(ob,p):
 ob.parent=p;ob.matrix_parent_inverse=p.matrix_world.inverted()
T=2*pi
def ease(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
caption('动物细胞   /   结构与功能',-9.49,5.02,.463,white,'LEFT')
caption('间期细胞示意    ·    非等比例',9.49,5.02,.298,muted,'RIGHT')
show(caption('六种结构的分解与重组',0,-4.86,.43,aqua),1,36)
show(caption('观察各结构在细胞内的相对位置',0,-4.86,.39,aqua),396,439)
show(caption('结构归位',0,-4.86,.42,aqua),441,480)
mitos=list(groups[7].objects)
assert len(mitos)==28
parts=[
 ('细胞核','储存大部分遗传信息',list(groups[3].objects)+list(groups[4].objects),(-1.05,.48,.16),(-7.32,3.23),.70),
 ('粗面内质网','附着的核糖体合成分泌蛋白等',list(groups[5].objects),(-2.10,.07,.08),(-7.32,-.03),.57),
 ('线粒体','通过氧化磷酸化生成 ATP',mitos[7:14],(-2.32,-2.17,.09),(-7.32,-3.28),1.49),
 ('光面内质网','参与脂质合成',list(groups[6].objects),(-.06,2.05,.05),(7.32,3.23),.93),
 ('高尔基体','修饰、分选和包装蛋白质等',list(groups[8].objects),(2.24,-.24,.2),(7.32,-.03),.90),
 ('中心体','组织微管，参与纺锤体形成',list(groups[9].objects),(.34,-1.52,.32),(7.32,-3.28),1.87)]
for i,(name,func,obs,home,dest,scale) in enumerate(parts):
 start=37+i*60;finish=450-4*(5-i)
 s.timeline_markers.new(name,frame=start)
 ctrl=add('%02d  '%(i+1)+name);ctrl.location=home;ctrl.empty_display_type='PLAIN_AXES';ctrl.empty_display_size=.4
 b.context.view_layer.update()
 for ob in obs:parent(ob,ctrl)
 show(caption('%02d    '%(i+1)+name,dest[0],dest[1]-1.36,.388),start+17,finish-14)
 show(caption(name+'   ·   '+func,0,-4.86,.391,aqua),start,start+58)
 for f in range(start,finish+1):
  open_=ease((f-start)/23);ret=ease((f-finish+28)/28)
  t=open_-ret
  loc=Vector(home).lerp(Vector((*dest,2.6)),t);loc.z+=1.4*sin(pi*t)
  r=ease((f-start-14)/43);rot=(.25*sin(2*T*r),.70*sin(T*r),(.18 if i%2 else -.18)*sin(pi*t)+.16*sin(T*r))
  key(ctrl,'location',f,loc);key(ctrl,'rotation_euler',f,rot)
  key(ctrl,'scale',f,(1+(scale-1)*t,)*3)
s.timeline_markers.new('重组',frame=401)
s.frame_set(1)
b.context.view_layer.update()
dg=b.context.evaluated_depsgraph_get()
for o in list(cards.objects):
 me=b.data.meshes.new_from_object(o.evaluated_get(dg))
 ob=add(o.name+' 字形',me,cards);ob.location=o.location
 if not me.materials:me.materials.append(o.active_material)
 if o.animation_data:
  ob.animation_data_create();ob.animation_data.action=o.animation_data.action;ob.animation_data.action_slot=o.animation_data.action_slot
 b.data.objects.remove(o,do_unlink=True)
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.use_local_camera=False;v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False;v.shading.color_type='MATERIAL';v.shading.light='STUDIO';v.shading.studio_light='paint.sl';v.shading.show_cavity=True
s.frame_set(1)

# Confirm all six groups return to the original transforms after the exploded view.
for f in (1,480):
 s.frame_set(f)
 for o,part in zip(rig.objects,parts):
  assert (o.location-Vector(part[3])).length < 1e-5
  assert max(abs(v) for v in o.rotation_euler)<1e-5
  assert all(abs(v-1)<1e-5 for v in o.scale)
s.frame_set(1)
dst=root/'AnimalCell-V2.1.blend'
if dst.exists():raise FileExistsError(dst)
b.ops.wm.save_as_mainfile(filepath=str(dst))

