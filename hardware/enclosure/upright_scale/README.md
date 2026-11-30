# Upright scale enclosure

A printable enclosure for a filament scale that reads Bambu Lab spool tags. The spool
stands upright on two rollers and leans against a "bookend" that holds the PN532 reader
at the height of the spool's core, where Bambu puts its tags.

**Status: first concept, not yet print-ready.** Nothing here has been printed or
bench-tested. See "Still to do" before slicing anything.

![Front view with a spool](renders/front_with_spool.png)
![Exploded view](renders/exploded.png)

## How it works

- **Base** (fixed): a tub holding the load cell's fixed end on a solid pedestal, the
  controller, and a sloped console for the display. USB-C exits at the back.
- **Platform** (weighed): a plate on the load cell's free end. It carries both rollers
  and the bookend, so everything the spool touches is weighed and the spool can lean on
  the bookend without spoiling the reading. A 2 mm shadow gap separates it from the base,
  and the base walls act as an overload stop.
- **Bookend**: holds the PN532 behind a 1.2 mm window. The reader centre sits
  `tag_radius` below the hub axis; turn the spool until the tag passes the engraved ring.
  The reader's wires run down a covered channel and must be left slack where they cross
  into the base.
- **Rollers**: printed, with integral stub axles. One end sits in a blind hole in the
  bookend and the other drops into a U slot.
- **Fascia**: a plate in the console face. `display = "cyd28"` suits a 2.8 inch Cheap
  Yellow Display, and `"oled13"` suits a 1.3 inch OLED.

## Building the files

```bash
pip install cadquery vtk pillow
python scale.py                 # STL per part and a STEP assembly in ./out
xvfb-run -a python render.py    # PNG renders in ./renders
```

All dimensions are parameters in `Params` at the top of `scale.py`.

## Measure before printing

| Parameter | Default | Check |
| --- | --- | --- |
| `tag_radius` | 40 mm | Distance from the hub axis to the tag, from a bench test with the reader held against a Bambu spool. The default is a placeholder. |
| `reader_w`, `reader_h` | 43.5 x 41.5 mm | Your PN532 board. |
| `cell_*` | 80 x 12.7 x 12.7 mm, M5 and M4 | Your load cell's size, hole positions and threads. |
| `DISPLAYS` | see `scale.py` | Mounting hole spacing of your display board. |

## Still to do

- Fixings for the fascia and the reader cover.
- Mounts for the controller and the load cell amplifier inside the base.
- A dust lip under the platform edge, feet, and cable strain relief.
- Print orientation notes and a test print of the roller fit.
