"""The catalog domain of the Configuration Application (`tess_shell_config`): the app passes it to the toolkit, the template is current, and the pseudo-locale fixture of the later slices works.

No word of the app goes through `T` yet (see `docs/design/shell-config-i18n.md`, slice 0), so with no catalog the app reads as before.
"""

import shutil
from pathlib import Path

import pytest

import tess_shell_config
from tess_shell_config.app import DOMAIN, LOCALE_DIR, build
from tess_shell_config.session import ConfigSession
from tess_ui import i18n
from tess_ui.i18n import T
from tess_ui.i18n_tools import Catalog, Entry, dump_po, extract, load_po

CONFIG = Path(__file__).parent / "fixtures" / "config"
PACKAGE = Path(tess_shell_config.__file__).parent
TEMPLATE = LOCALE_DIR / f"{DOMAIN}.pot"


def make_window(tmp_path, **options):
    folder = tmp_path / "cfg"
    shutil.copytree(CONFIG, folder)
    return build(ConfigSession(folder, state_dir=tmp_path / "state"), reduced_motion=True, **options)


def test_the_catalogs_are_in_the_package_so_the_wheel_carries_them():
    assert DOMAIN == "tess_shell_config"
    assert LOCALE_DIR == PACKAGE / "locale"
    assert TEMPLATE.is_file()


def test_the_extract_template_is_current():
    """A message added without running `python -m tess_ui.i18n extract ...` (see the command in the design note) makes the committed template stale: this is red."""
    catalog, warnings = extract(PACKAGE, DOMAIN)
    assert not warnings, "a call whose message is not a literal is not extracted:\n" + "\n".join(warnings)
    assert dump_po(catalog) == TEMPLATE.read_text(encoding="utf-8"), (
        "the template is out of date: python -m tess_ui.i18n extract apps/shell_config/src/tess_shell_config --domain tess_shell_config "
        "-o apps/shell_config/src/tess_shell_config/locale/tess_shell_config.pot")


def test_no_compiled_catalog_is_committed():
    """The toolkit commits no `.mo`; a language of the app is a `.po` and the `.mo` is built from it."""
    assert not list(LOCALE_DIR.rglob("*.mo"))


def test_the_window_reads_as_before_with_no_catalog(tmp_path):
    built = make_window(tmp_path)
    assert built.window.get("title") == "Tesserae Shell Configuration"
    built.app.set_locale("xx")
    assert built.window.get("title") == "Tesserae Shell Configuration"
    assert T("A message nobody translated") == "A message nobody translated"


def test_the_app_domain_is_loaded_from_its_locale_folder(tmp_path, pseudo_locale):
    template = Catalog(load_po(TEMPLATE).header, [Entry("Save the file"), Entry("{n} file", plural="{n} files"), Entry("Save", context="menu")])
    built = make_window(tmp_path, locale_dir=pseudo_locale(pot=template))
    assert T("Save the file") == "Save the file"  # English until the locale changes
    built.app.set_locale("xx")
    assert T("Save the file") == "[Save the file]"
    assert T("Save", context="menu") == "[Save]"
    assert T("{n} file", "{n} files", 1) == "[1 file]"
    assert T("{n} file", "{n} files", 3) == "[3 files]"
    built.app.set_locale("en")
    assert T("Save the file") == "Save the file"


def test_the_pseudo_locale_has_a_marker_for_each_plural_form(tmp_path, pseudo_locale):
    template = Catalog(load_po(TEMPLATE).header, [Entry("{n} finding", plural="{n} findings")])
    i18n.translator.add_catalog_dir(DOMAIN, pseudo_locale(language="pl", pot=template, forms=3))
    i18n.translator.set_locale("pl")
    assert [T("{n} finding", "{n} findings", n) for n in (1, 2, 5)] == ["[1 finding]", "[2 findings]", "[5 findings #2]"]
