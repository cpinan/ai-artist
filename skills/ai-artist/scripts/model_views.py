"""Render each .glb alone from two fixed views with one light, for model_score.py.

    blender -b --factory-startup --python-exit-code 1 --python model_views.py -- views_ref/ box.json ref/*.glb
    blender -b --factory-startup --python-exit-code 1 --python model_views.py -- views_mine/ box.json mine/*.glb

box.json keeps the size of the first set, so the second is framed the same. File names must match."""
import bpy,sys,math,json,os; from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; out,bx=a[0],a[1]; fs=a[2:]; B=json.load(open(bx)) if os.path.exists(bx) else {}; os.makedirs(out,exist_ok=True)
for f in fs:
    n=os.path.basename(f)[:-4]; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update()
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    if n not in B:
        P=[o.matrix_world@v.co for o in ms for v in o.data.vertices]; B[n]=[[min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]]; json.dump(B,open(bx,'w'))
    lo,hi=map(Vector,B[n]); c=(lo+hi)/2; k=2/(hi-lo).length
    e=bpy.data.objects.new('e',None); s.collection.objects.link(e); [setattr(o,'parent',e) for o in list(bpy.data.objects) if o.parent is None and o is not e]
    s.world=bpy.data.worlds.new('w'); s.world.use_nodes=True; b=s.world.node_tree.nodes['Background']; b.inputs[0].default_value=(.55,.6,.75,1); b.inputs[1].default_value=.8
    for r,p,q in (((45,0,30),3,(1,1,1)),((60,0,-60),1.2,(1,.7,.85)),((110,0,170),1.5,(.6,.8,1))):
        d=bpy.data.lights.new('l','SUN'); d.energy=p; d.color=q; d.angle=.3; o=bpy.data.objects.new('l',d); o.rotation_euler=[math.radians(v) for v in r]; s.collection.objects.link(o)
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(cam); cam.location=(0,-20,0); cam.rotation_euler=(math.pi/2,0,0); cam.data.type='ORTHO'; cam.data.ortho_scale=2.02; s.camera=cam
    s.render.engine='BLENDER_EEVEE'; s.eevee.taa_render_samples=24; s.render.film_transparent=True; s.render.resolution_x=s.render.resolution_y=560; s.view_settings.view_transform='Standard'
    for v,(x,z) in enumerate(((24,38),(20,218))):
        e.matrix_world=Matrix.Rotation(math.radians(x),4,'X')@Matrix.Rotation(math.radians(z),4,'Z')@Matrix.Scale(k,4)@Matrix.Translation(-c); s.render.filepath=f'{os.path.abspath(out)}/{n}_{v}.png'; bpy.ops.render.render(write_still=True)
