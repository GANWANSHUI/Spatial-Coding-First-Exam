"""Host-side calibrated export. Run with Blender --python, not normal Python.

Scene world coordinates must be OpenCV target-camera coordinates in metres.
Meshes (or parents) carry integer custom property semantic_id, using dataset IDs.
RGB uses fixed Cycles settings; z-depth/labels use opaque evaluated triangle hits.
"""
import json
import struct
import sys
import zlib
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def png_ids(path, values):
    values=np.asarray(values,np.uint8); h,w=values.shape
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    raw=b''.join(b'\0'+row.tobytes() for row in values)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+
                          chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))


def label(obj):
    while obj is not None:
        if 'semantic_id' in obj:
            value=obj['semantic_id']
            if isinstance(value,int) and 0 <= value <= 255: return value
            raise ValueError(f'{obj.name}: semantic_id must be an integer in [0,255]')
        obj=obj.parent
    return 255


def geometry():
    deps=bpy.context.evaluated_depsgraph_get(); deps.update()
    vertices=[]; triangles=[]; labels=[]; missing=[]
    for instance in deps.object_instances:
        obj=instance.object
        if obj.type!='MESH' or obj.hide_render or not obj.visible_camera: continue
        mesh=obj.to_mesh(); mesh.calc_loop_triangles(); offset=len(vertices)
        transform=instance.matrix_world
        vertices.extend(transform@v.co for v in mesh.vertices)
        triangles.extend(tuple(offset+x for x in t.vertices) for t in mesh.loop_triangles)
        semantic=label(obj.original); labels.extend([semantic]*len(mesh.loop_triangles))
        if semantic==255: missing.append(obj.name)
        obj.to_mesh_clear()
    if not triangles: raise ValueError('No visible mesh triangles to evaluate')
    return BVHTree.FromPolygons(vertices,triangles,all_triangles=True), np.array(labels,np.uint8),missing


def ray_maps(tree, labels, size, K, T, near, far):
    w,h=size; K=np.asarray(K); T=np.asarray(T)
    y,x=np.indices((h,w)); rays=np.stack((x,y,np.ones_like(x)),axis=-1)@np.linalg.inv(K).T
    rays=rays.reshape(-1,3); rays/=np.linalg.norm(rays,axis=1,keepdims=True)
    directions=rays@T[:3,:3].T; origin=Vector(T[:3,3])
    depth=np.zeros(w*h,np.float32); ids=np.full(w*h,255,np.uint8)
    for i,d in enumerate(directions):
        vector=Vector(d); start=near/rays[i,2]
        hit=tree.ray_cast(origin+vector*start,vector,(far-near)/rays[i,2])
        if hit[0] is not None:
            depth[i]=near+hit[3]*rays[i,2]; ids[i]=labels[hit[2]]
    return depth.reshape(h,w),ids.reshape(h,w)


def camera(job):
    scene=bpy.context.scene; settings=job['renderer']; w,h=job['rgb_size']; K=np.asarray(job['K_rgb'])
    if abs(K[0,1])>1e-8: raise ValueError('Skew intrinsics are unsupported')
    data=bpy.data.cameras.new('BENCHMARK60_TARGET'); cam=bpy.data.objects.new('BENCHMARK60_TARGET',data)
    scene.collection.objects.link(cam);scene.camera=cam
    cam.matrix_world=Matrix(np.diag([1.,-1.,-1.,1.]).tolist())
    data.type='PERSP';data.sensor_fit='HORIZONTAL';data.sensor_width=36.;data.lens=K[0,0]*36/w
    ratio=K[0,0]/K[1,1]
    data.shift_x=((w-1)/2-K[0,2])/w;data.shift_y=(K[1,2]-(h-1)/2)*ratio/w
    data.clip_start=settings['clip_start_m'];data.clip_end=settings['clip_end_m'];data.dof.use_dof=False
    scene.render.pixel_aspect_x=max(1.,1/ratio);scene.render.pixel_aspect_y=max(1.,ratio)
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
    scene.render.use_border=False;scene.render.use_compositing=False;scene.render.use_sequencer=False
    scene.render.film_transparent=False;scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.cycles.samples=settings['samples'];scene.cycles.seed=settings['seed'];scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.use_motion_blur=False
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=settings['exposure'];scene.view_settings.gamma=settings['gamma']
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='8'
    return scene


def main(job_path):
    job=json.loads(Path(job_path).read_text()); folder=Path(job['output']);folder.mkdir(parents=True,exist_ok=True)
    effective=job.get('render_camera')
    if job.get('camera_policy') == 'model_estimate' and not effective:
        raise ValueError('Model-estimated camera must be resolved by the host before rendering')
    if effective:
        job['K_rgb']=effective['K_rgb'];job['K_depth']=effective['K_depth']
    (folder/'prediction.json').unlink(missing_ok=True)
    bpy.ops.wm.open_mainfile(filepath=job['scene_blend'],load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(job['renderer']['frame']);scene=camera(job)
    tree,labels,missing=geometry(); s=job['renderer']
    depth,sem=ray_maps(tree,labels,job['rgb_size'],job['K_rgb'],np.eye(4),s['clip_start_m'],s['clip_end_m'])
    if job['depth_size']!=job['rgb_size'] or not np.allclose(job['K_depth'],job['K_rgb']) or not np.allclose(job['T_target_from_depth_camera'],np.eye(4)):
        depth,_=ray_maps(tree,labels,job['depth_size'],job['K_depth'],job['T_target_from_depth_camera'],s['clip_start_m'],s['clip_end_m'])
    np.save(folder/'depth_m.npy',depth);png_ids(folder/'semantic.png',sem)
    scene.render.filepath=str(folder/'rgb.png');bpy.ops.render.render(write_still=True)
    metadata={k:job[k] for k in ['scene_id','target_frame_id','profile','contract_id','depth_kind']}
    metadata.update(producer='scfe_blender',blender_version=bpy.app.version_string,
                    render_camera=effective or {'source':'legacy_gt','K_rgb':job['K_rgb'],'K_depth':job['K_depth']},
                    unlabelled_meshes=missing,renderer=job['renderer'],triangles=len(labels),
                    geometry_visibility='opaque primary-ray intersection; no transparency or alpha cutout')
    (folder/'prediction.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print('BENCHMARK60_EXPORTED',job['scene_id'])


if __name__=='__main__': main(sys.argv[sys.argv.index('--')+1])
