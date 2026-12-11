# CityGen Phase 4C-2 pilot

Continue branch `stillwater-phase4c`. Run from repository root with the installed local Python, native Sculta release binary and Blender 4.2.14:

```powershell
python scripts/stillwater/citygen_pilot.py
python scripts/stillwater/verify_citygen.py
& 'J:\Programs\Blender-4.2.14\blender-4.2.14-windows-x64\blender.exe' -b --python scripts/stillwater/citygen_preview.py -- 'J:\ScultaFork\phase4c2-evidence'
```

Source is read only under `J:\StillwaterRealism`; outputs are under `J:\ScultaFork\phase4c2-evidence`. No downloads or service calls are required. Full delivery report: `J:\ScultaFork\CODEX_FORK_PHASE4C2_REPORT.md`.

Boone's Phase 4C-2 rulings authorize omission of absent `width_clamped` and `depth_tight` without defaults, select saved built exemplar ridge heights, and define membership by frontage gaps at most 15 m starting at RON-0001. Reserved members participate in continuity before shell eligibility is considered. The pilot runs RON-0001 through RON-0014; RON-0015 breaks continuity at 22.24 m. All members are nonreserved H1/H2.

The saved meshes establish ridge-cap tops above foundation base: H1 6.079999923706055 m (`house_blender_build_v3.blend`, Ridge), H2 11.630000114440918 m (`house_02_queenanne.blend`, RidgeCap). Eaves use the measured H1 HouseBody top / H2 RoofMain lower surface. No ceiling/pitch-derived heights, random heights, or optional facade detail are introduced. Each shell is one closed gabled mass, ridge parallel to the street. `era_shell` follows the fork's FAR material name, using the first H1 palette colour as a fixed pilot diagnostic colour; no per-era art approval is claimed.

Source polygons round to centimetres: H2 is 9.76 m across against recorded authoritative 9.75 m width. The output centers the recorded width in that outline, shifting each edge 5 mm. Dimensions and pads lock to the recorded fields. The horizontal origin is subtracted for precision; absolute elevations remain. Pilot receipt records the coordinate mapping and origin.

`verify_citygen.py` independently parses emitted GLB accessors/transforms, checks each named component, welded edge incidence, positive volume, street-aligned ridge, sizes, bounds and pads, compares individual/combined geometry, verifies source and output hashes, and reconciles the fresh source membership. Size tolerance is 1 cm; floating point bound comparison tolerance is 0.03 mm. It writes shell read-back receipts, pilot verification and `verification.json`. The external furniture-only `verify_receipts.py` does not cover CityGen.

Preview follows existing `render_sheet.py` whole-object-fit photo rule: 6% margin, 1x/1.5x/2x fitted distances, 1.6 m eye above the street datum. The street datum uses the central member's pad; detailed street terrain is outside this pilot. All 14 shells remain visible. These are FAR massing previews, with no entrances or interiors.
