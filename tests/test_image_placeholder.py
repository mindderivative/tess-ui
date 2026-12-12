"""Image: an opt-in placeholder for a missing or absent picture (AC-IMG-4) and a 200 ms fade-in (AC-IMG-6)."""

from pathlib import Path

import pytest
from loguru import logger
from PIL import Image

from tess_ui import App, Signal, ViewModel, tokens
from tess_ui.spec import ComponentError
from tess_ui.spec.images import extract_images


def role(view, name):
    return (view._scheme or tokens.BASELINE)[name]


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.src = Signal("")


def png(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (4, 4), (255, 0, 0)).save(path)


def opened(root: Path, props: str, reduced_motion: bool = False):
    (root / "Views").mkdir(exist_ok=True)
    (root / "Views" / "Main_View.tdl").write_text(f"""---
TDL: 0.2
Name: main
Tesserae: "0.6"
---
Container {{
  Name: main
  Style {{ Width: 200, Height: 200 }}
  Children {{
    Image {{ Name: pic, {props}, Alt: A picture, Style {{ Width: 96, Height: 96, Corner_Radius: medium }} }}
  }}
}}
""")
    app = App(root=root, width=200, height=200, reduced_motion=reduced_motion)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    return view, app.bindings.viewmodel_for("main")


def run(view, frames):
    for _ in range(frames):
        view.window.advance(16)


def test_a_missing_file_still_fails_the_view_by_default(tmp_path):
    with pytest.raises(ComponentError, match="cannot read"):
        opened(tmp_path, "Src: gone.png")


def test_with_placeholder_a_missing_file_shows_the_glyph_on_surface_container_highest(tmp_path):
    view, _ = opened(tmp_path, "Src: gone.png, Placeholder: true")
    run(view, 4)
    box = view.node("root.pic")
    assert box.get("fill") == role(view, "surface_container_highest") and (box.get("layout_width"), box.get("layout_height")) == (96.0, 96.0)
    assert box.get("corner_radius") == 12.0 and box.get("role") == "img" and box.get("label") == "A picture"
    glyph = view.node("root.pic.placeholder")
    assert glyph.get("fill") == role(view, "on_surface_variant") and glyph.get("layout_x") == (96 - 24) / 2


def test_with_placeholder_no_source_shows_it_too(tmp_path):
    view, _ = opened(tmp_path, "Src: <| src |>, Placeholder: true")
    run(view, 4)
    assert view.node("root.pic").get("fill") == role(view, "surface_container_highest")


def test_a_valid_file_replaces_the_placeholder_with_the_picture(tmp_path):
    view, vm = opened(tmp_path, "Src: <| src |>, Placeholder: true")
    run(view, 4)
    png(tmp_path / "Views" / "red.png")
    vm.src.set("red.png")
    run(view, 4)
    node = view.node("root.pic")
    assert node.get("rgba") == b"\xff\x00\x00\xff" * 16 and node.get("pixel_width") == 4


def test_a_missing_file_is_warned_about_once_however_often_it_is_built(tmp_path):
    messages = []
    sink = logger.add(lambda m: messages.append(m.record["message"]), level="WARNING")
    try:
        spec = {"id": "img", "kind": "Image", "image": {"src": "gone.png", "placeholder": True}}
        for _ in range(3):
            extract_images({"id": "root", "kind": "Container", "children": [dict(spec)]}, tmp_path)
    finally:
        logger.remove(sink)
    assert len([m for m in messages if "gone.png" in m]) == 1


def test_a_path_that_escapes_the_view_gets_the_placeholder_too(tmp_path):
    spec = {"id": "img", "kind": "Image", "image": {"src": "/etc/passwd", "placeholder": True}}
    out, frames = extract_images(spec, tmp_path)
    assert out["kind"] == "Container" and frames == [] and out["children"][0]["icon"] == {"name": "image"}


def test_a_picture_fades_in_over_200_ms(tmp_path):
    png(tmp_path / "Views" / "red.png")
    view, _ = opened(tmp_path, "Src: red.png")
    node = view.node("root.pic")
    assert node.get("opacity") < 0.5
    run(view, 6)
    assert 0.0 < node.get("opacity") < 1.0
    run(view, 12)
    assert node.get("opacity") == 1.0


def test_under_reduced_motion_the_picture_is_there_in_the_first_frame(tmp_path):
    png(tmp_path / "Views" / "red.png")
    view, _ = opened(tmp_path, "Src: red.png", reduced_motion=True)
    run(view, 1)
    assert view.node("root.pic").get("opacity") == 1.0


def test_a_new_source_fades_in_again(tmp_path):
    png(tmp_path / "Views" / "a.png")
    png(tmp_path / "Views" / "b.png")
    view, vm = opened(tmp_path, "Src: <| src |>, Placeholder: true")
    vm.src.set("a.png")
    run(view, 30)
    node = view.node("root.pic")
    assert node.get("opacity") == 1.0
    vm.src.set("b.png")
    run(view, 3)
    assert node.get("opacity") < 1.0
    run(view, 30)
    assert node.get("opacity") == 1.0
