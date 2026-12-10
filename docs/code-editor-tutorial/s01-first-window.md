# 1. From nothing to a first window

**Goal.** Install what Tesserae needs on Arch or CachyOS, make the project and its environment, and open a window with a view in it.

**At the end** you have the project `tess-editor` with two files, an environment for it, and a window titled "Tesserae Editor" with a heading and a
line under it, in your desktop's light or dark colors. About 30 minutes.

!!! note "This tutorial assumes fish"
    Every command is written for **fish**, the shell this tutorial is written with. Where a bash or zsh reader needs something else, a box says so. The helper
    `mkpy` used below is a fish *function* of the author's: it lives in `~/.config/fish/functions/mkpy.fish` and you already have it. A box explains the same steps
    without it.

## What you need

A Linux desktop session (Wayland or X11) with a Vulkan graphics driver, and Python 3.14 or newer. The commands are for Arch and CachyOS.

## Steps

### 1. Python, uv and a graphics driver

`uv` makes virtual environments and installs packages quickly; `vulkan-tools` has the `vulkaninfo` check.

```fish
sudo pacman -S --needed python uv vulkan-tools
python --version
```

Expect `Python 3.14.x` or newer. If it prints an older version, update (`sudo pacman -Syu`) before you go on: Tesserae's view files (TDL) are read by a
library that needs 3.14.

The engine draws with Vulkan. Check that it finds your graphics card. The Vulkan loader writes its complaints to the error stream (stderr); the answer you
want is on the normal output, so look at that and leave the noise out:

```fish
vulkaninfo --summary 2>/dev/null | grep -E "deviceName|deviceType|driverName"
```

A **good result** is at least one device with a real graphics card, for example:

```text
	deviceType         = PHYSICAL_DEVICE_TYPE_DISCRETE_GPU
	deviceName         = AMD Radeon RX ...
	driverName         = radv
```

(`INTEGRATED_GPU` is fine too. A device named `llvmpipe` with type `CPU` is the software renderer: Tesserae works with it, slowly. It means your card's
driver was not found.) If the command prints nothing at all, there is no usable device: install the driver for your card (`vulkan-radeon` for AMD,
`vulkan-intel` for Intel, `nvidia-utils` for NVIDIA) and look again; run `vulkaninfo --summary 2>&1 | tail -30` to see the loader's own messages.

??? note "Loader messages: ERROR and WARNING lines before the summary"
    Without the filter, `vulkaninfo --summary` may print lines like these before the device list:

    ```text
    ERROR [Loader Message] ... loader_create_instance_chain: Failed to find vkGetInstanceProcAddr in layer ...liblsfg-vk-layer.so
    WARNING: ... ICD for selected physical device does not export vkGetPhysicalDeviceDisplayPropertiesKHR
    ```

    They are noise **unless the device list is empty**. The first kind comes from a *layer*: a library the Vulkan loader puts between a program and the driver
    (frame-rate overlays, frame generators). An *implicit* layer is loaded for every Vulkan program without being asked, so a broken one is reported by all of
    them. Your driver may also lack the display extensions named in the warning, which a window on your desktop does not need. A layer that cannot be loaded is
    skipped: the program still runs.

    To find out which layers your system has, and which one complains:

    ```fish
    ls ~/.config/vulkan/implicit_layer.d ~/.local/share/vulkan/implicit_layer.d /etc/vulkan/implicit_layer.d /usr/share/vulkan/implicit_layer.d 2>/dev/null
    env VK_LOADER_DEBUG=error,warn vulkaninfo --summary 2>&1 | grep -i layer
    ```

    The loader searches those folders (and `/etc/xdg/vulkan`, `/usr/local/etc/vulkan` and `/usr/local/share/vulkan`) for `*.json` manifests; the manifest's
    `"name"` is the layer's name (`grep -h '"name"' <the file>`). `VK_LOADER_DEBUG` takes `error`, `warn`, `info`, `debug`, `layer`, `driver` or `all`.

    You can leave one layer out for a single run without deleting anything, with `VK_LOADER_LAYERS_DISABLE` (a comma-separated list of names or globs, in quotes
    so fish does not expand them; `~implicit~` means every implicit layer):

    ```fish
    env VK_LOADER_LAYERS_DISABLE='VK_LAYER_*lsfg*' vulkaninfo --summary 2>&1 | grep -c ERROR
    env VK_LOADER_LAYERS_DISABLE='~implicit~' python app.py
    ```

    The variable is part of the Vulkan loader (documented in its *Loader Interface Architecture* document); a layer's own manifest may also name a
    `disable_environment` variable that switches just that layer off. Replace the glob in the first line with your layer's real name.

