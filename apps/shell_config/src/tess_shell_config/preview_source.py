"""The preview model of the configuration folder as the editor has it: `tess_shell.preview.preview(folder, overrides=...)`, with the text of every file that has unsaved changes standing in
for the file on disk, so the View follows what is being typed, not only what was saved. The shell's preview module is imported when it is first needed: an older `tesserae-shell` without
it says so (`PreviewMissing`) instead of stopping the window."""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["OUTPUT", "PreviewMissing", "build_preview", "overrides_of"]

#: The screen the picture shows: a virtual output of the common size (the shell's own monitors are not asked, and nothing is drawn on a real one).
OUTPUT = ("Preview", 1920, 1080, 1.0)


class PreviewMissing(RuntimeError):
    """This `tesserae-shell` has no preview model."""


def overrides_of(folder: Path, models: dict[str, Any]) -> dict[Path, str]:
    """The text of each open file that has unsaved changes, by its path: what the shell is to read in place of the file on disk."""
    return {Path(folder) / rel: model.text for rel, model in models.items() if model.dirty}


def build_preview(folder: Path, overrides: dict[Path, str], shells: list[str] | None = None, measure: bool = False) -> dict[str, Any]:
    """The preview model (`to_dict()` of the shell's, preview_version 1) for `folder` with `overrides`, of the shell files `shells` (their paths from the folder) when given, else of the folder's main
    shell; with `measure` the shell lays every surface out (`layout` on each block, the real `rect` of a content-sized surface). A shell without `shells=` or `measure=` (an older preview
    model) draws its main shell, or the sizes the files declare, whatever was asked."""
    try:
        from tess_shell.preview import VirtualOutput, preview  # type: ignore[import-not-found]  # a tesserae-shell with the preview model (not every one has it)
    except ImportError as error:
        raise PreviewMissing("The View needs a newer tesserae-shell (one with the preview model).") from error
    name, width, height, scale = OUTPUT
    outputs = [VirtualOutput(name, width, height, scale)]
    options: dict[str, Any] = {}
    if shells:
        options["shells"] = list(shells)
    if measure:
        options["measure"] = True
    while True:
        try:
            model = preview(Path(folder), overrides=overrides, outputs=outputs, **options)
            break
        except TypeError:  # a preview model from before one of these arguments: ask for less (the newest argument goes first)
            if not options:
                raise
            options.popitem()
    data: dict[str, Any] = model.to_dict()
    wanted = _outputs_for(data.get("monitors") or [], width, height, scale, VirtualOutput)
    if wanted is not None:  # a Monitor names its screen (`Connector`, `Description`): the shell skipped it, as it matches no output called "Preview". Ask again with the screens the files name.
        while True:
            try:
                return preview(Path(folder), overrides=overrides, outputs=wanted, **options).to_dict()  # type: ignore[no-any-return]
            except TypeError:
                if not options:
                    raise
                options.popitem()
    return data


def _outputs_for(monitors: list[dict[str, Any]], width: int, height: int, scale: float, make: Any) -> list[Any] | None:
    """The virtual outputs the monitors of the model need, in the order of the monitors (the View draws the first), or `None` when every monitor found its output: a Monitor with a `Connector`
    wants an output of that name, one with a `Description` an output with it, any other (an `Index`, the default) the plain "Preview" one."""
    if not any(str(m.get("status", "")).startswith("skipped") and (m.get("connector") or m.get("description")) for m in monitors):
        return None
    outputs: list[Any] = []
    names: set[str] = set()
    for i, monitor in enumerate(monitors):
        if monitor.get("connector"):
            name, extra = str(monitor["connector"]), {}
        elif monitor.get("description"):
            name, extra = f"Output {i + 1}", {"description": str(monitor["description"])}
        else:
            name, extra = OUTPUT[0], {}
        if name not in names:
            names.add(name)
            outputs.append(make(name, width, height, scale, **extra))
    return outputs
