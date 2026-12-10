# Stillwater locked furniture profile

## Phase 4 — crew tools, budgets and previews; source-gated house work

This phase is **partial**. The local reference copy lacks the CityGen footprint
plan and complete sash/slab and porch member size schedules. Missing sizes are
listed in `library/stillwater/house-units.json`; `unit` returns SKIPPED (exit 3)
and writes no guessed geometry. It is a source gate, not a completed unit builder.
The Queen Anne window W/H 0.76/1.68 and front door W/H 0.97/2.44 are recorded;
their missing depths/member schedules have not been manufactured from other sizes.

```powershell
sculta stillwater units
sculta stillwater unit H2-queenanne-window window.glb
sculta stillwater stairs straight.json straight.glb
sculta stillwater stair-lint straight.glb
sculta stillwater kit-steps porch-steps.glb
sculta stillwater draw-budget library/stillwater/fixtures/classic-budget.json
sculta stillwater preview dresser preview-folder --seed phase4-proof
sculta stillwater receipt preview-folder/dresser.receipt.json
sculta stillwater far-shells pilot-config.json block.glb
python scripts/stillwater/verify_phase4.py J:/ScultaFork/phase4-evidence
```

Phase 4 Python routes require the source checkout, Python 3, and the release CLI
at `target/release/sculta.exe`. `preview` accepts `--blender PATH`; its default is
the owner's installed Blender 4.2.14. Native builds produce the fork renderer's
PNG, then Blender imports the same GLB and renders three 600-pixel frames and a
1800 × 600 sheet. Every camera stays at 1.6 m; automatic distances retain at least
6% image margin around the entire piece. Inspect the sheet visually as well as
checking the projection receipt. It is an asset proof, not an in-engine house shot.

Stair input fields: `floor_height_m`, integer `risers`, `tread_m`, `width_m`,
`shape` (`straight` or `L`), and `railing_present`. H2's recorded proof uses
3.40 m / 18 risers, 0.254 m treads, 1.00 m width. H2 quotes maximum riser 0.197 m
and minimum tread 0.254 m; H4's widening entry quotes minimum width 0.91 m.
No lower riser bound, upper tread bound or guard member sizes are invented.
`stairs` exports only tread solids and (for L) a landing; it returns INCOMPLETE
(exit 3) because it has no sourced railing members. It always records rail absence,
even if input claimed otherwise. `stair-lint` accepts a JSON input contract or a
GLB; GLB mode measures actual step bounds and actual named rail presence with the
10 µm roundoff tolerance. JSON PASS is not a geometric railing proof. Landing
width/depth use the stated flight width; no independent landing compliance rule
is asserted. The final floor slab is external to the generated tread solids.

`kit-steps` builds only H2's four recorded 1.30 m wide, 0.18 m rise, 0.26 m run
front steps; read-back lock is 1.30 × 1.04 × 0.72 m. It does not build the missing
porch deck/posts/rails/Queen Anne trim, or assert those parts are complete.

Draw-budget input is `{ "budget": 100, "pieces": [...] }`. Each unique piece
`id` supplies either a GLB path or explicit nonempty material identity strings in
`materials`. `merged_group` declares a planned merge group. Without it, GLB mesh
nodes remain separate groups, including each placed instance. One unique material
identity per group costs one call. Missing material data is INCOMPLETE, never a
zero-cost PASS. Over budget returns FAIL (exit 3). Texture-bearing GLB materials
remain scoped to their source file; equal names alone never establish identity.
No shadow/depth/multipass or renderer overhead is estimated. Merge declarations
are estimates and do not merge the placed scene or certify frame performance.

The committed Classic fixture has 34 furniture placements + 7 art = 41 pieces.
An isolated Godot 4.7.2 harness copies selected builders and original GLBs, retains
procedural material identity but omits their texture payloads, and reconstructs
319 unmerged mesh/surface calls, agreeing with BUILD_LOG's final census. A proposed
per-piece merge estimates 70 calls: difference -249 versus 319. Budget 100 passes;
budget 69 fails. This difference is a profile/merge assumption, not a measured
optimization of the real house. Reproduce the harness using
`classic_budget_probe.py REFERENCE OUTPUT`, import/run that scratch project in
Godot, then lint its `classic-pieces.json`. Reference files/caches are not touched.

