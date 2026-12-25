"""Blender-only output adapter. Reads allowed input calibration, never GT."""
from pathlib import Path
import json
import hashlib
import bpy
import numpy as np
from mathutils import Matrix


def finish():
    work = Path.cwd()
    task = json.loads((work / 'input/task.json').read_text())
    allowed = {c['id'] for c in task['classes']}
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
    if not meshes:
        raise ValueError('Scene has no visible meshes')
    missing = []
    for obj in meshes:
        parent = obj
        while parent is not None and 'semantic_id' not in parent:
            parent = parent.parent
        value = parent.get('semantic_id') if parent is not None else None
        if not isinstance(value, int) or value not in allowed:
            missing.append(obj.name)
    if missing:
        raise ValueError('Set integer semantic_id on each mesh or its parent: ' + repr(missing[:30]))
    views = task['views']
    estimate = None
    if 'K_rgb' not in views[0]:
        estimate = json.loads((work / 'camera_estimate.json').read_text())['K_rgb']
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.cycles.seed = 0
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.use_motion_blur = False
    scene.render.use_border = False
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    cameras = []
    (work / 'checks').mkdir(exist_ok=True)
    (work / 'build_complete.json').unlink(missing_ok=True)
    for index, view in enumerate(views):
        K = np.asarray(view.get('K_rgb', estimate), dtype=float)
        if K.shape != (3, 3) or not np.isfinite(K).all() or min(K[0, 0], K[1, 1]) <= 0:
            raise ValueError('Invalid camera K_rgb')
        width, height = view['image_size']
        T = np.asarray(view.get('T_target_from_camera', np.eye(4)))
        name = f'AWSM_VIEW_{index}'
        cam = bpy.data.objects.get(name)
        if cam is None:
            cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
            scene.collection.objects.link(cam)
        cam.matrix_world = Matrix((T @ np.diag([1., -1., -1., 1.])).tolist())
        cam.data.type = 'PERSP'
        cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.sensor_width = 36
        cam.data.lens = K[0, 0] * 36 / width
        ratio = K[0, 0] / K[1, 1]
        cam.data.shift_x = ((width - 1) / 2 - K[0, 2]) / width
        cam.data.shift_y = (K[1, 2] - (height - 1) / 2) * ratio / width
        cam.data.clip_start = .001
        cam.data.clip_end = 10000
        cam.data.dof.use_dof = False
        scene.render.pixel_aspect_x = max(1., 1 / ratio)
        scene.render.pixel_aspect_y = max(1., ratio)
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.resolution_percentage = max(1, round(100 * min(1, 640 / width)))
        scene.camera = cam
        scene.render.filepath = str(work / 'checks' / f'view_{index}.png')
        bpy.ops.render.render(write_still=True)
        cameras.append({'index': index, 'K_rgb': K.tolist(), 'T_target_from_camera': T.tolist(),
                        'calibration_source': 'input' if 'K_rgb' in view else 'model_estimate'})
    scene.camera = bpy.data.objects['AWSM_VIEW_0']
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(work / 'scene.blend'))
    (work / 'cameras.json').write_text(json.dumps(cameras, indent=2))
    (work / 'build_complete.json').write_text(json.dumps({'status': 'ok', 'meshes': len(meshes), 'views': len(views),
        'blend_sha256': hashlib.sha256((work / 'scene.blend').read_bytes()).hexdigest(),
        'code_sha256': hashlib.sha256((work / 'build_scene.py').read_bytes()).hexdigest()}))
    print('AWSM_BUILD_COMPLETE', len(meshes), 'meshes', len(views), 'previews')
