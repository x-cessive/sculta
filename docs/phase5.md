# Phase 5 image intake chain

The four stages are independent adapters. Run from `J:/ScultaFork/repo` with Python 3.12. No keys or paid service is used. Generated files stay in `J:/ScultaFork`. Blender reads/writes geometry with factory startup and auto-execution disabled. The native Sculta executable produces the input and final preview.

## 1. Intake

Exactly one source PNG/JPEG and `job.json` in `J:/ScultaFork/intake`. The job names `piece`, `locked_size_m`, and `image`. The lock must equal the existing Phase 1 catalogue. Class lookup never accepts caller-supplied dimensions. For this known-answer dresser test:

```powershell
.\target\release\sculta.exe eval --scene --strict --render J:\ScultaFork\intake\dresser-front.png --view front library/stillwater/dresser.sculta
'{"piece":"dresser","locked_size_m":[1.5,0.5,0.85],"image":"dresser-front.png"}' | Set-Content J:\ScultaFork\intake\job.json
python scripts/stillwater/phase5.py intake
if ($LASTEXITCODE) { throw 'intake failed' }
```

## 2. Draft

TripoSR official source: https://github.com/VAST-AI-Research/TripoSR (MIT, Tripo AI and Stability AI). Local CPU environment setup:

```powershell
$env:TEMP='J:\ScultaFork\temp'; $env:TMP=$env:TEMP
$env:PIP_CACHE_DIR='J:\ScultaFork\pip-cache'
git clone https://github.com/VAST-AI-Research/TripoSR.git J:\ScultaFork\TripoSR
python -m venv J:\ScultaFork\phase5-venv
J:\ScultaFork\phase5-venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
J:\ScultaFork\phase5-venv\Scripts\python.exe -m pip install setuptools wheel cmake ninja scikit-build-core pybind11 maturin
$env:PATH="J:\ScultaFork\phase5-venv\Scripts;$env:PATH"
J:\ScultaFork\phase5-venv\Scripts\python.exe -m pip install --no-build-isolation -r J:\ScultaFork\TripoSR\requirements.txt
J:\ScultaFork\phase5-venv\Scripts\python.exe -m pip install onnxruntime
python scripts/stillwater/phase5.py draft --adapter triposr
```

The adapter explicitly requests CPU and GLB. Its TripoSR-only orientation adapter applies the calibrated proper rotation in Blender world space `new XYZ = (-old Z, -old X, old Y)` so drawer fronts face Sculta front. Original TripoSR output is retained in `phase5-triposr/0/mesh.glb`; the rotated, still-unscaled draft is `phase5-draft.glb`. This basis was calibrated on the known dresser input, not inferred from target dimensions or automatically determined for arbitrary models. Public pretrained weights may be downloaded into the workspace cache; inference remains local. HF_HOME, TORCH_HOME, U2NET_HOME and XDG_CACHE_HOME are explicitly set inside the workspace, and implicit Hugging Face token use is disabled. Installation/inference failures are retained, never silently treated as generated assets. Only after a real failed attempt, explicitly select:

```powershell
python scripts/stillwater/phase5.py draft --adapter stand-in
if ($LASTEXITCODE) { throw 'draft failed' }
```

The stand-in does **not reconstruct the image**. It exports the Phase 1 dresser through Sculta with deliberate scale `(2,3,0.5)` and sharp-preserving `subsurf(3, crease=true)` on each part to exercise both size correction and decimation. Image hash and selected adapter are recorded. Another draft can be supplied to stage 3 with `--draft J:/ScultaFork/your-draft.glb`.

## 3. Conditioning

```powershell
python scripts/stillwater/phase5.py condition
if ($LASTEXITCODE) { throw 'conditioning failed' }
```

`phase5_blender.py` imports any nonempty GLB supported by Blender, applying world transforms and making instanced mesh data independent. It removes materials, UVs, and vertex colours; welds within each mesh at 0.0000001 m and recalculates normals. It requires nonempty volumetric geometry, fills boundary loops on defective input, and recalculates normals. Multi-object or defective drafts are normalized to the lock, joined, and voxel-unioned at `min(locked size)/96` metres (dresser: 0.0052083333 m), preventing touching panels from becoming nonmanifold on Sculta import. This union can alter fine details and component structure. Already manifold single-object drafts skip this union. After union, decimation and final rescaling establish the delivered geometry.

**Budget source:** this document introduces a Phase 5 engineering cap of **2,000 triangles for each of the seven Phase 1 classes** (dresser, chest-of-drawers, nightstand, bed-frame, wardrobe, dining-table, dining-chair). No prior furniture triangle budget was found in the Phase 1 catalogue. This cap is an implementation choice, not a sourced production standard or a runtime performance claim. Blender collapse decimation uses a global ratio with a ten-triangle allowance and then enforces the actual total cap. An already-under-budget draft is not subdivided or unnecessarily decimated.

After decimation, geometry is scaled independently on W/D/H and translated to the Phase 1 floor/back-centre datum. Nonfinite/degenerate bounds, insufficient volumetric geometry, nonmanifold output edges/vertices, and output over budget fail the stage. Watertight is enforced on the exported asset by Sculta readback as well as Blender: zero boundary/nonmanifold edges/vertices and consistent winding. This is not a mathematical proof against all self-intersections. This is geometry conditioning, not semantic furniture reconstruction or visual similarity certification.

The actual exported GLB is first inspected by Sculta for watertightness and consistent winding, then checked by native Phase 1 `stillwater lint`. New `stillwater certify PIECE INPUT.glb` uses the same readback and receipt fields as Phase 1 and renders that actual asset with Sculta. Its schema-1 geometry receipt omits later-era colour/UV claims. Original `lint` remains read-only. The receipt includes hash, bytes, triangles, actual bounds, catalogue lock, tolerance and verdict.

Outputs: `phase5-draft.glb`, `phase5-conditioned.glb`, `phase5-conditioned.conditioning.json`, `phase5-conditioned.receipt.json`, `phase5-conditioned.png` beside the report.

## 4. Gate

```powershell
python scripts/stillwater/phase5.py gate
if ($LASTEXITCODE) { throw 'Blender gate failed' }
```

Fresh import through `J:/Programs/Blender-4.2.14/blender-4.2.14-windows-x64/blender.exe` verifies version, world vertex bounds against receipt and catalogue (10 micrometre tolerance), triangle total, SHA-256, bytes, closed manifold component surfaces, and absence of materials/textures/images. Result: `phase5-evidence/gate.json`. Failures return nonzero. Do not proceed after a failed stage or interpret an older output as a successful new run.

## CUDA

A compatible CUDA card plus matching PyTorch/CUDA and compiled dependencies would accelerate stage 2. Upstream documents about 6 GB VRAM for default inference; actual speed depends on hardware and settings. CUDA does not guarantee locked dimensions, topology, a triangle budget, or dresser fidelity. Stages 3 and 4 remain necessary. No cloud inference is required.

## Complete tested TripoSR sequence

After local environment setup, this is the fail-fast sequence tested with successful TripoSR CPU inference from the existing intake folder:

```powershell
Set-Location J:\ScultaFork\repo
foreach ($stage in @('intake','draft','condition','gate')) {
    python scripts/stillwater/phase5.py $stage
    if ($LASTEXITCODE) { throw "Phase 5 $stage failed" }
}
```

The stand-in adapter was also exercised during development after initial real setup failures; its separately retained evidence is under `phase5-evidence/stand-in`. It is not the final delivered reconstruction path.
