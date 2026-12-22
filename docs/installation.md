# Installation

Tesserae is on PyPI as [**`tesserae-ui`**](https://pypi.org/project/tesserae-ui/)
(you import `tess_ui`; `tesserae` on PyPI is an unrelated project):

```bash
pip install tesserae-ui
```

That also installs the rendering engine, `tess_re`, which is on PyPI as
[`tesserae-engine`](https://pypi.org/project/tesserae-engine/) (imported as
`tess_re`), and the libraries Tesserae reads files with. A virtual environment keeps
it tidy:

```bash
python3 -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install tesserae-ui
python -c "import tess_ui; print('Tesserae is ready')"
```

Tesserae was for a short time also published on PyPI as `tess-ui`, with the same package in it. If you installed that, run `pip uninstall tess-ui`, then `pip install tesserae-ui`:
the two hold the same `tesserae` package, so they must not be installed together.

On the machine with the home server, the latest builds install from the local Forgejo instead: see [Install from the local Forgejo](install-local.md).

## Requirements

- **Python 3.14 or newer.** Tesserae's files are TDL, read with `tess_dl`, which needs 3.14.
- **Linux x86-64.** Linux only for now: Windows and macOS are paused until the framework is stable and mature. On Linux x86-64 every
  dependency, the engine included, installs as a prebuilt wheel. Elsewhere
  (Linux ARM) pip builds `tess_re` from source, which needs Rust; see
  [`tess_re`'s installation guide](https://mindderivative.github.io/tess-re/installation/).
- **A graphics driver the engine can use.** On Linux that means Vulkan.

### If a window won't open on Linux

A session with no Vulkan driver ends with `no GPU adapter available`: install your
distribution's Mesa Vulkan driver.

```bash
sudo apt install mesa-vulkan-drivers      # Debian, Ubuntu
sudo dnf install mesa-vulkan-drivers      # Fedora
```

An X11 session also needs `libxkbcommon-x11` (a Wayland session doesn't); if an
error names it:

```bash
sudo apt install libxkbcommon-x11-0       # Debian, Ubuntu
sudo dnf install libxkbcommon-x11         # Fedora
```

On Debian and Ubuntu, `python3 -m venv` needs `sudo apt install python3-venv`. On Arch and CachyOS `venv` comes with
the `python` package.

## Working on Tesserae

To change Tesserae itself, work from a checkout:

```bash
git clone https://github.com/mindderivative/tess-ui.git
cd tess-ui
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/
python examples/counter/app.py
```

The last command opens a window with a `Count: 0` label and a button that counts.

- **A newer or local `tess_re`.** Tesserae asks for one exact `tess_re` (`tesserae-engine`)
  release, the one its tests were run on, so `pip install --upgrade tesserae-engine`
  changes nothing. To try
  a `tess_re` checkout you're working on, install it editable with
  `python -m maturin develop --release --manifest-path /path/to/tess-re/crates/engine-py/Cargo.toml`
  with Tesserae's environment active, and reinstall the released one with
  `pip install --force-reinstall tesserae-engine` before trusting a test run. A test
  that reads a font file from `tess_re`'s source tree needs `TESS_RE_SOURCE_DIR` set to
  that checkout.
- **Documentation.** `pip install mkdocs mkdocs-material`, then `mkdocs serve`. The Python and
  TDL references and the component and stylesheet pages are written from the code
  (`tools/generate_api_docs.py`, `tools/generate_tdl_docs.py`,
  `tools/generate_component_docs.py`) and tests fail if they are out of date.
- **Editor support.** `tools/generate_schema.py` writes the JSON schemas of the language; see [Editor Support](guide/editor-support.md).
- **Everything else.** [`DEVELOPING.md`](https://github.com/mindderivative/tess-ui/blob/main/DEVELOPING.md) takes a
  clean machine to a working checkout (Fedora, Debian and Ubuntu, Arch and CachyOS), and says how to run
  the whole check, `tools/fullcheck.sh`.
