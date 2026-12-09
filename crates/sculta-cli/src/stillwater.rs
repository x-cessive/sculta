//! Locked Stillwater catalogue and metre scene export profile.
use sculta_core::{MeshInvariants, Scene};
use sculta_lang::{eval_script_typed, Dialect};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::path::Path;

const TOLERANCE: f64 = 0.00001; // 10 micrometres, including GLB f32 roundoff.
const CATALOGUE: &str = include_str!("../../../library/stillwater/catalogue.json");
const DEFINITIONS: &[(&str, &str)] = &[
    (
        "dresser",
        include_str!("../../../library/stillwater/dresser.sculta"),
    ),
    (
        "chest-of-drawers",
        include_str!("../../../library/stillwater/chest-of-drawers.sculta"),
    ),
    (
        "nightstand",
        include_str!("../../../library/stillwater/nightstand.sculta"),
    ),
    (
        "bed-frame",
        include_str!("../../../library/stillwater/bed-frame.sculta"),
    ),
    (
        "wardrobe",
        include_str!("../../../library/stillwater/wardrobe.sculta"),
    ),
    (
        "dining-table",
        include_str!("../../../library/stillwater/dining-table.sculta"),
    ),
    (
        "dining-chair",
        include_str!("../../../library/stillwater/dining-chair.sculta"),
    ),
];

// Stable digest domain and per-piece keys avoid both RNG-version drift and matching-set coupling.
fn colour_roll(seed: &str, era: &str, piece: &str, entry: &Value) -> Result<Value, String> {
    let digest = Sha256::digest(
        serde_json::to_vec(&json!(["stillwater-colour-v1", seed, era, piece]))
            .map_err(|e| e.to_string())?,
    );
    let palette = entry["palette_hex"].as_array().ok_or("palette")?;
    let pick = |index: usize| -> Result<Value, String> {
        let hex = palette[usize::from(digest[index]) % palette.len()]
            .as_str()
            .ok_or("hex")?;
        let n = u32::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
        Ok(json!([
            ((n >> 16) & 255) as f64 / 255.0,
            ((n >> 8) & 255) as f64 / 255.0,
            (n & 255) as f64 / 255.0
        ]))
    };
    Ok(
        json!({"algorithm":"sha256-json-v1","body_srgb":pick(0)?,"accent_srgb":pick(1)?,"wada":entry["wada"]}),
    )
}

// Tile mapping: preserve generated chart orientation, normalize each planar face to
// 0.5 UV units/metre. Repetition and overlap are intentional; these are tiling PBRs, not a bake atlas.
fn metric_uvs(mesh: &mut sculta_core::PolyMesh) -> Result<(), String> {
    for face in &mut mesh.faces {
        if face.uvs.len() != face.verts.len() || face.verts.len() < 3 {
            return Err("missing generated UVs".into());
        }
        let p = mesh.verts[face.verts[0]];
        let uv = face.uvs[0];
        let mut world = 0.0;
        let mut area = 0.0;
        for i in 1..face.verts.len() - 1 {
            world += (mesh.verts[face.verts[i]] - p)
                .cross(mesh.verts[face.verts[i + 1]] - p)
                .len()
                * 0.5;
            let a = face.uvs[i];
            let b = face.uvs[i + 1];
            area += (((a[0] - uv[0]) as f64 * (b[1] - uv[1]) as f64)
                - ((a[1] - uv[1]) as f64 * (b[0] - uv[0]) as f64))
                .abs()
                * 0.5;
        }
        if world <= 0.0 || area <= 0.0 {
            return Err("degenerate density chart".into());
        }
        let scale = (world / area).sqrt() * 0.5;
        for t in &mut face.uvs {
            *t = [
                ((t[0] - uv[0]) as f64 * scale) as f32,
                ((t[1] - uv[1]) as f64 * scale) as f32,
            ];
        }
        // Fail the build if chart distortion would violate the shared tile density.
        for i in 0..face.verts.len() {
            for j in i + 1..face.verts.len() {
                let length = (mesh.verts[face.verts[i]] - mesh.verts[face.verts[j]]).len();
                let a = face.uvs[i];
                let b = face.uvs[j];
                let density = ((a[0] - b[0]) as f64).hypot((a[1] - b[1]) as f64) * 1024.0 / length;
                if !density.is_finite() || (density / 512.0 - 1.0).abs() > 0.01 {
                    return Err("UV density outside 512 px/m +/-1%".into());
                }
            }
        }
    }
    Ok(())
}

