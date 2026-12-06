"""An `Overlay` builds its content when it is first open, and keeps it. A form of twenty token buttons built twenty popups (a search field, a list and its rows
each) only to show none of them: opening one group of the config app's Properties took a third longer for it."""

from tess_ui import App, Signal, ViewModel


class VM(ViewModel):
    views = "main"

    def __init__(self):
        super().__init__()
        self.open = Signal(False)


VIEW = """---
TDL: 0.2
Name: main
---
Container {
  Name: main
  Style { Width: 400, Height: 300 }
  Children {
    Rect { Name: target, Style { Position: absolute, X: 100, Y: 100, Width: 60, Height: 40, Background: primary } }
    Overlay {
      Name: tag
      Anchor: target
      Open: <| open |>
      Children {
        Rect { Name: dot, Style { Width: 12, Height: 12, Background: error } }
      }
    }
  }
}
"""


def opened(tmp_path):
    (tmp_path / "Views").mkdir(exist_ok=True)
    (tmp_path / "Views" / "Main_View.tdl").write_text(VIEW)
    app = App(root=tmp_path)
    app.bind(VM)
    view = app.open_view("Main")
    app.show("main")
    view.window.advance(32)
    return view, app.bindings.viewmodel_for("main")


def names(view):
    return [inst.name for inst in view.handle.composition.walk()]


def test_a_popup_that_was_never_opened_has_no_content_and_one_that_was_keeps_it(tmp_path):
    view, vm = opened(tmp_path)
    assert "tag" in names(view) and "dot" not in names(view), "the overlay is there, its content is not"
    vm.open.set(True)
    view.window.advance(32)
    assert "dot" in names(view)
    vm.open.set(False)
    view.window.advance(32)
    vm.open.set(True)
    view.window.advance(32)
    assert "dot" in names(view), "closed and opened again the content is there"