### 2. The project and its environment

The app is called **Tesserae Editor** and lives in a project folder called `tess-editor`. With your `mkpy` function one command makes the folder and the
environment:

```fish
mkpy tess-editor
```

What it does, so you know what you have afterwards:

- makes `~/Projects/pyDev/projects/tess-editor` (the project; an existing empty folder is fine);
- makes a virtual environment for it in `~/Projects/pyDev/pyEnvs/tess-editor`, with `uv`, from your `global-base` Python (3.14, plain build; it falls back
  to the system Python when `global-base` is missing);
- writes `.vscode/settings.json` in the project, pointing VS Code at that environment, and opens the project in VS Code. You can leave VS Code open
  or close it: this tutorial works in the terminal.

The environment lives **outside** the project. That is handy: nothing of it can end up in your repository (there is no `.venv` to ignore), and several
projects can share the same base Python. Activate the environment in every new terminal before you work, and go to the project:

```fish
source ~/Projects/pyDev/pyEnvs/tess-editor/bin/activate.fish
cd ~/Projects/pyDev/projects/tess-editor
which python
```

The prompt now starts with `(tess-editor)` and `which python` prints a path inside `pyEnvs/tess-editor`. Install Tesserae (its PyPI name is `tesserae-ui`; you import
it as `tess_ui`):

```fish
uv pip install tesserae-ui
```

Check it:

```fish
python -c "import tess_ui, tess_re, tess_dl; print('ready')"
uv pip list | grep -i tesserae
```

You should see `ready` and the packages `tesserae-ui`, `tesserae-engine` (the renderer, imported as `tess_re`), `tesserae-dl` (reads view files, imported as
`tess_dl`) and a few more.

??? note "Without mkpy (any shell)"
    `mkpy` only automates these steps. Make the project and an environment yourself; here the environment is inside the project, which is the usual place when you
    have no helper (then put `.venv/` in `.gitignore` later, section 2 shows how):

    ```fish
    mkdir -p ~/projects/tess-editor
    cd ~/projects/tess-editor
    uv venv --python 3.14 .venv
    source .venv/bin/activate.fish
    uv pip install tesserae-ui
    ```

    bash and zsh readers activate with `source .venv/bin/activate`; everything else in this tutorial is the same. With this layout the prompt starts with
    `(.venv)`.

### 3. The view

