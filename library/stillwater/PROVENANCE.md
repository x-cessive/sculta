# Local catalogue evidence

Read-only source: `J:/StillwaterRealism/BUILD_LOG.md`.
Source SHA-256 at inspection: `d22c2a1a5914326d994f49d95a1d8a53e3b99ea748023ab5da814b1f7af0eefb`.

The source quotes the locked furniture standard. Its referenced standalone catalogue is absent from this machine copy. Only relevant dimension paragraphs are retained below; no source files were changed.

## BED, QUEEN CLASS — source line 10237

Dimension paragraph begins at line 10253.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure over the
standalone instance's global AABBs — not the intended numbers):
frame footprint 1.55 x 2.10 (locked 1.55 x 2.10); mattress
1.52 x 2.03 x 0.24 (locked TRUE industry size); mattress top
0.65 over the origin floor (class H 0.65); headboard top 1.10
(the kit's panel height). Draw calls: 10 mesh instances
(headboard, footboard, 3 rails, slat deck, mattress, blanket,
2 pillows) — inside the §1 target of 20, cap 35.
```

## NIGHTSTAND — source line 10716

Dimension paragraph begins at line 10742.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure over
the standalone instance's global AABBs): footprint
0.60 x 0.45 (locked 0.60 x 0.45); height 0.65, top over
the origin floor 0.65 — AT the mattress top, delta 0.00
inside §2.2's ±0.05 band. Draw calls: 13 mesh instances
(top, plinth, 2 sides, back, shelf floor, divider,
drawer front + bottom + 2 sides + back, pull inset) —
inside the §1 target of 20, cap 35. Drawer travel,
measured closed-front vs open-front on two standalone
instances: 0.38 = the full box depth.
```

## DRESSER — source line 10825

Dimension paragraph begins at line 10861.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure over
the standalone instance's global AABBs): footprint
1.50 x 0.50 (locked 1.50 x 0.50); height 0.85 (locked
0.85). Draw calls: 20 mesh instances (top, plinth, 2
sides, back, 3 drawers x front + bottom + 2 sides +
back) — AT the §1 target of 20, cap 35. Drawer travel,
measured per row, closed-front vs open-front: row 1
alone 0.42; worst pair (rows 0 + 2 together) 0.42 /
0.42 — the full box depth each time.
```

## CHEST OF DRAWERS — source line 10943

Dimension paragraph begins at line 10967.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure over
the standalone instance's global AABBs): footprint
0.90 x 0.50 (locked 0.90 x 0.50); height 1.20 (locked
1.20). Draw calls: 25 mesh instances (5 carcass + 4
drawers x 5) — over the §1 target of 20, under the 35
cap; see catch (1). Drawer travel, measured per row,
closed-front vs open-front: row 2 alone 0.42; worst
pair (rows 0 + 3 together) 0.42 / 0.42 — the full box
depth each time.
```

## WARDROBE — source line 11111

Dimension paragraph begins at line 11139.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure
over the standalone instance's global AABBs):
footprint 1.20 x 0.60 (locked 1.20 x 0.60); height
1.95 (locked 1.95). Draw calls: 11 mesh instances
(5 carcass + shelf + rail + 2 leaves + 2 pull insets)
— INSIDE the §1 target of 20, no arithmetic owed.
Door leaf measured 0.585 wide; at 105° a leaf rests
0.572 proud of the front plane, inside its swept
travel (the 90° reach = the leaf length, 0.585).
Hanging zone: clear width between the side panels
1.14; rail at y 1.76 with 1.70 clear below it to the
plinth top (a 1.40 dress on a 0.10 hanger needs
1.50); clear depth inside, back face to door inner
face, 0.545 >= a standard 0.45 hanger — the class's
0.60 depth is hanging depth (§2.2), which is why
H7's 0.45-deep built-in is not this class.
```

## DINING TABLE 4 — source line 13994

Dimension paragraph begins at line 14039.

```text
MEASURED FROM THE BUILT GEOMETRY (driver _measure
over the standalone instance's global AABB, the
apron measured separately through its child
node): footprint 1.20 x 0.90 (locked); height
0.75 — the top face AT the §1 work-surface height
class (locked). Apron underside measured at
0.63, as built. Draw calls: 9 mesh instances —
INSIDE the §1 target of 20, no arithmetic owed:
top 1 + legs 4 + aprons 4.
```

## DINING CHAIR — source line 14686

Dimension paragraph begins at line 14754.

```text
MEASURED FROM THE BUILT GEOMETRY (driver
_measure over the standalone instance's global
AABB, the seat measured separately through its
child node): footprint 0.50 x 0.55 (locked);
height 0.90 (locked); seat top measured at
0.45 — the §1 seat class, exact. Draw calls:
10 mesh instances — INSIDE the §1 target of
20, no arithmetic owed: back posts 2 + front
legs 2 + seat 1 + back slats 2 + stretchers 3.
```

