# Sculta fork Phase 4C — CityGen pilot source gate

Date: 12/11/2026. Status: STOPPED / NOT BUILT.

## Scope and revision

Requested checkout: J:\ScultaFork\repo. Read Phase 4 and Phase 4B reports before inspecting generation inputs. Created branch stillwater-phase4c from 439aaa8d03add0929a1ae3f247516a77d18aead7. The connected machine reports hostname sovran-1; execution on Gigi is not established. No push attempted. Zero dollars spent; source audit used local tools only. One explicitly requested status message used the connected Slack integration.

## Exact source findings

The required file exists: J:\StillwaterRealism\models_test\citygen_study_20261206\footprints.geojson, 930878 bytes, GeoJSON FeatureCollection named stillwater_county_footprints_v1, 839 features. Read FOOTPRINT_SCHEMA.md before any build.

The requested lot_id, street, side, house_code, frontage_m, pad_elev_m and reserved properties are present on all 839 records. The geometry field holds Polygon footprints or null exceptions; footprint dimensions are footprint_w_m/footprint_d_m, body dimensions body_w_m/body_d_m, and setbacks setback_front_m/side_setback_m/rear_yard_m. These dimension/setback properties are absent on the 37 null-footprint exception records, consistent with their exception status. This is not evidence of missing residential footprints.

However, FOOTPRINT_SCHEMA.md section 2 explicitly lists width_clamped and depth_tight boolean fields. Both are absent on every one of the 839 emitted records. No false defaults were inserted. Under the instruction to STOP when fields differ from the study record, generation stopped at this discrepancy. The narrower list of fields explicitly named in the task is present on footprint-bearing records; the discrepancy concerns the additional fields promised by the study schema.

Separately, the ruled height source does not contain the stated schedule. J:\StillwaterRealism\HOUSE_SPECS.md has 299 lines. H1 lines 159–168 give 1.5/2-story alternatives, pitch 6:12–9:12 at line 162 and floor/ceiling ranges at line 163. H2 lines 170–181 give 2–2.5 stories (occasionally 3), ceiling/floor ranges at line 173 and pitch 10:12–14:12 at line 174. Neither section gives a numeric total ridge height above pad. The only occurrence of ridge is H7 line 227, an interior vaulted ceiling value, not an H1/H2 shell height. No height was calculated by choosing unstated endpoints or combining ceiling ranges with assumed foundations/floors.

SHA-256 snapshots:

| Input | SHA-256 |
|---|---|
| HOUSE_SPECS.md | 5ed18e617848e4e4b549e3ef1392057771c566533ace053d317fa4e083ec89b3 |
| footprints.geojson | fa13b7194c195077066ec3795ae7c84f6ee1b92d892ba2f904f284ba6d732f32 |
| FOOTPRINT_SCHEMA.md | ed37689e39f05f5e1e7e984f39a7cbbfdebb17c766400cd9807d6bda5550b2f1 |

## Membership, heights and skips

Read-only census found 123 Main Street east-side records: RON-0001 through RON-0103 (103 residential records, nonreserved) and RON-0767 through RON-0786 (20 reserved commercial envelopes). These are the entire street-side census, not an asserted single contiguous pilot block. Their geometry contains gaps; sequential lot IDs alone do not establish physical adjacency. Final pilot membership/count was not certified after the stop gate.

RON-0001 is H2, reserved=false, pad elevation 144.68 m, recorded footprint 9.75 by 14.60 m, body 9.75 by 12.80 m. Its footprint begins [60293.53, 58210.12] in world planar metres. RON-0002 is H1. Both require the missing total ridge heights.

| Class | Ruled ridge height used | Source finding |
|---|---|---|
| H1 | None; not built | HOUSE_SPECS.md lines 159–168: no total ridge height |
| H2 | None; not built | HOUSE_SPECS.md lines 170–181: no total ridge height |

Shell count built: 0. No per-lot or combined GLB, material assignment, shell receipt, pilot receipt or preview sheet was produced. All construction and reserved-lot processing remain unperformed; the 20 reserved IDs above are a street-side census, not a claimed pilot skip list.

## Verification actually performed

Verified file presence, read schema and source records, counted property presence over all 839 records, filtered Main Street east-side records, inspected H1/H2 source lines and searched the entire height source for ridge/height terms. Read repository AGENTS.md, project report-routing instructions and Sublime delivery guide. Reference files were only read.

No verify_receipts.py is tracked in this repository. J:\ScultaFork\verify_receipts.py exists outside the repo, but is hardcoded to seven furniture receipts under library-builds plus dresser.glb; it does not cover CityGen. No shell read-back was possible because generation stopped.

Cargo tests: NOT RUN (0 executed this phase). Python tests: NOT RUN (0 executed this phase). No test pass tally is claimed. No exclusions were applied because no suite was started; the only authorized future exclusion remains test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error (stock seed-253 fuzz timeout), exactly as Phase 4B. Size, height, watertight/manifold, camera-distance and 1.6 m eye-height proofs remain NOT RUN.

## Remaining work

Reconcile the two schema fields or explicitly authorize their omission; supply the intended HOUSE_SPECS revision with numeric H1/H2 total ridge heights, and establish access to Gigi. Then resolve contiguous run boundaries from source parcel/frontage geometry and execute generation, independent GLB read-back, receipts, three-distance street preview, full suites and local implementation commit. No proposed geometry is labelled completed.

## Slack and delivery

One summary posted to Sovran OS #log-builds: https://sovranos.slack.com/archives/C0CP7UKBWQH/p1796977469336869 . Slack was available. Historical reports and unrelated artifacts were preserved. This report is saved at the explicit requested destination J:\ScultaFork\CODEX_FORK_PHASE4C_REPORT.md.