A **view** is a file that describes what is on screen, in TDL (Tesserae's data language). Views live in a folder called `Views`, and a file's name tells
Tesserae what it is: `Main_View.tdl` is the view named `Main`.

```fish
mkdir Views
```

Create `Views/Main_View.tdl`:

```text title="Views/Main_View.tdl"
--8<-- "docs/code-editor-tutorial/code/s01/Views/Main_View.tdl"
```

Read it from the top:

- The part between the `---` lines is the **header**: the language version (`TDL: 0.2`), the view's own `Name` (`main`) and the Tesserae line the file was
  written for.
- Below it is a tree of **nodes**. A node is a widget written as `Kind { Key: value ... }`. Here a `Container` (a box that lays its children out) holds two
  `Text` nodes.
- `Style` is how a node looks and is laid out: `Flex_Direction: vertical` stacks the children, `Gap` and `Padding` are space, `Width: 100%` and `Height: 100%`
  fill the window.
- Colors are **theme roles**, not numbers: `surface` is the window's background and `on_surface` is the text color that reads on it. The app gets its colors
  from one seed color, in light or dark, so the same view looks right in both.

### 4. The app

Create `app.py` in the project folder:

```python title="app.py"
--8<-- "docs/code-editor-tutorial/code/s01/app.py"
```

- `App(...)` owns the window. `root` is the project folder, where it looks for `Views/`. `theme_seed` is the color all the theme roles are made from (a
  purple here: change it later and see).
- `open_view("Main")` reads `Views/Main_View.tdl` and registers the view. `show("main")` puts the view named `main` (the `Name` in the header) in the window.
  Two names, two steps: you can open many views and show one.
- `run(hot_reload=True)` opens the window and handles input until you close it, and **watches your view files**: save `Views/Main_View.tdl` while the window is open and the window shows the change at once, without a restart. Without `hot_reload=True` the app reads its files only when it starts; this tutorial is about editing the design in files, so it asks for it from the start. With `--check` it draws 20 frames and exits (without hot reload): that is how the tutorial's own tests start the app
  without a person.

### 5. Run it

```fish
python app.py
```

A window titled **Tesserae Editor** opens, 900 by 600, with the heading "Tesserae Editor" and a gray line under it. It follows your desktop's light or dark
setting. Close it with the window's close button.

Run the check the tutorial's tests run, to see what it does:

```fish
python app.py --check
```

The window opens and closes by itself within a second, and the command ends with no error.

### 6. A notes file for this tutorial

Keep one line per thing that surprised you, with the section number. This small fish script writes them for you. Save it as `notes.fish`:

```fish
#!/usr/bin/env fish
# fish notes.fish 1 "what happened"
echo (date "+%Y-%m-%d %H:%M") "section $argv[1]:" $argv[2..-1] >> NOTES.md
```

Use it like this:

```fish
fish notes.fish 1 "vulkaninfo showed no device until I installed vulkan-radeon"
```

Tell whoever is helping you what is in `NOTES.md`; it is how the next section gets better.

## The three most likely mistakes

1. **`ModuleNotFoundError: No module named 'tess_ui'`.** The environment is not active in this terminal (the prompt has no `(tess-editor)`), or you installed the
   other PyPI project called `tesserae`. Run the `source` line from step 2, then `uv pip install tesserae-ui`.
2. **`no GPU adapter available`.** The engine found no Vulkan device. Run the `vulkaninfo` line of step 1: if it prints no card (`llvmpipe` is not one), install the driver from step 1 and log out
   and in once.
3. **`ProjectError: no view called 'Main' (Main_View.tdl) in ...`.** The file is not where the app looks: it must be `Views/Main_View.tdl` inside the folder
   `root` points to, with that exact name (a capital `M` and `_View.tdl`).

## Check yourself

- `python --version` says 3.14 or newer, and the `vulkaninfo` line of step 1 shows your graphics card (loader ERROR and WARNING lines are not a failure).
- `which python` prints a path in your environment, and `python -c "import tess_ui"` works.
- You can say what `Views/Main_View.tdl`, `App`, `open_view` and `show` each do, in one sentence.
- Changing `Text: "Tesserae Editor"` to something else changes the heading: save the file while the window is open and it changes at once (hot reload), or run again.
- Changing the `theme_seed` numbers (try `(0, 120, 80, 255)`) changes the accent colors, and the window still reads well in both light and dark.

## Checkpoint

Nothing to commit yet: the next section sets up git and Forgejo, and then you commit what you have built so far (`app.py`, `Views/Main_View.tdl`, `notes.fish`
and `NOTES.md`). The environment is outside the project, so there is nothing of it to leave out; `.vscode/` is the one folder mkpy added that you will decide
about (section 2 recommends ignoring it).

## What is next

Section 2 puts the project under version control and on your own Forgejo, so every later section can end with a commit.
