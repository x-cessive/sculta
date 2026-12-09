"""Build an isolated Godot census harness from the read-only Classic builders.

Only selected furniture functions are copied. Flat procedural materials retain
their source identity but omit textures; painted GLBs are copied byte-for-byte.
No house scene, traversal, source import cache or reference file is modified.
The JSON estimates a future merge per placed piece, not the current draw count.
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys


def prepare(reference, out):
    reference=pathlib.Path(reference); out=pathlib.Path(out); out.mkdir(parents=True,exist_ok=True)
    functions={}; texts=[]; sources={}
    for file in ['main.gd','phasec_main.gd','dress1_main.gd']:
        path=reference/'godot'/file; text=path.read_text(); texts.append(text)
        sources[file]=hashlib.sha256(path.read_bytes()).hexdigest()
        chunks=re.split(r'(?=^func )',text,flags=re.M)
        for chunk in chunks[1:]:
            # Stop at the next class-level declaration, excluding comments.
            lines=chunk.splitlines(); kept=[lines[0]]
            for line in lines[1:]:
                if line and not line.startswith(('\t',' ','#')): break
                kept.append(line)
            functions[re.match(r'func (\w+)',chunk)[1]]='\n'.join(kept)+'\n'
    dress=texts[-1]
    placement=functions['_dress_do_place']
    calls=[line for line in placement.splitlines() if line.startswith('\t_dress_add(')]
    assert len(calls)==34,len(calls)
    roots={'_dress_mats'}
    for line in calls: roots.update(re.findall(r'\b(_\w+)\(',line))
    custom={'_dress_add','_mat','_log'}
    selected={}; queue=list(roots-custom)
    while queue:
        name=queue.pop()
        if name in selected or name in custom: continue
        if name not in functions: raise ValueError('missing builder helper '+name)
        code=functions[name]; selected[name]=code
        queue.extend(n for n in re.findall(r'\b(_\w+)\(',code) if n not in selected and n not in custom)
    consts='\n'.join(re.findall(r'^const \w+_GLB.*$',dress,re.M))
    mats='\n'.join(re.findall(r'^var m_\w+: Material.*$',dress,re.M))
    art=re.search(r'const DRESS_ART := \[.*?^\]',dress,re.M|re.S)[0]
    preamble='extends Node3D\nconst FLOOR_Y := 0.60\n'+consts+'\n'+mats+'\n'+art+'\n'
    harness='''
var furn_movers: Array = []
var rows: Array = []
var materials: Dictionary = {}
var material_keys: Dictionary = {}
func _mat(name: String) -> Material:
	if not materials.has(name):
		var m := StandardMaterial3D.new()
		m.resource_name = name
		materials[name] = m
	return materials[name]
func _log(message: String) -> void:
	print(message)
func _dress_add(id: String, node: Node3D, _room: String, _gate: bool = false) -> void:
	var identities: Dictionary = {}
	var calls := 0
	for child in node.find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		if not mi.visible: continue
		for surface in range(mi.mesh.get_surface_count()):
			calls += 1
			var mat := mi.get_active_material(surface)
			var key := "default" if mat == null else str(mat.get_instance_id())
			if not material_keys.has(key): material_keys[key] = "material_" + str(material_keys.size())
			identities[material_keys[key]] = true
	rows.append({"id": id, "merged_group": id, "materials": identities.keys(), "unmerged_calls": calls})
func _ready() -> void:
	_dress_mats()
	var wd := _mat("wood_dark")
	var metal := _mat("metal_dark")
	var fab := _mat("fabric_grey")
'''
    harness+='\n'.join(calls)+'\n'
    harness+='''
	for row in DRESS_ART:
		var path := "res://models_test/dressing_h1/art/" + str(row[0]) + ".glb"
		var ps: PackedScene = load(path)
		var node := ps.instantiate() as Node3D
		add_child(node)
		_dress_add(str(row[0]),node,"art")
	var f := FileAccess.open("res://classic-pieces.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"budget":100,"known_calls":319,"pieces":rows},"  "))
	f.close()
	get_tree().quit()
'''
    code=preamble+'\n'+harness+'\n'+'\n'.join(selected[k] for k in sorted(selected))
    (out/'probe.gd').write_text(code)
    (out/'project.godot').write_text('config_version=5\n[application]\nrun/main_scene="res://probe.tscn"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
    (out/'probe.tscn').write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://probe.gd" id="1"]\n[node name="BudgetProbe" type="Node3D"]\nscript=ExtResource("1")\n')
    assets=reference/'godot/models_test/dressing_h1'
    copied={}
    for src in sorted(assets.rglob('*.glb')):
        dest=out/'models_test/dressing_h1'/src.relative_to(assets); dest.parent.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256(src.read_bytes()).hexdigest()
        if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest()!=digest:
            shutil.copyfile(src,dest)
        copied[str(src.relative_to(reference))]=digest
    (out/'source-receipt.json').write_text(json.dumps(dict(sources=sources,copied_glbs=copied,selected_functions=sorted(selected),
        procedural_materials='source material name identity; texture data omitted',placed_furniture=34,placed_art=7),indent=2)+'\n')


if __name__=='__main__': prepare(*sys.argv[1:])