The engine MCP server advertises a `stillwater` tool with its seven-piece catalogue
embedded in the tool description. Its actions cover list/build/lint/receipt, units,
stairs/stair-lint, kit-steps, draw-budget, preview and far-shells. It launches the
sibling `sculta` binary with separate arguments; builds require an explicit seed
and return the actual CLI receipt. The scene's freeform eval state is independent
of catalogue builds. Existing `--root` boundaries also check asset/companion output
paths and nested draw-list/footprint reads. Configure all crew clients with the
same local `target/release/sculta-mcp.exe`, not upstream npm's different library.

```json
{"mcpServers":{"stillwater":{"command":"J:/ScultaFork/repo/target/release/sculta-mcp.exe","args":["--root","J:/ScultaFork"]}}}
```

`verify_phase4.py` opens a real stdio MCP client, initializes, lists the library,
builds/lints a dresser and verifies its receipt, compares that receipt with a CLI
build, and confirms root rejection and missing-seed rejection. Both builds use
`dresser.glb` in separate directories because receipts intentionally record the
output basename. It also compares complete GLB and receipt bytes for all seven
pieces from two explicit `phase4-proof` / `1940s` runs. No seed/UV/size override or
GLB canonicalization is used to force equality.

`far-shells` is implemented and tested only on an explicitly synthetic software
fixture; the actual 839-lot pilot remains BLOCKED because `footprints.geojson` is
absent. Its JSON config requires `footprints`, `coordinate_units: "metres"`,
`block_property`, `block_value`, positive `height_m`, `height_source`, `era`, `seed`.
It refuses lon/lat, missing blocks, malformed rings and MultiPolygon lot ambiguity.
Each lot's actual Polygon (including holes) is extruded with engine `extrude2d`;
the block is unioned into one exported mesh with one shared flat seeded Phase 2
palette colour, and recentered with the projected origin in the receipt. Independent
GLB read-back welds positions to 1 µm and checks closed edge incidence and connected
shell count against the lot count. Adjoining lots that union into fewer shells fail
that census. No production footprint/block render is claimed from the fixture.

Verification keeps the known upstream exclusion explicit:
`cargo test -- --skip test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error`.
Seed 253 was not chased and no test was weakened.

## Phase 3: placement, clearance, damage and art frames

```powershell
python scripts/stillwater/placement.py library/stillwater/fixtures/door-blocked.json
python scripts/stillwater/placement.py library/stillwater/fixtures/door-clear.json
python scripts/stillwater/placement.py library/stillwater/fixtures/walkway-narrow.json --out verdict.json
sculta stillwater damage dresser missing-drawer intact.glb missing.glb
sculta stillwater damage dresser burnt intact.glb burnt.glb
sculta stillwater damage dining-chair broken-leg chair.glb broken.glb
sculta stillwater frame homer-storm frame.glb
sculta stillwater frame-lint homer-storm frame.glb
python scripts/stillwater/verify_phase3.py J:/ScultaFork/phase3-evidence
```

The JSON fixtures define the scene contract: metres in XY, Z-up, convex CCW room
and fixture/stand polygons; pieces use catalogue back-centre origins and rotations
in degrees. Door hinge, closed angle and signed sweep describe an analytic sector
of at most 180 degrees; leaf width defaults to the mission's 0.90 m. Tangency is
permitted. Sector overlap is the measured radial penetration of the footprint
clipped to the sweep wedge. Stand overlaps and pair contacts report square metres.
Stand-zone polygons are scene-authored: no universal stance size was available.

