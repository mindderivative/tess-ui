"""What the `FormSummary` view cannot do in its own file: say a failed submit once, move the focus to the heading when asked, and take a pressed entry to its field, showing
that first when it is not on screen."""

from __future__ import annotations

from typing import Any, Iterator

from tess_ui import _tip_watch
from tess_ui.i18n import T
from tess_ui.treedrag import announce

__all__ = ["follow", "pick"]


def _summaries(view: Any) -> Iterator[tuple[Any, Any, Any]]:
    """`(instance, read, form)` for every `FormSummary` built in `view` that has a form."""
    for inst in view.handle.composition.walk():
        for ident in inst.identities:
            if ident.widget == "FormSummary" and ident.part is None and inst.id in view._built.outer:
                form = ident.get("form")
                if form is not None:
                    yield inst, ident.get, form


def follow(view: Any) -> None:
    """Called on each sync of `view`, where what it reads is followed: a summary whose form had one more failed submit announces it."""
    seen: dict[str, tuple[Any, int]] = view.__dict__.setdefault("_summary_seen", {})
    for inst, read, form in _summaries(view):
        count = form.rejected.get()
        held = seen.get(inst.id)
        seen[inst.id] = (form, count)
        if held is not None and held[0] is form and count > held[1]:
            # after the sync: the list is built by then
            view.timers.after(0, lambda inst=inst, read=read, form=form: _say(view, inst, read, form), name=f"form-summary:{inst.id}")


def _say(view: Any, inst: Any, read: Any, form: Any) -> None:
    errors = len(form.summary.get())
    if inst.disposed or not errors or not _tip_watch.seen(view._built.outer[inst.id]):
        return
    title = read("title")
    announce(view, T("{title}, {count}", title=T("There is a problem") if title is None else title, count=T("{n} error", "{n} errors", errors)))
    if read("take_focus"):
        for part in inst.walk():
            if part.name == "title" and part.view_root is inst:
                view._built.nodes[part.id].focus()


def pick(view: Any, scope: Any, form: Any, name: str) -> None:
    """An entry was pressed: the focus goes to the field's control. With none on screen, `on_reveal` is called, and the focus is tried again once the view has followed."""
    if form.focus_field(name):
        return
    scope.call_action("on_reveal", [], {})
    view.timers.after(0, lambda: form.focus_field(name), name="form-summary:reveal")