fn verdict(size: [f64; 3], locked: [f64; 3]) -> (bool, bool) {
    let same = size
        .iter()
        .zip(locked)
        .all(|(a, b)| a.is_finite() && (a - b).abs() <= TOLERANCE);
    let grid = size
        .iter()
        .all(|a| a.is_finite() && (a - (a / 0.05).round() * 0.05).abs() <= TOLERANCE);
    (same, grid)
}

fn execute(args: &[String]) -> Result<bool, String> {
    let catalogue: Vec<Value> = serde_json::from_str(CATALOGUE).map_err(|e| e.to_string())?;
    if args == ["list"] {
        super::write_stdout_line(CATALOGUE);
        return Ok(true);
    }
    if !matches!(args.len(), 3 | 7) || !matches!(args[0].as_str(), "build" | "lint") {
        return Err(
            "usage: sculta stillwater list | build PIECE OUTPUT.glb [--era ERA --seed HOUSE-SEED] | lint PIECE INPUT.glb".into(),
        );
    }
    let name = &args[1];
    let entry = catalogue
        .iter()
        .find(|p| p["name"] == name.as_str())
        .ok_or_else(|| format!("unknown locked piece '{name}'"))?;
    let mut locked = [0.0; 3];
    for (i, v) in locked.iter_mut().enumerate() {
        *v = entry["size_m"][i]
            .as_f64()
            .ok_or("invalid embedded catalogue size")?;
    }
    let path = Path::new(&args[2]);
    if !path
        .extension()
        .is_some_and(|e| e.eq_ignore_ascii_case("glb"))
    {
        return Err("Stillwater profile requires a .glb path".into());
    }
    let build = args[0] == "build";
    if args.len() == 7 && (!build || args[3] != "--era" || args[5] != "--seed") {
        return Err("expected --era ERA --seed HOUSE-SEED on build only".into());
    }
    let era_name = if args.len() == 7 {
        args[4].as_str()
    } else {
        "1940s"
    };
    let seed = if args.len() == 7 {
        args[6].as_str()
    } else {
        "H1-default"
    };
    let eras: Vec<Value> =
        serde_json::from_str(include_str!("../../../library/stillwater/eras.json"))
            .map_err(|e| e.to_string())?;
    let era = eras
        .iter()
        .find(|e| e["era"] == era_name)
        .ok_or("unknown era")?;
    let roll = colour_roll(seed, era_name, name, era)?;
    if build {
        let code = DEFINITIONS
            .iter()
            .find(|(n, _)| *n == name)
            .ok_or("missing embedded definition")?
            .1;
        let mut scene = Scene::new();
        scene.strict_manifold = true;
        scene.allow_fs_import = false;
        // UV generation is explicitly requested; the engine does not export it implicitly.
        let code = code
            .lines()
            .map(|line| {
                if line.contains(" = ") {
                    format!("{line} | unwrap()")
                } else {
                    line.to_owned()
                }
            })
            .collect::<Vec<_>>()
            .join("\n");
        eval_script_typed(&mut scene, Dialect::Pipe, &code).map_err(|e| e.to_string())?;
        for part in scene.part_names() {
            let mut mesh = (**scene.get_part(&part).map_err(|e| e.to_string())?).clone();
            let trim = part == "plinth" || part.contains("rail");
            let accent = part.contains("front") || part.contains("panel") || part.contains("seat");
            for mat in &mut mesh.materials {
                mat.name = if trim { "trim_white" } else { "wood_dark" }.into();
                let c = if trim {
                    [0.9293, 0.9116, 0.8672]
                } else {
                    let c = &roll[if accent { "accent_srgb" } else { "body_srgb" }];
                    [
                        c[0].as_f64().ok_or("colour")? as f32,
                        c[1].as_f64().ok_or("colour")? as f32,
                        c[2].as_f64().ok_or("colour")? as f32,
                    ]
                };
                mat.color = [c[0], c[1], c[2], 1.0];
                mat.metallic = 0.0;
                mat.roughness = if trim {
                    0.6
                } else {
                    era["roughness"].as_f64().ok_or("roughness")? as f32
                };
            }
            metric_uvs(&mut mesh)?;
            scene.set_part(part, mesh).map_err(|e| e.to_string())?;
        }
        scene.export_scene_path(path).map_err(|e| e.to_string())?;
        scene
            .render_preview_scene_view(&path.with_extension("png"), 512, "quad")
            .map_err(|e| e.to_string())?;
    }
    // Read the actual exported positions and scene transforms, never intended dimensions/accessor bounds.
    let scene = Scene::new();
    let mesh = scene.load_asset_mesh_with_opts(&args[2], Some(true))?;
    let inv = MeshInvariants::compute(&mesh);
    let (size_lock, grid) = verdict(inv.size, locked);
    let passed = size_lock && grid;
    let text = format!("{} {name}: measured W/D/H [{:.5}, {:.5}, {:.5}] m; locked [{:.5}, {:.5}, {:.5}] m; size_lock={size_lock} grid_0.05m={grid} tolerance={TOLERANCE} m", if passed {"PASS"} else {"FAIL"}, inv.size[0],inv.size[1],inv.size[2],locked[0],locked[1],locked[2]);
    if build {
        let bytes = std::fs::read(path).map_err(|e| e.to_string())?;
        let receipt = json!({"schema_version":2,"era":era_name,"house_seed":seed,"colour_roll":roll,"uv_target_px_per_m":512,"uv_reference_resolution":1024,"uv_tolerance_fraction":0.01,"profile":"stillwater","piece_name":name,"glb_file":path.file_name().and_then(|n| n.to_str()),"sha256":format!("{:x}",Sha256::digest(&bytes)),"byte_size":bytes.len(),"triangle_count":inv.tris,"axis_order":"width,depth,height (Sculta Z-up)","unit":"m","bounding_box_m":{"min":inv.bbox_min,"max":inv.bbox_max,"size":inv.size},"locked_size_m":locked,"tolerance_m":TOLERANCE,"grid_m":0.05,"size_lock_verdict":if passed {"PASS"} else {"FAIL"},"size_match":size_lock,"on_grid":grid,"catalogue_source":entry["source"]});
        std::fs::write(
            path.with_extension("receipt.json"),
            serde_json::to_string_pretty(&receipt).map_err(|e| e.to_string())? + "\n",
        )
        .map_err(|e| e.to_string())?;
    }
    super::write_stdout_line(&text);
    Ok(passed)
}