Every authored door-to-door polyline is measured continuously using cross-sections
normal to each segment. Polygon vertices and edge crossings partition those sections
into affine intervals, so bottlenecks are checked without a sampling grid. The
result is capped by the two door slab widths. This checks the supplied route, not
every possible alternative path in a room; author all required routes. Missing
door-pair routes or stand zones give INCOMPLETE rather than a clean PASS. Contacts
are reported separately; a fixture may deliberately touch a piece. This is a plan
check, not a physics simulation or full accessibility certification.

Numeric layout rules are sourced in `placement.py`: living target 0.91 m (§2),
coffee walkway 0.75 m (§2.3), NKBA G6 one/two-cook work aisles 1.07/1.22 m,
NKBA G9 dining knee depth 0.46 m. A work aisle can reference a measured door route
or its own `points_m` polyline (without door-width caps). Knee checks take a
horizontal XYZ `segment_m` at scene-stated height and test actual component boxes,
including empty space under the table. The source quotes depth only; the checker
does not certify a complete knee volume. ADA reach and numeric knee width/height
are uncovered in the available sources. Unknown numeric rules fail input validation.
Placement returns 0 PASS, 3 FAIL/INCOMPLETE, 2 invalid JSON scene arguments.

Damage operators load named intact catalogue nodes, verify size lock, and write an
additive GLB plus a hash receipt naming base/operator/removed nodes. They reject
an output path resolving to the base. Drawered pieces now contain four-component
drawer boxes within their unchanged locked external bounds. Missing-drawer removes
front 1 plus its floor/sides/back. Broken-leg removes `leg_0_0` on table/chair.
Burnt preserves all geometry and swaps wood/trim to the numeric albedo palette in
the shipped `h1_char_wood_dark.tres` / `h1_char_trim_white.tres`; roughness becomes
`r + (1-r)/2` (operator policy, not a quoted realism rule). Texture maps are not
copied. These asset operators do not implement building-state persistence, lighting,
collision, streaming or traversal gates from the full realism damage contract.
Rebuild legacy Phase 1/2 assets before using missing-drawer: their box nodes did
not exist. The operator validates node names and external bounds, not provenance
against a trusted signed asset store; the receipt hashes the supplied base.

Frame IDs and documented W/H are in `library/stillwater/frames.json`. These are
outer presentation sizes, not native painting/image ratios. The open frame uses
four rails, construction border 0.025 m and depth 0.03 m; no image is stretched or
cropped. W/H stay locked, with the existing 10 µm GLB roundoff tolerance. The
furniture 0.05 m grid does not apply to art sizes such as 0.72 or 0.79. `frame-lint`
independently reads actual exported positions; good returns 0, bad size returns 3.
Construction border/depth are implementation choices, not new standard sizes.

Acceptance reproducer: `verify_phase3.py`, `test_placement.py`, and
`render_phase3.py`. The latter imports the actual three GLBs, checks their bounds
and whole-piece camera projection, then renders at a 1.60 m camera height.

Build the release CLI with `cargo build --release`. From any directory:

```powershell
sculta stillwater list
sculta stillwater build dresser dresser.glb
sculta stillwater lint dresser dresser.glb
```

`build` accepts a catalogue name and output path only: dimensions cannot be supplied
or overridden. It exports all named parts as separate named nodes, in metres,
using glTF Y-up (Sculta modeling coordinates are Z-up). Each part has one uniform
`warm_oak` material over every surface: display sRGB (0.60, 0.37, 0.18), metallic 0,
roughness 0.55. Material definitions live in the Sculta-Pipe files. No merge,
instancing extension, external textures, or external resource is required.
The command also writes `<stem>.png` and `<stem>.receipt.json` beside the GLB.
Existing files at those exact output paths are replaced. Parent directories must exist.

`lint` reads actual exported vertex positions with world transforms, converts to
Sculta Z-up, and compares width/depth/height to `catalogue.json`. Both size equality
and the 0.05 m overall-dimension grid use an absolute 0.00001 m tolerance (10 µm)
to accommodate GLB float32 roundoff. Good files return 0; size/grid failures return
3 and name the piece and measured size. Invalid input/I/O returns 1. This is a
size check; it does not certify topology, artistic quality, clearance, or identity.

