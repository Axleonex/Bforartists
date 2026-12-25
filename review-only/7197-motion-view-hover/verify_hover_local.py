# SPDX-License-Identifier: GPL-2.0-or-later

"""Isolated native Motion View pointer qualification for the archived build.
Run with --factory-startup --disable-autoexec --enable-event-simulate.
Uses real MOUSEMOVE processing via the application's window test API. The
prototype diagnostics read the actual cache state; no hover-frame override.
"""
import bpy, json, time, traceback
from pathlib import Path
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d

out=Path(__file__).parent
log=out/'wrist-hover-events.jsonl'
log.write_text('',encoding='utf-8')
w=a=r=None
start=time.monotonic()
points={}
schedule=[]
snapshots={}
def record(d):
    with log.open('a',encoding='utf-8') as f: f.write(json.dumps(d)+'\n')
def cmd(name,**kw):
    with bpy.context.temp_override(window=w,area=a,region=r):
        result=bpy.ops.anim.bfa_motion_view_set(name=name,**kw)
    assert result=={'FINISHED'}, (name,result)
def query(name):
    path=out/(name+'-hover-diagnostic.json')
    cmd(name,text=str(path))
    return json.loads(path.read_text(encoding='utf-8'))
def setup():
    global w,a,r,start
    try:
        assert not bpy.app.background
        w=bpy.context.window_manager.windows[0]
        a=next(x for x in w.screen.areas if x.type=='VIEW_3D')
        r=next(x for x in a.regions if x.type=='WINDOW')
        with bpy.context.temp_override(window=w,area=a,region=r):
            assert bpy.context.scene.frame_current==4
            assert bpy.ops.anim.bfa_motion_view_run('INVOKE_DEFAULT')=={'FINISHED'}
        cmd('show_all',value=0)
        rec={'phase':'setup','build':bpy.app.build_hash.decode(),'bforartists':bpy.app.version_string}
        import gpu
        rec['backend']=gpu.platform.backend_type_get()
        record(rec)
        start=time.monotonic()
        bpy.app.timers.register(guarded(warm),first_interval=.5)
    except Exception:
        fail()
def guarded(fn):
    def run():
        try:
            return fn()
        except Exception:
            fail()
            return None
    return run
def fail():
    record({'error':traceback.format_exc()})
    bpy.ops.wm.quit_blender()
def warm():
    paths=query('dump_paths')
    wrist=next((x for x in paths if x['bone'] and 'Wrist' in x['label'] and 15 in x['frames'] and 16 in x['frames']),None)
    if wrist is None:
        assert time.monotonic()-start<40,'No native Wrist path became ready'
        return .5
    space=a.spaces.active
    for f in (15,16):
        i=wrist['frames'].index(f)
        assert wrist['flags'][i]&1
        v=location_3d_to_region_2d(r,space.region_3d,Vector(wrist['pos'][i]))
        assert v is not None
        points[f]=v
    distance=(points[15]-points[16]).length
    if distance<80:
        space.region_3d.view_distance*=.8
        assert time.monotonic()-start<40,'Could not zoom to clearly spaced samples'
        return .35
    mid=points[15].lerp(points[16],.5)
    off=mid+Vector((0,100 if mid.y+100<r.height-12 else -100))
    for v in (points[15],points[16],mid,off):
        assert 12<v.x<r.width-12 and 12<v.y<r.height-12,(v,r.width,r.height)
    record({'phase':'geometry','sample_distance_px':distance,'viewport':[r.width,r.height]})
    schedule.extend([('initial_off',off),('frame15',points[15]),('middle_forward',mid),
        ('frame16',points[16]),('middle_reverse',mid),('frame15_reverse',points[15]),('final_off',off)])
    next_point()
    return None
def next_point():
    name,local=schedule.pop(0)
    x,y=round(r.x+local.x),round(r.y+local.y)
    w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    bpy.app.timers.register(guarded(lambda:sample(name,x,y)),first_interval=1.5)
def sample(name,x,y):
    status=query('stat')
    ghosts=query('ghosts')
    scene=w.scene
    assert scene.frame_current==4
    snapshots[name]=dict(edit=[g['frame'] for g in ghosts if g['edit'] and g['alpha']>.04],
                         visible=[g['frame'] for g in ghosts if g['alpha']>.1], status=status)
    record({'phase':name,'pointer':[x,y],**snapshots[name]})
    if schedule:
        next_point()
    else:
        assert snapshots['frame15']['status']['pick_valid'] and snapshots['frame16']['status']['pick_valid'], 'Endpoint pointer picks did not register'
        assert snapshots['final_off']['status']['picks']>snapshots['initial_off']['status']['picks'], 'Native picker did not process events'
        assert not snapshots['final_off']['status']['pick_valid'], 'Off-path check not actually off the path'
        assert snapshots['initial_off']['visible'] and snapshots['frame15']['visible'] and snapshots['frame16']['visible'], 'No rendered ghost plan to compare'
        fallback=snapshots['final_off']['visible']
        assert fallback and fallback==snapshots['initial_off']['visible'], 'Off-path controls disagree'
        assert all(snapshots[k]['visible']!=fallback for k in ('frame15','frame16')), 'Endpoints do not draw hover sections'
        reproduced=[k for k in ('middle_forward','middle_reverse') if snapshots[k]['visible']==fallback]
        record({'verdict':'ARCHIVE_FLICKER_REPRODUCED' if reproduced else 'NO_FALLBACK_OBSERVED',
                'fallback_midpoints':reproduced,'playhead':scene.frame_current})
        bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(setup,first_interval=2)