pub fn run(args: &[String]) -> i32 {
    match execute(args) {
        Ok(true) => 0,
        Ok(false) => 3,
        Err(e) => {
            eprintln!("ERR: {e}");
            1
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn size_and_grid_are_independent() {
        assert_eq!(verdict([1.5, 0.5, 0.85], [1.5, 0.5, 0.85]), (true, true));
        assert_eq!(verdict([1.52, 0.5, 0.85], [1.5, 0.5, 0.85]), (false, false));
        assert_eq!(verdict([1.55, 0.5, 0.85], [1.5, 0.5, 0.85]), (false, true));
        assert_eq!(
            verdict([f64::NAN, 0.5, 0.85], [1.5, 0.5, 0.85]),
            (false, false)
        );
    }
    #[test]
    fn every_embedded_piece_roundtrips() -> Result<(), String> {
        let catalogue: Vec<Value> = serde_json::from_str(CATALOGUE).map_err(|e| e.to_string())?;
        for (name, code) in DEFINITIONS {
            let entry = catalogue
                .iter()
                .find(|p| p["name"] == *name)
                .ok_or("missing entry")?;
            let mut scene = Scene::new();
            eval_script_typed(&mut scene, Dialect::Pipe, code).map_err(|e| e.to_string())?;
            let names = scene.part_names();
            assert!(names.len() > 1, "{name}");
            let bytes = scene
                .export_scene_glb_bytes(true)
                .map_err(|e| e.to_string())?;
            let mut readback = Scene::new();
            readback.insert_asset("piece.glb", bytes);
            let parts = readback.load_glb_parts("piece.glb", Some(true))?;
            assert_eq!(parts.len(), names.len(), "{name}");
            for (part, mesh) in &parts {
                assert!(names.iter().any(|n| n == part), "{name}/{part}");
                assert_eq!(mesh.materials.len(), 1, "{name}/{part}");
            }
            let mesh = readback.load_asset_mesh_with_opts("piece.glb", Some(true))?;
            let inv = MeshInvariants::compute(&mesh);
            let locked = [
                entry["size_m"][0].as_f64().ok_or("size")?,
                entry["size_m"][1].as_f64().ok_or("size")?,
                entry["size_m"][2].as_f64().ok_or("size")?,
            ];
            assert_eq!(
                verdict(inv.size, locked),
                (true, true),
                "{name}: {:?}",
                inv.size
            );
        }
        Ok(())
    }
}
