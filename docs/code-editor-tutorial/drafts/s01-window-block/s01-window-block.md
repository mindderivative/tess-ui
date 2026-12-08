# 1. From nothing to a first window

**Goal.** Install what Tesserae needs on Arch or CachyOS, make the project and its environment, and open a window with a view in it.

**At the end** you have the project `tess-editor` with three files, an environment for it, and a window titled "Tesserae Editor" with a heading and a
line under it, in your desktop's light or dark colors. The window's title, size and color are written in the window's own view file, not in Python. About 30 minutes.

!!! warning "Draft: needs the next toolkit release"
    This is a rewrite of section 1 for the toolkit release that adds `Width`, `Height`, `Theme_Seed`, `Dark` and the other window keys to the `Window` block. The
    released `tesserae-ui` does not know them yet, so this page is not in the tutorial's navigation and its code is not run by the tutorial's CI (which installs the
    released package). Until that release, section 1 as it stands is the one to follow. The code here is tested against the development version of the toolkit.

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

### 3. The window

An app's **window** is the frame the desktop draws around it: a title, a size, a color. Tesserae describes the window in a view file of its own, in TDL (Tesserae's
data language), so the people who design the app can find and change it without reading Python. Views live in a folder called `Views`, and a file's name tells
Tesserae what it is: `Window_View.tdl` is the view named `Window`, the app's one window.

```fish
mkdir Views
```

Create `Views/Window_View.tdl`:

```text title="Views/Window_View.tdl"
--8<-- "docs/code-editor-tutorial/drafts/s01-window-block/Views/Window_View.tdl"
```

Read it from the top:

- The part between the `---` lines is the **header**: the language version (`TDL: 0.2`), the view's own `Name` and the Tesserae line the file was written for.
- `Window { ... }` is the root block. `Title` is what the window's title bar and the desktop's task list show, and it must not be empty. `Width` and `Height` are the
  size in dp when the window first opens, and `Min_Width` and `Min_Height` the least the user can make it.
- `Theme_Seed` is the color all the theme roles are made from, written `"#RRGGBB"` (a purple here: change it later and see). `Dark` is `SYSTEM` (follow the desktop's light or
  dark setting), `LIGHT` or `DARK`.
- `Style { Background: surface }` paints the window with the theme's background. Colors are **theme roles**, not numbers: `surface` is the background and `on_surface` is the
  text color that reads on it, so the same view looks right in light and dark.
- `Children` is what is inside the window. `Main { ... }` shows another view, `Main_View.tdl`, here: a view that is called is part of the view that calls it.

Create `Views/Main_View.tdl`, the content:

```text title="Views/Main_View.tdl"
--8<-- "docs/code-editor-tutorial/drafts/s01-window-block/Views/Main_View.tdl"
```

- A node is a widget written as `Kind { Key: value ... }`. A `Container` (a box that lays its children out) holds two `Text` nodes.
- `Flex_Direction: vertical` stacks the children, `Gap` and `Padding` are space, `Width: 100%` and `Height: 100%` fill the window.

### 4. The app

Create `app.py` in the project folder:

```python title="app.py"
--8<-- "docs/code-editor-tutorial/drafts/s01-window-block/app.py"
```

- `App(root=ROOT)` owns the window, and `root` is the project folder, where it looks for `Views/`. It needs nothing else: before it makes the window it reads the `Window` block of
  `Views/Window_View.tdl`, so the window is created with its title, its size and its colors, and the first thing drawn already has them.
- `open_view("Window")` reads `Views/Window_View.tdl` and makes it the app's window. It shows what the view contains (here `Main`), so there is no `show()` step.
- `run()` opens the window and handles input until you close it. With `--check` it draws 20 frames and exits: that is how the tutorial's own tests start the app
  without a person.

**One setting, two places.** `App(...)` takes the same settings as arguments (`App(width=900, title="Tesserae Editor", theme_seed=(103, 80, 164, 255))`). When you give both, the
argument wins over the `Window` block, and the app logs one line saying so. Pick one place per app; the tutorial uses the window view because it is where a designer looks.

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

Now change the title in `Views/Window_View.tdl` and run again: the window's title changes. To see the window follow an edit while the app runs, change `app.run()` in
`app.py` to `app.run(hot_reload=True)` and save `Window_View.tdl` while the window is open: a new `Title`, `Theme_Seed` or `Dark` shows at once, while `Width`, `Height` and
`Start_Position` only apply when the window first opens, so a reload never resizes a window you have resized.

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
3. **`Window Dark: 'Purple' is not allowed, it takes SYSTEM, LIGHT, DARK`.** The window keeps its default and the app logs this line (and lists it in `app.window_problems`)
   instead of stopping. Write the value as the line says: `Dark: DARK`. The same goes for `Theme_Seed` (`"#RRGGBB"`), `Width` and `Height` (whole numbers of dp, at least the minimum size) and an empty `Title`.

## Check yourself

- `python --version` says 3.14 or newer, and the `vulkaninfo` line of step 1 shows your graphics card (loader ERROR and WARNING lines are not a failure).
- `which python` prints a path in your environment, and `python -c "import tess_ui"` works.
- You can say what `Views/Window_View.tdl`, `Window`, `App` and `open_view` each do, in one sentence.
- Changing `Title: "Tesserae Editor"` to something else and running again changes the window's title; changing `Width: 900` changes how wide it opens.
- Changing `Theme_Seed` (try `"#007850"`) changes the accent colors, and `Dark: DARK` makes it dark whatever the desktop says.

## Checkpoint

Nothing to commit yet: the next section sets up git and Forgejo, and then you commit what you have built so far (`app.py`, `Views/Window_View.tdl`, `Views/Main_View.tdl`, `notes.fish`
and `NOTES.md`). The environment is outside the project, so there is nothing of it to leave out; `.vscode/` is the one folder mkpy added that you will decide
about (section 2 recommends ignoring it).

## What is next

Section 2 puts the project under version control and on your own Forgejo, so every later section can end with a commit.
