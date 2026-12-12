use sculta_core::Scene;
use sculta_lang::{eval_script_typed, Dialect};
use sha2::{Digest, Sha256};
use std::{fs, process::Command};

#[test]
fn library_build_receipt_and_off_lock_exit() {
    let root = std::env::temp_dir().join(format!("stillwater-{}", std::process::id()));
    fs::create_dir_all(&root).expect("scratch directory");
    let path = root.join("dresser.glb");
    let bin = env!("CARGO_BIN_EXE_sculta");
    let built = Command::new(bin)
        .args(["stillwater", "build", "dresser"])
        .arg(&path)
        .output()
        .expect("build");
    assert!(built.status.success(), "{:?}", built);
    let bytes = fs::read(&path).expect("GLB");
    let receipt: serde_json::Value =
        serde_json::from_slice(&fs::read(path.with_extension("receipt.json")).expect("receipt"))
            .expect("JSON");
    assert_eq!(receipt["sha256"], format!("{:x}", Sha256::digest(&bytes)));
    assert_eq!(receipt["byte_size"], bytes.len());
    assert_eq!(receipt["size_lock_verdict"], "PASS");
    assert_eq!(
        receipt["locked_size_m"],
        serde_json::json!([1.5, 0.5, 0.85])
    );
    assert!(path.with_extension("png").is_file());
    let good = Command::new(bin)
        .args(["stillwater", "lint", "dresser"])
        .arg(&path)
        .output()
        .expect("lint");
    assert!(good.status.success());
    let certified = Command::new(bin)
        .args(["stillwater", "certify", "dresser"])
        .arg(&path)
        .output()
        .expect("certify");
    assert!(certified.status.success(), "{:?}", certified);
    assert_eq!(fs::read(&path).expect("unchanged GLB"), bytes);
    let geometry_receipt: serde_json::Value = serde_json::from_slice(
        &fs::read(path.with_extension("receipt.json")).expect("geometry receipt"),
    )
    .expect("JSON");
    assert_eq!(geometry_receipt["schema_version"], 1);
    assert_eq!(
        geometry_receipt["sha256"],
        format!("{:x}", Sha256::digest(&bytes))
    );
    assert_eq!(geometry_receipt["certified_existing_asset"], true);
    assert!(geometry_receipt.get("uv_target_px_per_m").is_none());
    assert!(geometry_receipt.get("colour_roll").is_none());
    let mut scene = Scene::new();
    eval_script_typed(
        &mut scene,
        Dialect::Pipe,
        "bad = box(1.52, 0.5, 0.85, z0=0)",
    )
    .expect("fixture");
    let bad_path = root.join("off-lock.glb");
    scene.export_scene_path(&bad_path).expect("export fixture");
    let bad = Command::new(bin)
        .args(["stillwater", "lint", "dresser"])
        .arg(&bad_path)
        .output()
        .expect("lint bad");
    assert_eq!(bad.status.code(), Some(3));
    let message = String::from_utf8_lossy(&bad.stdout);
    assert!(
        message.contains("FAIL dresser") && message.contains("1.52000"),
        "{message}"
    );
    // Remove only this test's exact known artifacts, preserving anything else.
    for file in [
        path.clone(),
        path.with_extension("png"),
        path.with_extension("receipt.json"),
        bad_path,
    ] {
        fs::remove_file(file).expect("remove test artifact");
    }
    fs::remove_dir(root).expect("remove empty scratch directory");
}
