# measured from the exported file: do planted paws slide or sink, do clips loop?
import bpy,sys;from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.fps=30;bpy.ops.import_scene.gltf(filepath=sys.argv[-1]);rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');b=max((o for o in bpy.data.objects if o.type=='MESH' and o.name!='hair'),key=lambda o:len(o.data.vertices))
for t in rig.animation_data.nla_tracks:t.mute=True
paw={}
for v in b.data.vertices:
    c=v.co
    if c.z<.012:
        paw.setdefault(('front' if c.y<0 else 'hind')+('_l' if c.x>0 else '_r'),[]).append(v.index)
for n,k,st,cyc in(('walk',30,.235,.62),('trot',18,.27,.46),('run',14,.33,.29),('idle',120,0,1)):
    a=next(a for a in bpy.data.actions if a.name.split('_')[0]==n);ad=rig.animation_data;ad.action=a
    if ad.action_slot is None:ad.action_slot=ad.action_suitable_slots[0]
    P=[];lo=[]
    for f in range(k+1):
        S.frame_set(f);m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;Q=[v.co.copy() for v in m.vertices];P.append({q:sum((Q[i] for i in I),V())/len(I) for q,I in paw.items()});lo.append(min(v.z for v in Q))
        if f==0:first=Q
    loop=max((x-y).length for x,y in zip(first,Q));sp=st/cyc/k;sl=[]
    for q in paw:
        for f in range(k):
            if P[f][q].z<.009 and P[f+1][q].z<.009:sl.append(abs(P[f+1][q].y-P[f][q].y-sp)*1000)
    print('PAWS',n,'loop gap mm',round(loop*1000,2),'lowest point mm',round(min(lo)*1000,1),'planted paw slide mm per frame: mean',round(sum(sl)/max(1,len(sl)),2),'max',round(max(sl or[0]),2),'n',len(sl))
