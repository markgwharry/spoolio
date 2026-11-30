# Upright scale enclosure

A printable enclosure for a filament scale that reads Bambu Lab spool tags. The spool
stands upright on two rollers and leans against a "bookend" that holds the PN532 reader
at the height of the spool's core, where Bambu puts its tags.

**Status: first concept, not yet print-ready.** Nothing here has been printed or
bench-tested. See "Still to do" before slicing anything.

![Front view with a spool](renders/front_with_spool.png)
![Exploded view](renders/exploded.png)
![Inside the base](renders/inside_base.png)

## How it works

- **Base** (fixed): a tub holding the load cell's fixed end on a solid pedestal, an
  ESP32 dev board and the HX711, and a sloped console for the display. The ESP32 sits
  pins-up in a cradle with its USB socket at a slot in the back wall, so jumper wires
  plug on from above. The base is deep enough that they stay clear of the platform.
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
- **Fascia**: a plate in the console face for a 2.8 inch Cheap Yellow Display, which
  runs the existing display sketch and takes 5 V from the ESP32 board.
  `display = "oled13"` gives a faceplate for a 1.3 inch OLED instead.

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
| `esp_l`, `esp_w` | 52 x 28.5 mm | Your ESP32 dev board. They vary a lot between makers. |
| `amp_l`, `amp_w` | 34 x 21 mm | Your HX711 board. |

## Fixings

- Load cell: two M5 bolts up through the base, two M4 bolts down through the platform.
- Bookend: two M3 screws up through the platform.
- Fascia: two M3 self-tapping screws, one each side of the display.
- Reader cover: two M2.5 self-tapping screws.
- Board clips: one M3 self-tapping screw each. The boards hook under two corner posts
  and the clip holds the other end.
- Four 10 mm stick-on feet in the recesses under the base.

## Still to do

- Cable routing from the console to the boards, and a tidy way to anchor the load
  cell's wires.
- Cable strain relief at the USB slot.
- Print orientation notes and a test print of the roller fit.