Receipts contain SHA-256 of the complete GLB, byte size, triangle count, actual
bounding box and dimensions in metres, locked size, tolerance, grid verdict and
size-lock verdict. Failed read-back locks still emit a FAIL receipt and return 3.
Standalone lint is read-only and never rewrites a receipt. Receipts describe the
file at build time; re-lint after editing, and verify its hash before relying on it.

## Catalogue provenance

The local read-only source tree `J:/StillwaterRealism` contains `BUILD_LOG.md`;
its referenced `FURNITURE_STANDARDS.md` and research catalogue are absent locally.
These definitions use the explicit locked sizes quoted in that log's furniture
standard and numbered build entries (11/30/2026), not dimensions inferred from a
mesh. This is a base geometry library, without drawer animation, mattress,
hardware, texture bake or house placement approval.

| Name | W × D × H, metres | BUILD_LOG source |
|---|---|---|
| dresser | 1.50 × 0.50 × 0.85 | Furniture Build 6, measured/locked paragraph |
| chest-of-drawers | 0.90 × 0.50 × 1.20 | Furniture Build 7, measured/locked paragraph |
| nightstand | 0.60 × 0.45 × 0.65 | Furniture Build 5, measured/locked paragraph |
| bed-frame | 1.55 × 2.10 × 1.10 | Furniture Build 1, queen footprint and headboard top/panel |
| wardrobe | 1.20 × 0.60 × 1.95 | Furniture Build 8, measured/locked paragraph |
| dining-table | 1.20 × 0.90 × 0.75 | Furniture Build 20, table 4 class |
| dining-chair | 0.50 × 0.55 × 0.90 | Furniture Build 23, chair class; seat 0.45 |

The bed-frame is the queen class, including its stated 1.10 m headboard; the
0.65 m bed class height in the standard is the **mattress top**, not frame bounds.
Internal construction dimensions are implementation choices contained within the
quoted locked external bounds. Origin is floor/back-centre; front is negative Y
in Sculta, corresponding to positive Z in Godot. No requested piece was skipped
for a missing dimension; the queen headboard height comes from the build entry.

The CLI embeds both the manifest and definitions at compile time. After changing
the library, rebuild the binary. Run `cargo test` to exercise every embedded piece
through strict evaluation, named-node GLB roundtrip and lock/grid measurement.

## Phase 1 validation limitation on Gigi

On 12/9/2026 the unrestricted `cargo test` run aborts in the existing
`test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error` core test.
An isolated diagnostic reports `chain seed 253 did not finish within 20 s`, then
Windows status `0xc0000409`. A 16 MiB Rust thread stack did not resolve it.
The same seed and timeout were reproduced at the original revision
`ef4024e5ae314b951fd5aa147f6e85c9084e0f64`, with no Phase 1 changes checked out:

```powershell
$env:SCULTA_FUZZ_FIRST = '253'
$env:SCULTA_FUZZ_CHAINS = '1'
$env:SCULTA_FUZZ_TRACE = '1'
cargo test -p sculta-core --test fuzz_invariants test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error -- --nocapture
```

Those variables narrow a **diagnostic**, not an acceptance run. Clear them for
the normal suite. The library/CLI tests pass, but the full-suite Phase 1 gate
remains open until the baseline fuzz timeout is resolved. No core algorithm,
test threshold, seed count, or skip was committed to hide this failure.

## Phase 2 look layer (12/9/2026)

Phase 2 supersedes the Phase 1 uniform-material description above. Dimensions and
geometry definitions remain the locked Phase 1 catalogue; no dimension option exists.
Each look changes part finish assignment, palette and surface roughness only. No
new fit/placement or historical-art approval is implied.

```powershell
sculta stillwater build dresser dresser.glb --era 1950s --seed H3-230
python scripts/stillwater/look_lint.py dresser.glb
python scripts/stillwater/verify.py J:/ScultaFork/phase2-evidence
python -m unittest discover -s scripts/stillwater -p 'test_*.py' -v
```

