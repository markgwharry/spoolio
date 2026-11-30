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

- **Base** (fixed): a tub holding the load cell's fixed end on a solid pedestal, a
  Seeed XIAO ESP32-C6 and the HX711, and a sloped console for the display. The ESP32 sits
  pins-up in a cradle with its USB socket at a slot in the back wall, so jumper wires
  plug on from above. The base is deep enough that they stay clear of the platform.
- **Platform** (weighed): a plate on the load cell's free end. It carries both rollers
  and the bookend, so everything the spool touches is weighed and the spool can lean on
  the bookend without spoiling the reading. A 2 mm shadow gap separates it from the base,
  and the base walls act as an overload stop.
- **Bookend**: holds the PN532 behind a 1.2 mm window. The reader centre sits
  `tag_radius` below the hub axis; turn the spool until the tag passes the engraved ring.
  On a Bambu spool the tag sits just outside the 87 mm cardboard core, about 56.5 mm
  from the centre. Stick your own NFC tags at the same distance on other spools.
  The reader's wires run down a covered channel and must be left slack where they cross
  into the base.
- **Rollers**: printed tubes with a 608 bearing (8 x 22 x 7 mm) pressed into each end,
  four bearings in all. They run on printed 8 mm axle pins: the left pins sit in blind
  holes in the bookend, and the right pins push in through the lugs from outside.
  A collar on each left pin and a loose spacer ring on each right pin bear on the
  bearings' inner races, so a roller cannot slide sideways and rub.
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
| `tag_radius` | 56.5 mm | Distance from the hub axis to the tag. Measured on a Bambu spool with a ruler; the largest gap that still reads has not been tested. |
| `reader_w`, `reader_h` | 43.5 x 41.5 mm | Your PN532 board. |
| `cell_*` | 80 x 12.7 x 12.7 mm, M5 and M4 | Your load cell's size, hole positions and threads. |
| `DISPLAYS` | see `scale.py` | The `cyd28` values follow the LCDwiki drawing for the 2.8 inch ESP32-32E board. Check where the screen sits along your board. |
| `esp_l`, `esp_w` | 21 x 17.8 mm | Seeed XIAO ESP32-C6. Change these for another board. |
| `bearing_od`, `bearing_w`, `stub_d` | 22, 7, 8 mm | Your bearings, if they are not 608s. |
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
- Print orientation notes, and a test print of the bearing pockets and axle pins to
  tune the press fit.
