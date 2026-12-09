# Stillwater locked furniture profile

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