The native build defaults to era `1940s`, seed `H1-default` for compatibility with
the Phase 1 command. All look inputs are embedded in the binary; rebuild after
changing `eras.json`. Invalid eras/options fail. Standalone native `lint` remains
the original size-only check; `look_lint.py` is the independent exported UV/material
check. The automated verifier requires BOTH checks for every export and exits 3
on any failed gate. It writes `verification.json`, GLBs, previews and receipts.

### Era provenance and scope

| Era | House | Wada combination | Palette (display sRGB hex) | Wood roughness |
|---|---|---|---|---|
| 1940s | H1 (provisional decade, flag F1) | 318 | 7C5B34, 093A36, 202726 | 0.68 |
| 1950s | H3 | 230 | BEDCCE, 98C79F, FD6C3F | 0.48 |
| 1960s | H4 | 328 | A42D14, 1A8279, F97D2D | 0.42 |
| 1970s | H5 | 310 | 756615, E5AA74, EAE4C3 | 0.60 |
| late-century | H7 (1980s pads/1970s form, flag F2) | 292 | F0E3AD, BFAE8F, E8B475 | 0.52 |
| modern | H6 (1990s–today span, flag F3) | 139 | B8BABE, A1A9CD, 1E1A1A | 0.30 |

Source: read-only `J:/StillwaterRealism/BUILD_LOG.md`, ERA VARIANTS LAYER,
lines 13670–13707, and the H1/H3/H4/H5/H6/H7 Wada wear-pass entries at
lines 7657, 7953, 8126, 8257, 8438 and 8624. The separate research catalogue,
COLOR_RULES and FURNITURE_STANDARDS files referenced there are absent from the
local reference tree. We preserve the explicit log values rather than invent
missing catalogue data. H1 uses the three hex values actually quoted in the log;
the fourth member is named but not hex-specified there. These are furniture
palette selections from recorded house combinations; exterior role assignments
(such as H3's front-door-only exterior accent) are not house furniture rules.
The six-era mission excludes Queen Anne (H2), which the log lists as a seventh era.
This is one look per requested era, 7 × 6 = 42 exports; it does not implement the
older seven-era/six-kinds-per-era programme or its hand sweep.

### Seeded house colours and receipts

SHA-256 over the UTF-8 JSON array `["stillwater-colour-v1",seed,era,piece]` picks
body and accent independently using digest bytes 0 and 1 modulo palette length.
Part names containing `front`, `panel` or `seat` use accent; other wood uses body.
Plinth and rail parts use fixed trim. Each piece has its own digest; nothing forces
a matching set. Collisions between finite palettes are possible and legitimate;
this does not promise a unique scheme for every possible seed. Selection is
independent of iteration order, platform RNG and the output directory.

Schema 2 retains Phase 1 receipt fields and adds era, house seed, algorithm,
rolled body/accent sRGB, Wada ID, UV target, resolution and tolerance. Receipts
contain no timestamps or absolute output path. The verifier builds two seven-piece
house rolls in separate directories with identical filenames and compares complete
parsed receipts and hashes of canonical aggregate JSON. Identical seed/era/piece
and binary produce identical receipt bytes, including the GLB hash.

### UV density lock

Every native library build explicitly appends `unwrap()` to each part definition.
Generated chart orientation is retained, then each planar face is normalized to
**0.5 UV units/metre**, meaning **512 px/metre at 1024 × 1024**. This one target
applies to the entire library and every era, including trim coordinates. All face
corner pairs are checked during build; nonfinite or distorted density fails the
build. Repeated/overlapping UVs are intentional for tiling materials; this is not
a unique bake atlas. A 2K replacement must be resampled to 1K or change its texture
mapping scale to retain the specified density. Dimensions remain in metres.

The independent checker reads actual GLB POSITION, TEXCOORD_0, indices and composed
node transforms. Per-triangle area density is `1024*sqrt(UV area/world area)`;
every triangle edge is also checked to catch anisotropic stretching. **Tolerance
is ±1%**, not an average across parts that can hide an outlier. Missing UVs,
degenerate charts and nonfinite measurements fail. Changing object scale after
export requires another lint. The build receipt's density fields are the intended
contract; `verification.json` holds independently measured exported evidence.

### Material naming and flat trim contract

Slot keys follow the realism material resource basenames: `wood_dark` and
`trim_white`, with no piece/era suffixes. Palette tint is a factor, not a new key.
The engine carries factors only: Phase 2 GLBs embed **zero images**. Texture binding
is a downstream Blender stage; no imaginary engine image-slot support is assumed.

All `trim_white` slots are ruled flat opaque display sRGB
**(0.9293, 0.9116, 0.8672)**, metallic **0**, roughness **0.6**. This Phase 2 rule
uses the trim-paint mean documented in the reference log, held fixed across eras;
it deliberately supersedes the reference tree's textured trim implementation for
these fork builds. The checker fails trim colour/factor drift, ANY recursively
nested texture reference on trim (including extensions), and unknown material
keys. Do not bind normal, AO, albedo or any other image to trim in Blender.

### Materialize stage

Fetch/build the MIT tool from <https://github.com/maikramer/Materialize-CLI> outside
this source checkout, then run (Pillow is the only additional Python dependency):

```powershell
python scripts/stillwater/texture_stage.py --source J:/StillwaterRealism/godot/textures/wood_floor_diff_2k.jpg --materialize J:/ScultaFork/Materialize-CLI/target/release/materialize-cli.exe --blender J:/Programs/Blender-4.2.14/blender-4.2.14-windows-x64/blender.exe --glb J:/ScultaFork/phase2-evidence/dresser-1940s.glb --output J:/ScultaFork
```

The stage resamples a copy to 1024, runs Materialize, converts its smoothness to
roughness by exact 8-bit `255 - smoothness`, preserves normal/metallic/AO outputs,
and records source/map SHA-256. Blender binds five image nodes on wood only
(diffuse × AO, tangent normal, roughness, metallic), with repeat sampling on the
exported metric UVs. The wood proof uses the diffuse image colour without palette
tint to show the generated set clearly. Trim keeps its imported flat factors.
The render uses a perspective camera at 1.60 m eye height; projected original
bounds must lie inside the frame with a 3% margin. The `.blend` packs the images.

### Verification and known upstream exclusion

```powershell
cargo build --release
cargo test -- --skip test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error
```

The explicitly excluded test contains the pre-existing upstream seed-253 timeout,
reproduced on stock during Phase 1. The entire named test is excluded, not just
one seed. No core algorithm or fuzz acceptance threshold was changed. The remaining
suite and the eight independent look-check regression tests must pass. No git push
is part of this phase; commits remain local on `stillwater-phase2`.

### Phase 4B sourced units and railing (12/10/2026)

`stillwater unit NAME OUTPUT.glb` now builds the 12 sourced single-opening
entries from `house-units.json` using the read-only realism parts library through
Blender. The picture-window flankers and modern fixed-window member schedules
remain explicit skips. Whole-unit dimensions are checked independently after
export. `scripts/stillwater/verify_phase4b.py` additionally compares every
exported member bound with the source-built member, builds both stair shapes,
checks rail-removal negative controls, and renders the sourced porch front.
Run it from the repository root; acceptance artifacts go to
`J:/ScultaFork/phase4b-evidence` and the porch PNG goes beside the report.
Blender/reference paths follow this installation's Phase 4 defaults. The adapter
executes the library text without importing it, avoiding reference pycache writes.

Stairs include H2-sized balusters and handrail stock, arranged in the recorded
H4 stepped-rail pattern. The existing full checker measures tread/riser/width
and actual rail presence. This is not a guard-spacing, continuous-graspability,
structural, or building-code certification.

The synced CityGen footprint file is usable, but the study explicitly leaves
building heights to a subsequent class schedule, and its named coarse blocks
have no lot subdivision/footprints. Do not substitute pad elevation for shell
height or invent a pilot's lot membership. Gingerbread also remains skipped
until its dimensioned profiles are sourced.
