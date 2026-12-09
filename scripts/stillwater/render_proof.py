"""Blender 4.2 proof: existing metric UVs, full dresser at standing eye height."""
import bpy, json, pathlib, sys
from mathutils import Vector
bpy.context.preferences.filepaths.save_version=0
source,maps,out=map(pathlib.Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
pieces=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert pieces
bounds=[o.matrix_world@Vector(c) for o in pieces for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in bounds) for i in range(3)));hi=Vector(tuple(max(p[i] for p in bounds) for i in range(3)))
assert all(abs((hi-lo)[i]-[1.5,.5,.85][i])<1e-5 for i in range(3)),list(hi-lo)
material=bpy.data.materials.new('wood_dark');material.use_nodes=True
nodes=material.node_tree.nodes;links=material.node_tree.links;bsdf=nodes.get('Principled BSDF')
def image_node(file,colour=False):
    n=nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(maps/file));n.extension='REPEAT';n.image.colorspace_settings.name='sRGB' if colour else 'Non-Color';return n
colour=image_node('wood_diff_1k.png',True);ao=image_node('wood_ao_1k.png');mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
links.new(colour.outputs['Color'],mix.inputs[1]);links.new(ao.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bsdf.inputs['Base Color'])
for file,socket in [('wood_rough_1k.png','Roughness'),('wood_metal_1k.png','Metallic')]:links.new(image_node(file).outputs['Color'],bsdf.inputs[socket])
normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.6;links.new(image_node('wood_nor_1k.png').outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bsdf.inputs['Normal'])
for o in pieces:
    assert o.data.uv_layers.active, o.name
    for i,slot in enumerate(o.material_slots):
        if slot.material and slot.material.name.split('.')[0]=='wood_dark': o.data.materials[i]=material
for old in list(bpy.data.materials):
    if old != material and old.name.split('.')[0]=='wood_dark' and old.users==0: bpy.data.materials.remove(old)
material.name='wood_dark'
wood_images=[n for n in material.node_tree.nodes if n.type=='TEX_IMAGE']
assert len(wood_images)==5 and all(tuple(n.image.size)==(1024,1024) for n in wood_images)
trim_images=sum(1 for o in pieces for slot in o.material_slots if slot.material and slot.material.name.split('.')[0]=='trim_white' and slot.material.use_nodes for n in slot.material.node_tree.nodes if n.type=='TEX_IMAGE')
assert trim_images==0
floor=bpy.data.materials.new('proof_floor');floor.diffuse_color=(.16,.17,.18,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.005));bpy.context.object.data.materials.append(floor)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.world.color=(.18,.18,.18)
def light(name,location,power,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=location;o.rotation_euler=(Vector((0,-.25,.45))-o.location).to_track_quat('-Z','Y').to_euler()
light('key',(-3,-4,4),450,3);light('fill',(3,-2,2.8),220,2.5);light('rim',(1,2,3.5),350,2)
data=bpy.data.cameras.new('standing_eye_1_60m');camera=bpy.data.objects.new('standing_eye_1_60m',data);scene.collection.objects.link(camera)
camera.location=(2.1,-3.2,1.60);target=(lo+hi)/2;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.lens=53;scene.camera=camera
scene.render.resolution_x=1280;scene.render.resolution_y=960;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
projected=[world_to_camera_view(scene,camera,p) for p in bounds]
assert all(.03<p.x<.97 and .03<p.y<.97 and p.z>0 for p in projected),'piece cropped'
scene.render.filepath=str(out/'CODEX_FORK_PHASE2_DRESSER.png');bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'CODEX_FORK_PHASE2_DRESSER.blend'));bpy.ops.render.render(write_still=True)
(out/'phase2-render-receipt.json').write_text(json.dumps(dict(camera_height_m=camera.location.z,lens_mm=data.lens,whole_piece_in_frame=True,size_m=list(hi-lo),source=str(source),still=scene.render.filepath,wood_material=material.name,wood_image_nodes=len(wood_images),trim_textures=trim_images),indent=2)+'\n')

