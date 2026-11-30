"""Render the STL files written by scale.py to PNG (offscreen VTK).

    python scale.py && xvfb-run -a python render.py
"""

from pathlib import Path

import vtk

HERE = Path(__file__).parent
OUT = HERE / "out"
RENDERS = HERE / "renders"

# colours follow the Filamentarium palette (design/tokens.css)
PAPER = (0.957, 0.925, 0.867)
INK = (0.18, 0.14, 0.10)
SEPIA = (0.545, 0.369, 0.235)
OXBLOOD = (0.478, 0.180, 0.165)
STEEL = (0.70, 0.72, 0.74)

PARTS = {
    "base": (INK, 1.0),
    "fascia": (SEPIA, 1.0),
    "platform": (PAPER, 1.0),
    "bookend": (PAPER, 1.0),
    "reader_cover": (SEPIA, 1.0),
    "roller_front": (SEPIA, 1.0),
    "roller_back": (SEPIA, 1.0),
    "board_clip_esp": (SEPIA, 1.0),
    "board_clip_amp": (SEPIA, 1.0),
    "axle_pin_left_front": (INK, 1.0),
    "axle_pin_left_back": (INK, 1.0),
    "axle_pin_right_front": (INK, 1.0),
    "axle_pin_right_back": (INK, 1.0),
    "axle_spacer_front": (INK, 1.0),
    "axle_spacer_back": (INK, 1.0),
}
GHOSTS = {
    "ghost_spool": ((0.25, 0.25, 0.26), 1.0),
    "ghost_filament": (OXBLOOD, 1.0),
    "ghost_load_cell": (STEEL, 1.0),
    "ghost_boards": ((0.16, 0.36, 0.26), 1.0),
    "ghost_bearings": (STEEL, 1.0),
}

# name: (camera direction from the model, which actors to hide, explode offsets)
VIEWS = {
    "front_with_spool": ((0.9, -1.6, 0.75), (), {}),
    "front_empty": ((0.9, -1.6, 0.9), ("ghost_spool", "ghost_filament"), {}),
    "reader_side": ((-1.5, -1.0, 0.6), ("ghost_spool", "ghost_filament"), {}),
    "back": ((-0.8, 1.6, 0.8), (), {}),
    "exploded": (
        (1.2, -1.5, 0.7),
        ("ghost_spool", "ghost_filament"),
        {
            "platform": (0, 0, 45),
            "bookend": (-35, 0, 75),
            "reader_cover": (-70, 0, 75),
            "roller_front": (0, 0, 80),
            "roller_back": (0, 0, 80),
            "fascia": (0, -30, 25),
            "ghost_load_cell": (0, 0, 18),
            "ghost_bearings": (0, 0, 80),
            "axle_pin_left_front": (-18, 0, 80),
            "axle_pin_left_back": (-18, 0, 80),
            "axle_pin_right_front": (22, 0, 80),
            "axle_pin_right_back": (22, 0, 80),
            "axle_spacer_front": (10, 0, 80),
            "axle_spacer_back": (10, 0, 80),
        },
    ),
    "inside_base": (
        (0.5, 1.2, 1.6),
        ("ghost_spool", "ghost_filament", "platform", "bookend", "reader_cover", "roller_front", "roller_back"),
        {},
    ),
}


def actor(name, colour, opacity, offset=(0, 0, 0)):
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(OUT / f"{name}.stl"))
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(reader.GetOutputPort())
    normals.SetFeatureAngle(35)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    a = vtk.vtkActor()
    a.SetMapper(mapper)
    a.GetProperty().SetColor(*colour)
    a.GetProperty().SetOpacity(opacity)
    a.GetProperty().SetAmbient(0.38)
    a.GetProperty().SetDiffuse(0.75)
    a.GetProperty().SetSpecular(0.12)
    a.GetProperty().SetSpecularPower(20)
    a.SetPosition(*offset)
    return a


def render(view, size=(1400, 1050)):
    direction, hidden, explode = VIEWS[view]
    ren = vtk.vtkRenderer()
    ren.SetBackground(0.93, 0.90, 0.85)
    ren.SetBackground2(0.99, 0.98, 0.96)
    ren.GradientBackgroundOn()
    for name, (colour, opacity) in {**PARTS, **GHOSTS}.items():
        if name in hidden:
            continue
        ren.AddActor(actor(name, colour, opacity, explode.get(name, (0, 0, 0))))
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.SetSize(*size)
    cam = ren.GetActiveCamera()
    cam.SetViewUp(0, 0, 1)
    cam.SetPosition(*direction)
    cam.SetFocalPoint(0, 0, 0)
    cam.SetViewAngle(22)
    ren.ResetCamera()
    cam.Zoom(0.92)
    ren.ResetCameraClippingRange()
    win.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.Update()
    RENDERS.mkdir(exist_ok=True)
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(RENDERS / f"{view}.png"))
    writer.SetInputConnection(grab.GetOutputPort())
    writer.Write()


if __name__ == "__main__":
    for name in VIEWS:
        render(name)
        print("wrote", name)
