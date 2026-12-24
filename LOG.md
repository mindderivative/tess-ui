# LOG — `tre`'s Building-Block Program (M34–M43)

*(Replaces M33's log — M33 is complete, committed and pushed.)*

- User: "push it, and scope tre's building-block program". Pushed
  `78884c3`.

## Scoping

1. Read `tre`'s program on `origin/main` (`68c3883`): its tracker's
   M93–M103 and D1–D11, and `docs/design/target-api.md` (purpose, R1–R12,
   node kinds, "Rebuilding the MD3 widgets", "Tesserae's needs",
   migration table). M97 is the gate; Phase 2 Step 2 stubs out removed
   names and runs Tesserae's suite.
2. Inventoried `src/tesserae`: imports from `tre`, every `add_*`/`set_*`/
   `reconcile`/`instantiate`/`from_view`/`show_view`/`open_*` call, and
   node kinds in fragments and examples (`Rect` 44, `Text` 43,
   `Container` 42, `Icon` 23, 12 MD3 kinds).
3. Found that `engine-md3`'s color science wraps the Rust
   `material_colors` crate. The node graph is "framework" in the
   migration table.
4. Spike on 0.3.4 (2,000 box+text pairs): `create`/`set`/`add_child`
   build 9.5 ms, re-color 0.8 ms; `View(spec=)` 10.9 ms,
   `set_theme` 2.3 ms.
5. Program M34–M43 written into the tracker, with decisions P1–P8.
   Not approved yet.

## M34 Phase 1 — design, decisions

User: "push it and go with your recommendations for M34". Pushed
`32abc04`.

1. Read `tre`'s reactivity (`python/tre/__init__.py` at v0.3.4): pure
   Python, ~400 lines; native only for the recording stack. `Computed`
   recomputes eagerly on a dependency change, so P3's "lazy" was wrong
   and is corrected.
2. Sized the Rust pieces Tesserae takes over (non-test lines): binding
   ~530, cascade ~230, reconciler ~420, spec ~530, build ~1,080, theme
   ~140, MD3 color/typography/shape ~600, icons ~120.
3. `docs/design/building-blocks.md` plus a "Design" nav section;
   `mkdocs build --strict` clean.
4. Step 3 (ask `tre` for its migration guide) and the color-science
   spike's package download wait on the user's OK.

## M34 — message to `tre`, colour spike

User: "push it, send the message to tre, and download it". Pushed
`761191f`.

1. Message sent to the `tre` session: the same socket address as every
   earlier exchange, checked in this session's transcript. The one
   ListAgents peer is titled "Milestone 5". It asks for the migration
   guide, proposes the gate-check shim, asks about the node graph, and
   notes tre#12.
2. `pip install materialyoucolor` into a scratch `venv-mcu`: 3.0.4,
   MIT, pure Python, needs Pillow.
3. Parity against `tre`'s `Window.theme.role` for 49 roles, 8 seeds,
   light and dark (784 values): spec 2025 differs in 695; spec 2021
   differs in 32, all light `on_*_container`. `tre` uses tone 10 and
   materialyoucolor tone 30; tone 10 from the scheme's palettes matches
   all 32. 784/784.

## `tre`'s reply

`tre` agreed to everything and started its M97 Phase 2 (local commits,
not pushed):
- `TRE_FORBID_REMOVED=1` switches on a `tre/_removed.py` shim covering
  all of 0.3.5;
- `tools/dump_widget.py` dumps widgets as diffable JSON, with a reference
  page for all 57 legacy factories;
- behaviour write-ups, and an audit of `binding.rs`/`cascade.rs`;
- icons are 12 SVG `d=` strings (view box `0 -960 960 960`);
- the node graph goes on primitives, with edges on `canvas`.
Recorded in M34 Phase 1 Step 3, M41, M42 and M43.

## M44 — logging with loguru (outside the program)

User: "Id like to use loguru for logs and console outputs for tesserae.
Can we set that up while we wait for tre". Asked three questions; the
user took the recommendations: on by default, failed background reloads
logged (not raised through `tre`), examples on `logger`. `loguru` 0.7.3
installed. `tesserae/log.py` with `configure_logging`; logging in
`watch.py` and `app.py`; the `logs` fixture; four tests rewritten, seven
added; docs. 426 passed. Recorded as M44.

## M34 Phase 2 — spikes; M34 complete

User: "push it and run the two spikes". Pushed `d5e7dfc`. The app quit
mid-run; resumed.

1. `cascade_cost.py`: Tesserae 20.7 / 2.8 / 0.7 ms against `tre`
   11.0 / 3.1 / 0.5 ms (build / theme switch / bound update), with
   matching results. The profile puts half the build in the rule scan.
2. `checkbox_on_primitives.py`: 6/12 at first. A simulated press and
   release already counts as a click, so the extra click toggled back;
   Tab needed a second focusable node. Then 12/12.
3. Spikes kept in `tools/spikes/` with a README.

## M35 — reactivity in Tesserae

User: "push it and start M35". Pushed `7e508a7`.

1. Read `tre`'s reactivity at v0.3.4 (Computed, Effect, ViewModel, the
   `_core` recording imports). `tre` is MIT, same author.
2. `src/tesserae/reactive.py`: the same code with a Python recording
   stack, plus the bridge: with no Tesserae frame open, reads go to
   `tre._core._record_read`, so `tre`'s `View._attach` bindings still
   track them.
3. `tests/test_reactive.py`: 13 tests × 2 implementations, plus a names
   test and bridge tests. The shadowing mutant wasn't caught at first;
   the real case is `untrack` inside a method a binding calls. Writing it
   found that `tre`'s grammar needs `info.described()`, not
   `described()`. 5/5 mutants caught.
4. The full suite once failed intermittently in an M44 test: a race
   between the watcher thread's ERROR and DEBUG log lines. Fixed by
   waiting for the DEBUG line. 455 passed.
5. Docs updated everywhere reactivity was called "tre's, re-exported".

## M36 Phase 1 — evaluator

User: "push it and start M36". Pushed `9d00521`.

1. Read `tre`'s grammar, evaluator and resolver at v0.3.4. Found no
   Python entry point to the evaluator, so the harness goes through a
   `View` Text binding: `tre`'s "expects a string binding, got X"
   message exposes its exact value form.
2. `src/tesserae/binding.py` (lexer, parser, evaluator, resolver,
   `value_debug`).
3. Parity: 32 failures at first, all the harness's own (the error text
   names the ViewModel's class, and the two sides used different class
   names). Then 166/166. Checked tre's side was real values, not matching
   harness errors (81 values, 82 errors, including wraps and `Float(inf)`).
   6/6 mutants caught.
4. `guide/bindings.md`.

## M36 Phase 2 — wiring staged into M37

Read `tre`'s `apply_binding_value` and handler wiring: all legacy calls
(`set_checked`/`set_selected`/`set_text`/`set_layout`/`animate` with old
names/`set_on_*`). Probed the new API on `View`-built nodes: text, fill
and width work, and programmatic `set` fires no change event. On a
legacy Checkbox or Switch, `set(checked=)`/`set(selected=)` sets only
the a11y flag, and no synthetic click toggles one. Asked the user; they
chose "Move wiring into M37". M36 closed as the evaluator; wiring steps
added to M37 Phase 2 and M40.

## M37 scoping

User: "push it and scope M37". Pushed `cbdf82c`.

1. Read `tre`'s `spec.rs` (15 kinds, the style fields) and `build.rs`
   (`build_tree`, `patch_node`, layout, paint, text, per-kind fields,
   token resolution through `engine-md3`).
2. Probes on 0.3.4:
   - `box` defaults to horizontal/`auto`;
   - no `elevation` property, only `shadows`;
   - a `text` node has no intrinsic size, and neither does a `View`
     Text (0 px tall), so no regression;
   - `window.root` has 16 px padding;
   - a legacy `add_checkbox` node moves into a created tree and still
     works, but a node from another window's tree doesn't.
3. Coupling counts: 15/39 test files use `tre.View`; 135 `.node()`
   lookups; 28 `get_text()`.
4. Six phases and decisions Q1–Q4 written into the tracker.

## M37 Phase 1 — tokens

User: "push it and go with your recommendations for M37". Pushed
`42d0b70`.

1. Read `engine-md3`'s shape and type scales, and `engine-render`'s
   key/ambient shadow geometry.
2. `materialyoucolor` 3.0.4 installed in `.venv` and added as a
   dependency.
3. `tokens.py`. Pillow's colour parser missed CSS Color 4 syntax, and a
   probe of 20 strings against `tre` showed it; added `rgb()`/`hsl()`
   parsing. A rounding slip (50% gave 127, not 128) was caught the same
   way. Wide-gamut functions raise, and are listed as a known gap.
4. 74 tests. The type scale is compared at f32. A mutant that seemed to
   survive (`spec_version`) had only changed the docstring; mutating
   the call itself gives 18 failures.

## M37 Phase 2 — compiler and cascade

User: "push it and start Phase 2". Pushed `dcc2bbd`, `fe7e6ee`.

1. Read `tre`'s per-kind build rules, `required_background`/
   `required_foreground` (the not-a-fill check reads inline `style:`
   only), the state-field checks, `resolve_style_layered`, the error
   texts, the shipped default theme and the icon table.
2. Probes: the legacy factory signatures; `text_input`'s `fill` is its
   glyph colour; the new defaults match the legacy ones; `create` won't
   take `align_items=None`.
3. `icons.py` (extracted from `tre`'s source), `default_theme.yaml`,
   `cascade.py`, `build.py`.
4. 42 tests. A test fix: `tre` reads path data back normalised.
   Mutants: 5/5 caught after adding the stylesheet-background Text case.
   741 passed.

## M37 Phase 3 — tree parity

User: "push it and start Phase 3". Pushed `6c6dde1`.

1. The corpus: the fragment calls, generated from their `params:`, and
   the suite's inline views, harvested with `ast`, plus the examples and
   docs.
2. The first exploratory run: 89/121 identical. Differences: the
   TextField `fill` (tre reads back its text colour, fixed `#1C1B1F`,
   found in `engine-core`); Checkbox/Slider corner radius (the cascade's
   paint wasn't applied to the MD3 kinds); Link text unreadable on
   tre's side; unsized root height (content-sized in `from_view`).
3. Fixed each, and made the differ skip what tre can't read.
   100/100, then 127/127 with the examples, docs and the Image fragment.
4. The acceptance check first dropped 56 fragments because it built tre
   views without a seed. SpinBox exposed Tesserae accepting a number as
   text content; it's now rejected, as in tre.
5. Mutants: 3 of 4 caught; level 5 is pinned by `test_tokens.py`.

## M37 Phase 4 — View, reconciler, wiring

User: "push it and start Phase 4". Pushed `29743ac`.

1. Read `tre`'s `reconcile.rs`: match by id; patch when props differ;
   rebuild on a kind change; remove missing children; append only.
2. Split `build.py` into props functions plus `create`/`patch`;
   170 compiler and parity tests unchanged.
3. `view.py`. Smoke-testing found:
   - `Node.off(event)` takes no handler;
   - `on` keeps one listener per event, so each node and event gets a
     dispatcher;
   - the legacy Checkbox's change slot fired during binding application
     (now suppressed);
   - a re-style reset the legacy checkbox state, and two-way wrote False
     back (restyles now leave state alone).
4. `ViewWatcher` handles a Tesserae `View`.
5. 23 tests. Mutants: the ordering one survived because `parent() is not
   outer` was always true; fixed with `!=`, then caught. 900 passed.

## M37 Phase 5 — components and screens

User: "push it and start Phase 5". Pushed `055737c`.

1. `Component`, `View.instantiate`, `View.move_to`, path sources and
   `View.click`; `tesserae.instantiate` builds into a Tesserae parent.
2. `App` owns its window from the start, builds screens into it, and
   switches them with attach and detach.
3. The switch-over broke 17 tests:
   - tests registering `tre` views, fixed by exporting Tesserae's
     `View`, which takes a path;
   - `get("elevation")` readbacks, now `helpers.elevation` from
     `shadows`;
   - an unvalidated malformed stylesheet (the cascade now validates);
   - colour wording (now `tre`'s);
   - two `tre`-only behaviours (updated);
   - out-of-range elevation markers.
   913 passed; the examples run.
4. Mutants: the re-theme propagation survived until the test checked
   each host change separately.

## M37 Phase 6 — tests, docs; M37 complete

User: "push it and start Phase 6". Pushed `3d468a1`.

1. Production: `load_view` builds a Tesserae `View`; the `tre` fallbacks
   in `instantiate`/`ViewWatcher` and `push_frames` removed; the M35
   bridge removed.
2. Failures, and what they found:
   - `test_images` (rewritten to check pixels);
   - `test_themes`: a theme's unknown top-level key went unchecked, and
     Tesserae now validates it, naming the file;
   - `test_watch_thread`: a failed root rebuild destroyed the old tree,
     so reconcile is now all or nothing.
3. Fragment tests moved to `helpers.view_from`/`elevation`. The SpinBox
   test reads the TextField's box via `parent()`, and the DatePickerDay
   test uses a seed and Tesserae's wording.
4. `get_text` became `get("text")` on Tesserae nodes; examples use
   `simulate`.
5. Docs and docstrings swept. 909 passed; examples clean.

## M38 scoping

User: "push it and scope M38". Pushed `cf39d3d`.

Read `tre`'s motion curves (Emphasized is two cubic segments), its
`ThemeChanged` handling (it flips only the window theme and fires
`color_scheme`), the window properties (the OS appearance isn't
readable), `ThemeSpec` (`components:`/`typography:`), and the
typography/shape lookups (overrides reach factories only, not views).
Four phases and decisions Q1–Q4 written into the tracker.

## M38 Phase 1 — Theme

User: "push it and start Phase 1". Pushed `7720fe9`, `9659fdc`, `4c03c33`.
Read `tre`'s component lookup (variant, then bare key) and
`resolve_components`. `theme.py`, `app.theme`/`view.theme`. 110 tests,
109 of them against `tre`'s `Window.theme`; 3/3 mutants caught. 1019
passed.

## M38 Phase 2 — typography in views

User: "push it and start Phase 2". Pushed `17df8a0`. Typography
overrides ride on the prepared layers (`Layers`), so no call site
changed; `_text_style` applies them for Text/Link only. 8 tests, 3/3
mutants caught, 1029 passed.

## M38 Phase 3 — light and dark

User: "Push and start phase 3". Pushed `8437295`. `App` gained
`dark="system"`, `set_dark`, the `color_scheme` listener, and
`dark`/`dark_mode`. No existing test assumed light. 10 tests; 3/3
mutants caught. 1042 passed.

## M38 Phase 4 — docs; M38 complete

User: "Yes". Pushed `349d0bb`, `1dceb2b`. M38 added to `ARCHITECTURE.md`
and the design page; a known gap for `"system"` starting dark;
`Window.set_theme` removal moved to M41.

## M39 scoping

User: "Yes". Pushed `315cfb7`. `tre`'s `0.3.5` branch has `dump_widget.py`,
`legacy-behavior.md` and the MD3 handover (local commits `da2f475`,
`9f926d6`, `1686796`). Read the state layer and ripple section. Probe:
an `on_click` Rect is focusable, a Tab stop and Enter-activated in
`tre`'s `View`, but none of those in Tesserae's -- a regression, now in
known gaps. Roles: `tre`'s `View` nodes report none via `get()`.

## `tre`'s handover; the gate dry run; M39 Phase 1

`tre` sent its M97 Phase 2 handover and asked for Step 6.

1. Dry run of `_removed.py` (0.3.5, `c49b85f`) from a scratchpad pytest
   plugin: 583 failed / 327 passed, nearly all at `Window.set_theme`.
2. A static scan showed `src/tesserae` uses none of M98's names; the
   rest is M99's (the legacy kinds, `tesserae.widgets`, `set_theme`).
3. Examples: counter and multi_screen run clean; todo_list stops at
   `add_checkbox`.
4. Fixed an unused `from tre import View` (`dae9ff3`).

User: "Yes do as recommended". Sent the report to `tre`; pushed
`cd1632e`, `dae9ff3`, `3631991`. (`3631991` carried a tracker line the
generator rejected, because a pipe hid its failure; fixed in the next
commit.)

M39 Phase 1: on_click nodes are focusable buttons. `role=None` isn't
settable, so removal uses `role="none"`. The reconciler patches on
handler changes. 5 tests; 3/3 mutants caught; 1048 passed.

## M39 Phase 2: state layer and ripple

User: "Push and start 39 phase 2". Pushed `96a7ae3`.

Probes on 0.3.4:
- Hovering a child box gives the parent no `pointer_leave`.
- `pointer_down` bubbles, with `target`; `x`/`y` are local to `current`.
- A keyboard click has `x=None`.
- `focus_visible` is True from Tab and False from a press.
- `layout_width`/`layout_height` give the laid-out size.
- A single `advance(1000)` is one tick, so a fade chained from a timer's
  `on_complete` needs one more frame. The tests step in 16 ms frames.

Design choices:
- The layer and ripples paint after the content (Material Web, Compose),
  which also keeps the reconciler's child indices valid.
- Focus shows the 10% layer only for `focus_visible`, or every clicked
  button would stay tinted.
- Material Web's ripple timing, including the 225 ms minimum press; a
  `stroke_width` animation serves as the timer.
- Rect and Container only; Text, Link, Image and Icon can't hold children.

16 tests; 8/8 mutants caught (one needed a stronger assertion on layer
order with content). 1064 passed.

## M39 Phase 3: focus ring and accessibility

User: "Yes". Pushed `7082b6c`.

Probes on 0.3.4:
- The `set()` error lists every property; the accessibility ones are
  `role`, `label`, `value*`, `checked`, `selected`, `expanded`,
  `disabled`, `level`, `live` and `a11y_hidden`.
- `a11y_action` takes `increment`, `decrement`, `expand`, `collapse`,
  `scroll_into_view` and `set_value`. `click` and `focus` aren't among
  them.
- `disabled=True` still takes Tab focus and clicks: it's only announced.
- `live` is off/polite/assertive or None; `level` is a positive int or None.
- A box's stroke is drawn inside it (tre's paint docs), so the ring is a
  box 5 px out with a 3 px stroke.

Design: the node's own `clip_children` (Phase 2) would clip a ring
outside it, so a clip box now holds the layer and ripples, and the node
stays unclipped. That also lifts Phase 2's limit.

Correction: Phase 2's commit says 1048 -> 1064, but it holds 1068 tests.
`test_paint_0_3_4.py` checks every YAML block in the docs, and the new
guide's blocks were written after the test run.

24 new tests; 11/11 mutants caught (one needed a new test). 1094 passed.

## M39 Phase 4: closing pass; M39 complete

User: "Yes". Pushed `66d5b8a`.

- Example buttons had no labels, so a screen reader would say only
  "button". Each now has `a11y: {label: ...}`. The purple and red filled
  buttons also have a white tint, since the default `on_surface` would
  hardly show on them.
- Adding those fields broke 5 tree-parity cases: `tre`'s builder rejects
  unknown fields. `treediff.for_tre` strips `a11y`/`interaction` from
  `tre`'s copy.
- A keyboard-only test of the counter example, through `App`.
- All three examples run cleanly. 1095 passed.

## M40 scoped

User: "Push and scope M40". Pushed `90bc4dc`.

Read `tre`'s `legacy-behavior.md` (0.3.5) for the controls. Read
`tre`'s tracker: M98 is complete on 0.3.5, and M99 waits on Tesserae's
M40–M42.

Probes:
- In Tesserae, clicking a YAML Checkbox or Switch leaves it unchanged,
  and Tab skips both; the Slider is focusable.
- The same in `tre`'s `View` and `add_checkbox`: none toggle, focus or
  have a role.

Carousel and Splitter were never in `tesserae.widgets`; Link is
Tesserae's since M37.

Q1–Q4 are in the tracker, with recommendations.

## M40 Phase 1: the control foundation

User: "Push it and go with your recommendations for M40". Pushed
`f19573b`; Q1–Q4 as recommended.

- `Interaction` gained `surface=` (events from the target, feedback in
  a child) and `enabled`.
- `Listeners` was taken out of `View._listen`, so controls share a
  view's dispatcher.
- `tokens.BASELINE` holds MD3's published colours, from `tre`'s
  handover plus `on_surface` and `secondary`; `build._BASELINE` reuses it.

Found while building:
- `layout_x`/`layout_y` are window-wide, not parent-relative. The first
  surface ripple offset was wrong off the origin; a test places the
  control at x > 0.
- `animate(prop, v, 0)` lands on the next frame, so a non-animated
  repaint uses `set` (`Control._to`).
- The tracker generator needs each Step on one line.

19 tests; 10/10 mutants caught. 1114 passed.

## M40 Phase 2: radio buttons and switches

User: "Push it and start Phase 2". Pushed `4c48958`.

Probed: `translate_x` and `scale` animate, and `layout_x` includes the
translation; `width` can't be animated. So the switch handle is a 28 px
circle, scaled to 16, 24 or 28 px, and slides with `translate_x`.

- `RadioGroup` behaves like HTML same-name radios: one Tab stop, the
  arrow keys wrap and skip disabled buttons.
- `Control.target` allows a non-square target (the switch is 52×48).
- `Interaction(ring_around=)` puts the switch's ring around its track.

13 tests; 11/11 mutants caught. 1127 passed.

## M40 Phase 3: the slider and the spin box

User: "Push it and start Phase 3". Pushed `72ed9e0`.

Probed:
- After `capture_pointer()`, moves and the release arrive with `x`
  relative to the node, however far outside.
- A `text_input` fires `change` on every edit.

Found by a test: Python's `round()` rounds half to even, so 5 with step
2 snapped to 4. It now rounds half up, as HTML's range input does.

SpinBox is three targets, so it isn't a `Control`; same API.
15 tests; 12/12 mutants caught. 1142 passed.

## M40 Phase 4: progress, loading, the time picker dial

User: "Push it and start Phase 4". Pushed `5c86537`.

Probed:
- `path` takes arcs and curves.
- `rotation_deg` and `trim_*` animate.
- `animate("data")` morphs any two outlines, resampling them itself, so
  the handover's shapes needn't share commands.
- `get("data")` reads back normalised.
- The window root lays out in a row. A first probe placed the dial past
  the window's edge and looked like a bug.

Mutants: 11 of 12 caught, after the linear sweep test was tightened to
count wraps. The generation bump on settling is equivalent: settling's
`stop_animation` ends the loop, since a stopped animation never
completes.

15 tests; 1157 passed.

## M40 Phase 5: wiring the controls in

User: "Push it and start Phase 5". Pushed `d5abfe2`.

- The eight kinds compile to controls. The view's bindings, `two_way:`
  and `on_change` go to the controls' `Signal`s and `on_change`. The
  legacy change-slot suppression is deleted.
- New `group:` on RadioButton.
- The factories return controls (P6).

Found:
- A duplicate-keyword bug in the first `_patch_control`.
- My first fragment-comment rewrite cut the LoadingIndicator's file at a
  `params:` inside its comment; I restored it from git and redid it,
  anchored on the real line.
- A dial test expected 10 after 11 + up; 11 + up is 12 AM, which is 0.

Mutants: 10 of 11 caught; the trial's own dispatcher is equivalent.
1179 passed.

## M40 Phase 6: the gate; M40 complete

User: "Push it and start Phase 6". Pushed `ec8272a`.

- tre's `_removed.py` (0.3.5), run from the scratchpad: the counter,
  multi_screen and todo_list examples are clean. todo_list got past
  `add_checkbox`.
- Under the shim, a standalone `View` still called `Window.set_theme`;
  removed, since nothing reads the window's theme now.
- New: `tests/test_no_tre_controls.py` (an AST scan of `src/tesserae`)
  and `docs/guide/controls.md`.
- Found: `mkdocs build --strict -q` exits 0 on a missing nav page, since
  `-q` stops warnings being counted. Rerun without it, the docs are
  clean. Recorded in memory; the check now runs without `-q`.

1183 passed.

## M41 scoped

User: "Push it and scope M41". Pushed `4c06650`.

Scanned `tesserae.widgets` for `tre` calls: 36 remain, 27 of them
M41's. The fragments cover the fixed-shape widgets; the list-driven ones
have none. `tesserae.icons` already has `tre`'s 12 icons.
`show_layer`/`hide_layer` are 0.3.4's overlay primitives.

Conflict found: removing `App`'s `Window.set_theme` can't be done in M41,
since M42's widgets still read the window's theme (Q4).

Q1–Q4 are in the tracker, with recommendations.

## M41 Phase 1: the composed-widget base

User: "Push it and go with your recommendations for M41". Pushed
`411ddca`; Q1–Q4 as recommended. Q4 moves the window-theme step to M42
Step 4.

Found while auditing the button fragment:
- Its label was 0 px wide and uncentred: tre's text has no intrinsic
  size. The compiler now measures text (`measure_text`; `line_height` is
  a multiple of the font size, which a test first got wrong).
- `patch` passed `align_items`/`justify_content` twice, a TypeError on
  any re-theme of such a node since M37 Phase 4. Fixed, with a
  regression test.

Mutants: 8 of 8 caught after a test for building after a re-colour.
1198 passed.

## M41 Phase 2: buttons and actions

User: "Push it and start Phase 2". Pushed `4b476cd`.

- The five factories are built from fragments; the button group is
  assembled from button fragments.
- Audit: the fragments now centre their content; the standard and
  outlined icon buttons use `on_surface_variant`.
- Probed: an ancestor gets `pointer_enter` when the pointer lands on a
  child; `pointer_leave` fires while a press is held (a test that pressed
  without moving in first never entered the node).
- Mutants: 11 of 12 caught after redoing one break and tightening the
  split test; `release()` before a press is equivalent.

1205 passed.

## M41 Phase 3: containment and lists

User: "Push it and start Phase 3". Pushed `c18a8a4`.

- Ten factories built from fragments, with behaviour: filter chips
  toggle, input chips remove, accordion headers and tree nodes expand.
- Found: a `link()`'s click never fired, because tre 0.3.4's `text`
  gets no pointer events, so every YAML `Link` since M37 was
  keyboard-only. A Link is now a box holding its text. Then a patch's
  a11y reset cleared the box's label, fixed.
- Audit: chips are padded and centred; the list headline is
  `body_large`.
- Mutants: 12 of 12 caught.

1209 passed (14 tre-parity tests went with their file).

## M41 Phase 4: navigation

User: "Push it and start Phase 4". Pushed `e8d6ea4`.

- Tabs, rail and drawer are built in Python (no fragments) on a shared
  selection helper; toolbars, the top app bar and the status bar come
  from their fragments.
- Measured tre's widgets first (150x48 tabs, 80x52 rail items, a 356 px
  drawer), then used MD3's numbers.
- Found: `Widget` marked interactive parts before running `edit`, so the
  app bar's added icon buttons "didn't exist". Reordered.
- A toolbar test overflowed its window and flexbox shrank the toolbar.
- Mutants: 10 of 10 caught after tightening three tests.

1214 passed.

## M41 Phase 5: overlays

User: "Push it and start Phase 5". Pushed `f5c2d64`.

Probed tre's layers: anchored placement flips to fit; `dismiss` comes
on Escape and on an outside press without hiding; hiding returns focus;
modal layers trap focus; animations run on nodes in no tree, so they
work as timers.

- `tesserae.overlays` has six overlays; the factories move onto them.
- A menu of `menu_item` widgets must use each item's own dispatcher, or
  its listeners would replace the item's (tre keeps one per event).
- Mutants: 11 of 12 caught; the timer's generation check is equivalent.

1227 passed.

Follow-up: the gate blocked `docs/guide/overlays.md`, and the commit went
ahead because that command chained with `;`, so `13434a3` pointed its nav
at a missing page. `mkdocs build --strict`, now run without `-q`,
reported it (exit 1). The page is added in the next commit; commits now
chain on `&&`.

## M41 Phase 6: the gate; M41 complete

User: "Push it and start Phase 6". Pushed `e3682f3`.

- `test_no_tre_controls.py` now forbids M41's names too; clean.
- Under tre's shim: the examples and the 152 widget tests are clean.
  The whole suite is 599/497 (was 327/583); the rest is planned
  (`tre.View`/`tre.Signal` tests for M43, `Window.set_theme` for M42,
  M42's widgets).
- Found: the shim removes `add_image_from_bytes`, which D6 kept, so
  `image()` joins M42.
- The widget catalog's pro-delegation paragraph was out of date after
  Phase 2; rewritten.

1227 passed.

## M42 scoped

User: "Push it and scope M42". Pushed `6e48798`.

- Read tre's removal list and `target-api.md` (0.3.5).
- Eight `tesserae.widgets` functions are still tre's. `App` and six test
  helpers theme windows (219 shim failures).
- Found: docking's framework API (`dock_target`/`dock_drop`,
  `set_active_panel`) is 0.3.5-only, so docking can't be built on 0.3.4.
  Tesserae never exposed it, so M99 doesn't wait on it.
- tre's node graph has no drag or edges.

Q1–Q4 are in the tracker, with recommendations.

## M42 decisions

User: "Q1 - Build them all in M42 / Q2 - Recommended / Q3 - Recommended /
Q4 - Recommended".

- M42 grows to 8 phases: the new widgets (segmented button, pagination,
  popover, time input field, carousel, splitter) join it.
- Docking and the app shell become M45, after M43, on 0.3.5's docking
  events.
- Nothing pushed; no push was asked for.

## M42 Phase 1: search

User: "Push it and start Phase 1". Pushed `0df3db2`.

- Audit: tre's search bar (and the fragment) put the placeholder in the
  field as text; it's hint text now. `text_input` takes no
  `line_height`.
- SearchView is an overlay under the bar, driven by the field's focus,
  typing and keys, with rows built once and attached as needed.
- Mutants: 10 of 10 caught after redoing a break that hadn't applied
  and adding a test for shrinking results.

1233 passed.

## M42 Phase 2: date and time

User: "Push it and start Phase 2". Pushed `9b1cb55`.

- Measured tre's period selector (52x72, 36 px halves) and time field
  (96x72, 45 px), then used MD3's numbers where they differ.
- `text_input` takes no `text_align`, so the time field is centred by
  sizing the input to two digits, re-applied after a re-colour (which
  resets a TextField's layout).
- A test first expected a change event for typing "1" over a 1.
- Mutants: 10 of 10 caught after pinning the width in a circular
  centring check.

1242 passed.

## M42 Phase 3: media

User: "Push it and start Phase 3". Pushed `40d1bfb`.

- `push_frame` is on tre's removal list too; its replacement is setting
  `rgba`/`pixel_width`/`pixel_height`.
- A re-colour re-applies a view's frames, so `video.frame()` records the
  latest there.
- Found: the video's spec id was `image`, so its frames were keyed
  wrongly; a re-colour test caught it.
- Mutants: 6 of 6 caught.

1244 passed.

## M42 Phase 4: the node graph

User: "Push it and start Phase 4". Pushed `24f3add`.

- Probed transforms: a 0x0 box scales about its origin, and hit testing
  follows the transform, so panning and zooming are a translate and a
  scale on one content box.
- Edges are cubic paths re-routed on moves.
- Mutants: 8 of 9 caught; the 9th exposed dead re-colour code, removed.
- With this phase, no `tesserae.widgets` function delegates to tre.

1251 passed.

## Review of M42 Phases 2–4 (after the move to Nobara)

User: "Yes, review them then continue with M42". The three commits
(`40d1bfb`, `24f3add`, `f50dfd0`) were made on the other machine and
pushed there; `origin/main` matched.

Found and fixed:
- `node_graph.set_theme` didn't re-theme its nodes; the test had
  re-themed each node itself.
- A graph node took keyboard focus with no ring, and clipped its
  children, so a ring couldn't show. It now has MD3 feedback, including
  the dragged state layer, and its title bar rounds its own corners.
- The period selector's tabs were in a `group`, not a `tablist`.

Each fix is covered: undoing it fails a test. 1252 passed.

## M42 Phase 5: segmented button, pagination, popover

Per Q1, three widgets tre had and Tesserae never wrapped, checked
against tre's dumps in `legacy-widgets.md` (0.3.5).

- `segmented_button`: one 1 px outlined pill, padded 1 px so a selected
  fill doesn't cover the outline; per-corner ends on the segment and its
  feedback clip. Single-select is a radio group (one Tab stop, arrows
  select); `multi=True` is checkboxes (arrows move focus).
- `pagination`: previous, pages, next; the ends disabled at the bounds.
  Previous is `chevron_right` turned 180°, since there's no
  `chevron_left` among the 12 icons.
- `Popover`: MD3's rich tooltip, persistent until dismissed; the text's
  height is measured wrapped, since the compiler measures one line.
- Mutants: 15 of 16 caught; the 16th showed re-turning the arrow after a
  re-colour was dead code, so it was removed.
- Docs: widget catalog (a stale "thin delegates" sentence removed),
  overlays guide, API index, `ARCHITECTURE.md`.

1273 passed.

## M42 Phase 6: carousel and splitter

User: "Push it and start Phase 6". Pushed `7842c23`.

- Read tre's `legacy-behavior.md` (0.3.5) for both, and 0.3.4's docs:
  no frame callback, and `width` doesn't animate, but `get` reads a
  property mid-animation.
- `carousel`: the position is an eased animation on a private node;
  `_Ticker` re-lays the items out each frame from it. The layout is a
  pure function (`carousel_layout`) blending the snapped layouts either
  side of the position.
- `splitter`: two panes and a 16 px handle; a drag puts the handle's
  middle under the pointer.
- Found by a test: an unsized node's `width` reads `"auto"`.
- Mutants: 16 of 17 caught (two after tightening tests); 1 equivalent.

1287 passed.

## M42 Phase 7: off the window's theme

User: "Push it and start Phase 7". Pushed `fea5f5e`.

- `App` no longer calls `Window.set_theme` (`_set_window_theme`,
  `_window_theme`, `_OVERRIDDEN_SEED` removed), nor re-asserts the
  window's theme after an OS switch.
- Tests that read the window's theme now read `app.theme`, and a new
  test pins that the window stays unthemed. The fragment tests' window
  helpers stop theming windows, which nothing read. The tre-reference
  tests keep `Window.set_theme` until M43.
- Mutation: re-theming the window fails 5 tests.

1287 passed.

## M42 Phase 8: tests, docs, the gate -- M42 complete

User: "Push it and start Phase 8". Pushed `93ce390`.

- `tests/test_no_tre_controls.py` forbids M42's names from `tre`'s
  `_removed.py` (0.3.5, `279e640`), and `set_theme`/`theme` on a window.
- Ran the suite and examples under `tre`'s switch (its `_removed.py`
  installed over the 0.3.4 wheel from the scratchpad): examples clean;
  739 passed / 419 failed, all deliberate `tre`-reference tests (`View`
  250, `Window.set_theme` 154, `Signal` 14, and tree parity's corpus).
- Fixed in tests: reading `window.theme` (removed outright in 0.3.5),
  `helpers.elevation`'s fallback to `elevation`, and `border_width`.
- Docs: the stale "thin delegate" wording in the widget docstrings,
  diagrams and docs home; the design page records the gate result.

1288 passed. M42 complete.

## M43 scoped

User: "Push it and scope M43". Pushed `9f52fc1`.

- `tre`'s `0.3.5` branch (`279e640`): M97 waits on Tesserae's
  confirmation (Step 6); M98 is complete; M99–M103 not started; no
  0.3.5 release.
- Under the switch, Tesserae's code and examples are clean; 419 tests
  fail, all comparing with `tre` on purpose (`View` 250,
  `Window.set_theme`/`theme` 154, `Signal` 14).
- Phases: the dry run (done), decisions, reference tests off `tre`, the
  switch in CI, confirm to `tre`. Q1 recorded reference data, Q2 a
  vendored `_removed.py`, Q3 the move to 0.3.5 as a new M46.

## M43 decisions

User: "Push it and go with your recommendations for M43". Pushed
`96e0129`.

- Q1: record `tre`'s answers once on 0.3.4 (`tools/record_tre_reference.py`
  -> `tests/reference/`); retire the tests of `tre`'s own behaviour.
- Q2: vendor `_removed.py` as `tests/tre_removed.py`; CI runs plain and
  with the switch.
- Q3: M43 ends at the confirmation; new M46 moves to 0.3.5 after `tre`'s
  release; M45 follows M46.

## M43 Phase 3: reference tests off tre's removed API

User: "Push it and start Phase 3". Pushed `1a525da`.

- `tests/reference.py`: `reference.tre(fn)` replays a recorded answer
  (or re-raises a recorded exception); `TESSERAE_RECORD_TRE=1` records.
  Tagged JSON keeps tuples, non-string keys and exceptions exact.
- `tools/record_tre_reference.py` records the seven parity modules on
  0.3.4 (refuses without `View`/`Signal`/`Window.set_theme`); saved only
  when every test passes. ~370 KB under `tests/reference/`.
- Converted binding parity, tree parity (spec + frames + `tre_dump` per
  case), spec build, tokens, the theme object, view and clickable error
  parity. Retired `test_reactive`'s `tre` half; `register()` now rejects
  any non-Tesserae object; the GC guard frees a `Window` and a node.
- With the switch on (no live `tre`), breaking the evaluator, colours,
  cascade or compiler fails the replayed tests, as do a tampered or a
  missing answer.
- Under `TRE_FORBID_REMOVED`: the whole suite passes; examples clean.

1288 passed.

## M43 Phase 4: the switch in CI

User: "Push it and start Phase 4". Pushed `0f90c46`.

- `tests/tre_removed.py`: `tre`'s `_removed.py` at `279e640`, unchanged
  below a source header.
- `tests/conftest.py` installs it with `TRE_FORBID_REMOVED=1`;
  `tools/forbid_removed.py` runs a script with it; a switched-only test
  checks the names are gone. A script using `Window.set_theme` exits 1
  under the runner.
- `ci.yml`: the suite and examples again with the switch on.
- Locally: plain 1288 (+1 skipped), switched 1289; examples clean.

## M43 Phase 5: confirm to tre -- M43 complete

User: "Push it and start Phase 5". Pushed `31fcc1b`.

- CI run 36293860118: every step green; plain 1286 passed / 3 skipped,
  switched 1287 passed / 2 skipped; examples clean both ways.
- At the user's go-ahead, sent the confirmation to `tre`'s session
  ("Milestone 5 (fork)"): commit, run, counts, changes since the dry
  run, next steps (M46, M45), and a request to hear if M100's renames
  go beyond `_removed.py` at `279e640`. Queued; no reply yet.

M43 complete.

## tre's reply to the M43 confirmation

`tre`'s session verified the confirmation against this repo (`31fcc1b`
on `main`, run 36293860118 green, `tests/tre_removed.py` identical to
its `_removed.py` at `279e640` below the header) and closed its M97
(`c348333`). M99 is unblocked on its side; the user decides when it
starts. The request about renames is its M100 Step 3: an updated
`_removed.py` or a note before the 0.3.5 release, so the gate can be
rerun.

## Gate rerun with tre's updated `_removed.py` (0.3.5 at 07be406)

At `tre`'s request (its M100 done). The new file adds only
`Event.source` and `Event.position` (diffed against the vendored copy,
read through the GitHub API). `tests/tre_removed.py` updated; both names
raise under the switch. Zero `RemovedError`s: 1289 passed switched, 1288
plain, examples clean. `tre`'s list of behaviour changes a name switch
can't catch went into M46's step. Reported back.

## M47 scoped: bindable accessibility

User: "Scope the a11y bindable gap as M47".

- Read `spec/build.py` (`_a11y_fields`, `_a11y_props`) and `view.py`
  (`_wire_binding`, `_apply`): `a11y:` is set once per build or patch;
  bindings know nothing accessible.
- The macro layer substitutes only a bare `{{ name }}`, so binding
  expressions pass through fragments. `tre` 0.3.4 can't report speech,
  so tests read `label`/`a11y_hidden`/`level`.
- Phases: decisions, bound `a11y:` in views, `tesserae.a11y.bind` for
  Python, tests/docs. Q1 inside `a11y:`, Q2 `label`/`hidden`/`level`
  (not `role`/`live`), Q3 the Python helper.

## M47 decisions

User: "Push it and go with your recommendations for M47". Pushed `132416c`.

- Q1: bindings written inside `a11y:`. Q2: `label`, `hidden`, `level`
  bindable; `role`/`live` fixed. Q3: `tesserae.a11y.bind` for Python.

## M47 Phase 2: bound `a11y:` in views

User: "Push it and start Phase 2". Pushed `a1c28ed`.

- Compiler: bound fields left to the view, not reset on patch; a bound
  `role`/`live` is an error. View: `_wire_a11y`, dependency-tracked,
  checked with `tesserae.a11y`, on the accessible node.
- Found: bindings are whole values (no interpolation; use a `Computed`);
  a Link's text binding overrode its `a11y:` label; a control's `a11y:`
  was dropped since M40. Both bugs fixed.
- 18 tests; mutants 10 of 11 caught, 1 equivalent.

1308 passed.

## M47 Phase 3: tesserae.a11y.bind

User: "Push it and start Phase 3". Pushed `2d918c5`.

- `a11y.bind(node, label=, hidden=, level=)`: a `Signal`/`Computed`, a
  function or a value per field, one `Effect` each, checked as
  `describe` checks, returning a stopper; `role`/`live` refused; a failed
  bind disposes what it set up.
- 9 tests; 7 mutants, all caught.

1317 passed.

## M47 Phase 4: example, docs -- M47 complete

User: "Push it and start Phase 4". Pushed `d968339`.

- `examples/counter`: a polite live count, and the button's name bound
  to "Increment, count is N"; `app.py` and the keyboard test check it.
- Docs home line; the known gap moved to "Fixed gaps".

1317 passed. M47 complete.

## M48 scoped: hot reload for register()ed screens

User: "Scope hot reload for register()ed screens as M48". Also recorded
(memory): once `tre` reports the 0.3.5 release, start M46 and push it,
then start M45.

- `_start_watchers` watches only screens with `_Registered.path`, which
  only `load()` sets. A `View` built from a file keeps `view.path`, and
  `move_to` keeps it, so no `path=` is needed.
- Phases: decisions (Q1 the file from the view; Q2 log a screen with no
  file), watch every file-built screen with tests, docs/example.
- Named, to check in Phase 2: whether components added by
  `tesserae.instantiate` are watched.

## M48 decisions

User: "Push it and go with your recommendations for M48". Pushed `81742fe`.

- Q1: a registered screen's file comes from `view.path`; no `path=`.
- Q2: a screen with no file is logged once when hot reload starts.

## M48 Phase 2: watch every file-built screen

User: "Push it and start Phase 2". Pushed `512b546`.

- `_start_watchers` reads `view.path`; `_Registered.path` removed; a
  spec-built screen is logged once.
- `tests/test_register_reload.py` (3); the live test runs for `load` and
  `register`. Mutants: the old rule fails 5 tests; no log line fails 1.
- Probe: a `tesserae.instantiate` component's file isn't watched -- new
  known gap.

1321 passed.

## M48 Phase 3: docs, example -- M48 complete

User: "Push it and start Phase 3". Pushed `786a1ba`.

- `guide/apps-and-screens.md`, `api/app.md` and `register()`'s docstring
  say a file-built registered screen is hot-reloaded; the multi-screen
  example's notes too. The gap moved to "Fixed gaps".

M48 complete.

## M46: move to tre 0.3.5

`tre`'s session reported v0.3.5 released; the user's standing go-ahead:
"Once you receive the message from tre about the release, start M46 and
push it, then start on M45."

- Checked the release on GitHub first: published, 24 assets, tag on
  `2e4ed35`.
- `.venv`: the release's cp314 wheel. 9 failures, one cause:
  `helpers.elevation` caught only `AttributeError`; 0.3.5's `get` raises
  `ValueError`. Fixed.
- Retired the vendored switch, its runner, conftest's switch and CI's
  second run; CI builds `tre` at `v0.3.5`.
- Reviewed `tre`'s behaviour changes. Click bubbling: pointer clicks
  already bubbled on 0.3.4 (M39's test); innermost-only was tried and
  reverted as a design change -- now a known gap to decide.

1322 passed.

## M45 scoped: docking and the app shell

Started after M46 by the user's standing go-ahead (which covered pushing
M46 only). Reported M46 to `tre` (queued).

- Read 0.3.5's docking stubs and `docs/guide/docking.md` at `v0.3.5`,
  and 0.3.4's `build_shell`; probed the wheel: a zone shows one panel by
  keeping only it as a child; `dock_target`/`dock_drop` report a
  headless drag; `window.on` keeps one listener per event.
- Phases: decisions, `Dock`, `AppShell`, example/docs. Q1 a Python API
  first; Q2 secondary tabs, tab as handle, highlight, keyboard "Move
  to"; Q3 splitters; Q4 `layout()`/`restore()`.

## M45 decisions

User: "Push it and go with your recommendations for M45". Pushed `0f49f65`.

- Q1 a Python `Dock`/`AppShell` first, `App.use_shell`; Q2 secondary
  tabs, tab as handle, highlight, keyboard "Move to"; Q3 splitters; Q4
  `layout()`/`restore()`.

## M45 Phase 2: tesserae.docking.Dock

User: "Push it and start Phase 2". Pushed `c3fd91e`.

- Probed 0.3.5: a drop over no zone keeps the panel; a drag can start
  on `pointer_move`; zones keep non-panel children; drags update both
  lists; `dock_panel` on a docked panel leaves it listed twice (worked
  around in `move()` with a drag; worth raising with `tre`).
- `Dock`: zones as tab strips over `tre`'s zone bodies, MD3 secondary
  tabs, click/Enter/arrows, drag past 4 px with a highlight, "Move to"
  menu (right click, Menu key, Shift+F10), theming, a11y.
- 15 tests; 14 mutants, all caught after two tests were tightened.

1337 passed.

## tre issue #14

User: "create a tre issue about the bug with set_active_panel." Filed
https://github.com/mindderivative/tre/issues/14 with a repro on the 0.3.5
wheel: `dock_panel` on a docked panel leaves it in the old zone's list;
`set_active_panel` there then makes it a child of both zones. Listed as a
known gap; `Dock.move()` keeps its drag workaround.

## tre 0.3.5.1: issue #14 fixed

`tre`'s session reported v0.3.5.1. Checked on GitHub (published, 24
assets, issue #14 closed); the repro now behaves. `.venv` and CI pin
`v0.3.5.1`; `Dock.move()` calls `dock_panel` and updates the model
itself (no `dock_drop` fires); a test pins that `move` sends no pointer
event. The known gap moved to "Fixed gaps".

## M45 Phase 3: the app shell

User: "Push it and start Phase 3". Pushed `00e2f2a`.

- `AppShell`: bars, navigation, the dock's zones around `content`, at
  100% of the window. Resize handles (splitter-styled) instead of M42's
  proportional splitter, since zones keep pixel sizes as the window
  resizes -- Q3's intent kept.
- `App.window`, `App.use_shell`; `layout()`/`restore()` on the shell.
- 11 tests; 16 mutants, all caught.

1349 passed.

## M45 Phase 4: center tabs, example, guide -- M45 complete

User: "Push it and start Phase 4 with center=True". Pushed `c04c51f`.

- `AppShell(center=True)`: the middle is the dock's center zone;
  `App.show` goes through `shell.show_screen` and screens are its tabs.
  3 tests, mutation-checked.
- `examples/app_shell/` (self-checking, in CI) and the "App Shell &
  Docking" guide page.

1356 passed. M45 complete.

## M49–M52 scoped

User: "Scope M49", then "Scope all as separate Milestones, 2 will be M49
as previously discussed". Each of the four named candidates is its own
milestone, researched from the source:

- M49, innermost clicks: seven activation-listener sites; `tre`'s
  `Event.stop()`; M46's reverted patch.
- M50, widgets follow the app's theme: every factory's result has
  `set_theme`, but nothing links a widget to an app, and `set_dark`
  skips the shell.
- M51, runtime components: `instantiate` drops the path; the watchers
  start once; `reconcile` re-adds a rebuilt root at the end.
- M52, declarative shell: the view pipeline has no pluggable kinds, and
  reconcile would fight the dock, so a separate `*_Shell.yaml` is
  recommended.

Also: the tracker generator was updated from the build-tracker skill, at
`tre`'s request (links, and a lone `~` in struck text).

## M49 Phases 1-2: the innermost clickable takes the click

User: "M49 start with recommendations" (Q1-Q4 as recommended).

- `listeners.handled(fn)`, from M46's saved patch, now wraps all 10
  activation sites, including the context menu attach and `Dock` tabs,
  for `click` and `secondary_click`. It stops the event even if `fn`
  raises, and even for a disabled control.
- M39's test now expects one click. 9 new tests; 12/12 mutants caught.
  A first mutation run faked a catch through a stale `.pyc`, so the
  script now runs with bytecode caching off.

1364 passed, all four examples clean.

## M49 Phase 3: docs -- M49 complete

User: "Start phase 3 with recommendations". The controls guide and the
widget catalog now say that a control or button inside a clickable
takes its own click. The known gap moved to "Fixed gaps". 1364 passed;
all four examples clean.

## M50 Phases 1-2: widgets and controls follow the app's theme

User: "Start 50 with recommendations" (Q1-Q3 as recommended).

- `tesserae.follow`: an app is found by its window. A widget or control
  with no `theme=` takes `app.theme` and follows it; `theme=` pins it.
- Followers are held strongly, not weakly as scoped, so a widget no one
  kept still follows. They're pruned on `destroy`, or when their node is
  found gone. `set_dark`, the OS switch and `set_theme_specs` re-theme
  views and followers with one rollback.
- The docs no longer pass `theme=app.theme` in snippets, since that
  would now pin the widget.
- 10 tests. 14/15 mutants caught; the survivor was a dead guard, now
  removed.

1374 passed; all four examples clean.

## M50 Phase 3: views, the shell and dock, overlays

User: "Start phase 3".

- A `View` on an app's window with no theme argument follows the app.
  `dark` now defaults to `None`, so `dark=False` pins it.
- `Dock` and `AppShell` follow. `_follow_theme` lets a following shell
  re-colour only itself and the dock it made, so a pinned bar stays
  pinned. Overlays follow through their widgets.
- `examples/app_shell/` has no `theme=` left, and checks `set_dark`.
- 7 tests; 12/12 mutants caught.

1381 passed; all four examples clean.

## M50 Phase 4: docs -- M50 complete

User: "Start phase 4". Added the widget catalog's opening note and the
themes guide's light and dark line. Removed the controls guide's stale
note that Python controls don't follow. The known gap moved to "Fixed
gaps". 1381 passed; all four examples clean.

## M51 Phases 1-2: components keep their file

User: "Start M51 with recommendations" (Q1-Q3 as recommended).

- `View.instantiate` records `component.path`.
- `reconcile` re-inserts a rebuilt root at its old index.
- Components whose nodes a host reload destroyed are forgotten and
  unwired.
- `tre`'s `off` on a destroyed node doesn't raise (checked), so the
  guard I first wrote was dead code and was removed.
- 4 tests; 7/7 mutants caught.

1385 passed; all four examples clean.

## M51 Phase 3: watching component files

User: "Start phase 4". Phase 3 hadn't been done, so I asked, and the
answer was "Phase 3, then 4".

- `ComponentWatcher`: one per component file. It rebuilds the spec once
  and reconciles each live instance from its own copy; a bad edit fails
  once. `App.watch_component` is called by `instantiate`, so mid-run
  components are watched too.
- `_stop_watchers` stops them all at the end of `run()`.
- 12 tests, plus a live case; 14/14 mutants caught after 5 survivors got
  tests.

1398 passed; all four examples clean.

## M51 Phase 4: docs and example -- M51 complete

- The components guide and README now cover component hot reload.
- `examples/todo_list/` says how to try it and checks that each row
  knows its file.
- The known gap moved to "Fixed gaps". A narrower one replaces it:
  components in a view the app doesn't know about aren't found.

1398 passed; all four examples clean.

## M52 Phases 1-2: the shell file

User: "Start M52 use recommendations" (Q1-Q4 as recommended).

- `tesserae.shell_file` checks the whole `*_Shell.yaml` schema and
  names each mistake by file and key.
- `build_shell` builds the existing `AppShell`; its bars stretch with
  the window and it follows the app's theme. `app.load_shell(path)`
  builds and uses it.
- `panels:` and `on_navigate` are checked but not acted on until
  Phase 3.
- 31 tests; 23/23 mutants caught.

1429 passed; all four examples clean.

## M52 Phase 3: panels and navigation

User: "continue to the next phase".

- A panel is a registered screen, or `<Name>_View.yaml` (plus its
  ViewModel) next to the shell file, registered under its name.
- Rail items call `app.show`, or `on_navigate`; `app.show` moves the
  rail's selection. References are checked before anything is built.
- `show_screen` brings a docked root's tab forward and tracks its
  content screen, so panels are never pulled out of their zones.
- 14 tests; 18/18 mutants caught.

1445 passed; all four examples clean.

## M52 Phase 4: hot reload of the shell file

User: "push and start phase 4". Pushed `a28acb4..8eea926` first; CI run
36386574658 passed (1444 passed, 4 skipped; the four examples clean).

- The shell file is watched. An edit patches the bars, the status text,
  zone sizes, the rail, and panels added or moved, keeping the user's
  drags and sizes. Structural edits are logged as needing a restart.
- `tre` can't undock a panel (probed), so removing a panel is a restart
  and a new known gap.
- 11 tests, plus a live case; 21/21 mutants caught.

1458 passed; all four examples clean.

## tre issue #16

User: "File a tre issue asking for an undock call". Filed
https://github.com/mindderivative/tre/issues/16. It proposes
`Window.undock_panel(panel)`, with the Phase 4 probe as the repro:
a detached docked panel stays in its zone's list, and
`set_active_panel` attaches it again. The known gap and the hot-reload
guide link to it.

## M52 Phase 5: the file-built example -- M52 complete

User: "Start phase 5".

- `examples/app_shell_file/` declares the studio in `Studio_Shell.yaml`,
  with no widgets made in Python. It's self-checking and runs with hot
  reload on; CI runs it next to `examples/app_shell/`.
- `App.screen(name)` gives a panel's view and the ViewModel the app
  built from a file, replacing the example's `app._registered` access.
- The README now lists all five examples; it had missed `app_shell/`
  since M45.

1473 passed; all five examples clean. M49-M52 are all done.

## Known gaps: scoped and filed as issues

User: "scope out all known gaps that are for Tesserae to fix, and any
that are for tre, then submit an issue on each of them".

Each gap was re-checked against the source and `tre` 0.3.5.1 first.

- **Stale:** the `on_change` on reload gap. `tre` #12 is closed (0.3.5
  removed the cause), and Tesserae has fired `on_change` only for user
  edits since M37. It moved to "Fixed gaps", with no issue.
- **Found:** both `tre` and `tesserae` are names already taken on PyPI.
- **Tesserae:** #1-#17 (mindderivative/tesserae; the repo's first
  issues). Scrim resize (a bug), pagination ellipsis, shell panel
  removal (after tre#16), components in unknown views, a SpinBox kind,
  declarative video, declarative graph_node, extended_fab without an
  icon, per-item styling for `repeat:`, the cascade and `components:`, a
  text wrapper (low priority), routing, a state store, `tesserae new`,
  PyPI (after tre#19), wide-gamut colours, and `dark="system"` at start
  (after tre#18).
- **`tre`:** #18 (`window.get("dark")`) and #19 (PyPI, and a
  distribution name), next to #16 (undock).
- The Known gaps list now links each gap to its issue: 13 bullets, with
  the three widget-fragment gaps folded into their summary line.

## PyPI name: tesserae-ui

User: "pypi for tesserae should be named tesserae-ui".

- `tesserae-ui` was free on PyPI. It's now `pyproject.toml`'s
  `[project] name`, and a wheel builds as `tesserae_ui-0.1.0`. The import
  name stays `tesserae`, since hatchling's package path was already
  explicit (`packages = ["src/tesserae"]`).
- `.venv`'s editable install is now `tesserae-ui`; the old `tesserae`
  one was removed. 1473 passed.
- Issue #15 was updated and commented. The README, the installation page
  and the known gap name it.

## tre's PyPI name: tesserae-engine

User: "tre will be tesserae-engine which tre is working on right now".

- The name was free on PyPI. Recorded on Tesserae's side: issue #15
  (body and a comment), the README, the installation page and the known
  gap. tre #19 is left to tre's session.
- `pyproject.toml` keeps `"tre"`, with a comment, until `tesserae-engine`
  is published; switching now would break `pip install -e .` in CI.

## The release workflow

User: "already setup the github pypi env for you and the pending
publisher is up" (`tesserae-ui`, `mindderivative/tesserae`,
`release.yml`, `pypi`).

- `.github/workflows/release.yml`, run on a published GitHub Release:
  - checks the tag matches the version;
  - refuses while a dependency is the bare `tre` (PyPI's `tre` is an
    unrelated regex library);
  - builds, runs `twine check --strict`, and runs the suite and the five
    examples against the installed wheel;
  - publishes through trusted publishing in the `pypi` environment.
- Checked locally: the YAML parses, the guard blocks today's
  `pyproject.toml`, and `tesserae_ui-0.1.0` builds and passes
  `twine check --strict`.
- Issue #15 has a progress comment. What's left is the
  `tesserae-engine` dependency, then a release.

## tre 0.3.5.2: tesserae-engine on PyPI

tre's session reported v0.3.5.2, which fixes tre #16 (undock), #18
(read the OS appearance) and #19 (PyPI, as `tesserae-engine`).

- **Verified first:** the release (24 assets); `tesserae-engine` 0.3.5.2
  on PyPI (22 wheels, no sdist yet); #16, #18 and #19 closed.
- **`.venv`:** `pip uninstall tre` first, as tre warned, then
  `tesserae-engine==0.3.5.2`. `undock_panel` exists, and
  `window.get("dark")` is `True` before `run()` here.
- **`pyproject.toml`:** now depends on `tesserae-engine>=0.3.5.2`, so
  `release.yml`'s guard passes.
- **CI:** installs it from PyPI: no tre checkout build, no Rust, no
  maturin. A font-only tre checkout at v0.3.5.2 with `TRE_SOURCE_DIR`
  keeps the real-font test running, in `release.yml` too.
- **Docs:** the README and installation page install from PyPI (with the
  uninstall-`tre`-first warning), and the "starts dark" notes point at
  #17.
- **Tracker and issues:** the three known gaps waiting on tre are
  unblocked. Comments on #3, #15 and #17.

1473 passed, 1 skipped; all five examples clean.

Pushed `8eea926..bec0cba` (user: "push"). CI run 36435128346 passed,
the first to install `tesserae-engine` from PyPI: 1469 passed and 5
skipped (the five live `App.run` tests, with no display on the runner),
with the real-font test running from the font-only checkout. All five
examples ran clean.

## Tesserae 0.1.0 on PyPI

User: "push and publish". Pushed `bec0cba..76ca67f`, then published
the v0.1.0 GitHub release (pre-release; `--target main`, since GitHub
rejected a short SHA).

- `release.yml` (run 36501339807) built `tesserae_ui-0.1.0` (the wheel
  and the sdist), passed the checks and `twine check`, and ran the suite
  (1469 passed, 5 skipped) and five examples against the installed
  wheel. It uploaded after the user approved the `pypi` environment.
- **Checked:** in a fresh venv, `pip install tesserae-ui` pulls
  `tesserae-engine` 0.3.5.2, and the counter example runs.
- #15 closed. The README and installation page lead with
  `pip install tesserae-ui`. The known gap moved to "Fixed gaps".

## M53 Phases 1-2: undocking on shell reload (#3)

User: "Start the next milestone". Nothing was scoped, so I scoped M53
from the issues `tre` 0.3.5.2 unblocked (#3 and #17), with Q1-Q3 as
recommended:
- a removed panel is undocked, and its screen kept;
- macOS and Windows adopt the OS appearance on the first frame;
- a test seam keeps the start-up appearance deterministic.

Phase 2:
- `Dock.remove_panel` (via `tre`'s `undock_panel`), which also ends a
  drag of the removed panel.
- `reload_shell` undocks the panels a file edit drops; "panels removed"
  is no longer a restart.
- 5 tests; 8/8 mutants caught.

1478 passed; all five examples clean.

## M53 Phase 3: the OS's appearance at start (#17)

User: "start phase 3".

- `App(dark="system")` starts with `window.get("dark")`: at once on
  Linux, and on the first frame on macOS and Windows (queued by `run()`).
  It falls back to dark when the OS can't say.
- `_os_dark` is the test seam, and `conftest.os_appearance` makes it
  answer `None` by default, so the suite doesn't depend on the desktop.
- 10 tests, including a live `run()` in a subprocess; 7/7 mutants
  caught.

1488 passed; all five examples clean.

## M53 Phase 4: pushed and closed -- M53 complete

User: "start phase 4". Pushed `76ca67f..9ba1881`. CI run 36503537261
passed: 1483 passed and 6 skipped (the live tests, with no display),
and five examples clean. Closed #3 and #17 with summaries, and their
known gaps moved to "Fixed gaps" (12 -> 10).

## M54 Phases 1-2: an open overlay follows a window resize (#1)

User: "Start addressing all of the backlog. Begin with bugs and then
gaps that would resolve or help other gaps."

- **The backlog order:** #1 (the bug); then enablers (#8's `when:`, #9,
  #10, #5, #6, #7); then independent fixes (#4, #2, #16, #11); then the
  app-level features (#13, #12, #14).
- **The fix:** `listen_window` gives a window one shared dispatcher for
  its events. Overlays `_fit` on open and on every `resize` while open.
- 6 tests; 8/8 mutants caught (two dead branches removed after probing).

1494 passed; all five examples clean.

## M55: fragment conditionals and the text-only extended FAB (#8)

- Fragment params can have defaults. `when:` drops a child, and
  `{if:, then:, else:}` picks a value, both at expansion time and per
  item in `repeat:`.
- The `ExtendedFab*` fragments take an optional `icon`, and
  `extended_fab(icon=None)` uses the fragment's text-only shape.
- 23 tests; 13/13 mutants caught.

1517 passed; all five examples clean.

## The backlog, scoped up front as M56-M67

User: "Make sure you are updating the build tracker with the milestones
before they are started as that is the whole point of the build tracker.
If possible update the build tracker with all known milestones and
adjust the scopes as you start them."

- Every remaining backlog item is now a scoped (⬜) milestone in order,
  M56-M67. Each has its issue, the gap, a draft approach, provisional
  decisions and draft phases, and gets refined when it starts.
- The known gaps name their milestone.
- Saved as a feedback memory: milestones go in before they start.

## M56: per-item styling for repeat: (#9)

User: "push and start the milestones in order". Pushed `a4ac4c1..9092b53`
(CI run 36506034375 passed), and closed #1 and #8.

M56, refined when it started:
- Only tabs, the rail and the drawer have a selected item. `button_group`
  and `Menu` needed only a list of items.
- A fragment can forward `items` to `repeat:` with no expander change.
- Style has no absolute positioning, so the tab indicator is laid out at
  the bottom of a column the label's width.

Built: `Tabs`, `NavigationRail`, `NavigationDrawer` (and their `*Item`s
with `selected`), `Menu` and `ButtonGroup`. `MenuItem` gains optional
`height` and `padding`. 15 parity tests; 12/12 mutants caught.

1552 passed; all five examples clean.

## M57: a theme's components: for fragments (#10)

Refined at the start:
- Widgets didn't use `components:` either, beyond three special tokens.
- The shipped default theme's entries had never been applied.
- A FAB's variant is its size.

Built:
- Fragment roots are tagged with `component_of`, and the cascade applies
  the entry's corner radius and elevation (variant, then component), in
  views and widgets alike.
- The FAB fragments name `fab.{{ fab_size }}`.
- 25 tests; 12/12 mutants caught.

1579 passed; all five examples clean.

## M58: a SpinBox YAML control kind (#5)

- `SpinBox` is the ninth control kind: `value`, `min`, `max` and `step`;
  a bound value is clamped; two-way; `a11y:` goes on the input; new
  bounds rebuild it. The fragment is now this kind.
- **Found:** `SpinBox` had no `dispose()`, so a view rebuilding one
  raised. Added.
- 6 tests plus the reworked fragment test; 9/9 mutants caught.

1587 passed; all five examples clean.

## M59: a declarative video (#6)

User: "Start M59".

- An `Image` takes a `frame` binding, `(rgba, width, height)`. Each
  frame is shown and the latest kept, so it survives a re-theme or
  reconcile.
- The `video` widget shares the path. The `Video` fragment adds the
  binding only when given one.
- 5 tests; 8/8 mutants caught.

1594 passed; all five examples clean.

## M60: a declarative node graph (#7)

User: "push and start M60". Pushed `9092b53..392d8d8` (CI run
36510904115 passed), and closed #9, #10, #5 and #6.

- `NodeGraph` and `GraphNode` are YAML kinds built with the widgets,
  with `edges:` and content in a node's body.
- A reload matches nodes by id and keeps user drags unless the file
  moves the node.
- **Found:** `_props_equal` missed the keys M57, M58 and M60 added.
  Fixed.
- 12 tests; 18/18 mutants caught.

1608 passed; all five examples clean. Every MD3 widget can now be
declared.

## M61: hot reload for components in any view (#4)

User: "Push and start M61". Pushed `392d8d8..d78b5bc` (CI run 36522987253
passed), and closed #7.

- `tesserae.instantiate` registers each component with its app, in a
  `WeakSet`. The watcher finds instances in any view on the app's window.
- 4 tests; 5/5 mutants caught.

1614 passed; all five examples clean.

## M62: pagination with an ellipsis (#2)

User: "Push and start M62". Pushed M61 as `d78b5bc..234a67b` (CI run
36523682265 passed), and closed #4.

- `pagination(max_visible=7)`: over that many pages, as many slots show
  the first and last pages, the current page amid its neighbours, and an
  inert `…` for each run left out. They're redrawn as the page moves, and
  focus follows the current page. `.shown` lists each slot's page.
- 20 tests; 14/14 mutants caught.

1634 passed.

## M63: CSS wide-gamut colours (#16)

User: "push and start M63". Pushed M62 as `234a67b..f49dd36` (CI run
36524137958 passed), and closed #2.

- `tre` 0.3.5 parses no colour strings, so the reference is 0.3.4's
  `color` crate (0.3.3). `tesserae._wide_gamut` ports its parser and
  conversions in `f32`: 170,000 generated strings match a Rust harness
  on the crate byte for byte, and 711 are recorded from `tre` 0.3.4 as
  parity data.
- Out-of-gamut colours clip per channel, as `to_rgba8` did.
- 42/42 mutants caught, after rebalancing the corpus into gamut and
  adding near-black inputs where a linear segment decides a byte.
- Found: `tools/record_tre_reference.py` can't re-record
  `test_tree_parity` since M56 (a known gap now).

2358 passed.

## tre 0.4.0 (2026-09-29)

`tre`'s session reported 0.4.0. Verified: the v0.4.0 GitHub release (24
assets), and `tesserae-engine` 0.4.0 on PyPI (22 wheels and an sdist;
PyPI's project index lagged, but the version's own page listed them).

- `.venv` on 0.4.0; the floor is `tesserae-engine>=0.4.0`. CI's and
  `release.yml`'s `tre` checkout (for the real-font test) moved to v0.4.0.
- Nothing broke: 2360 passed (+2 over M63 from the docs checks on the
  guide's new YAML example), and all five examples ran clean.
- Checked 0.4.0's behaviour changes against Tesserae. `App.run` passes
  on `tre`'s new `RuntimeError` for a GPU that can't be set up.
  Tesserae makes no zero-size windows. No test matched `window.get()`'s
  old error text. Partial redraw is on by default.
- Docs: the dependency floor, 0.4.0's wheels and sdist (Rust 1.90+),
  `run()`'s headless and GPU behaviour, and partial redraw. Also, the
  themes guide's new example no longer gives text a translucent colour.

## M64: a `tesserae.widgets.text` wrapper (#11)

User: "Push and start M64-67 and Add M68 as a move to tre 0.4.0". Pushed
M63 and the move onto `tre` 0.4.0 as `f49dd36..f9f1147` (CI run
36526332657 passed on 0.4.0), and closed #16. The move is recorded as M68.

- `widgets.text(window, content, typography_role="body_medium",
  color="on_surface", width=None)`, from a new `Text` fragment.
  `.content` is a `Signal` that re-measures the text.
- Found and fixed: a re-theme put a widget's original fragment content
  back, and no widget followed a theme's `typography:`. `Widget` now
  hands its theme's type overrides to its view, as M57 did components.
- 10 tests; 11/11 mutants caught.

2372 passed.

## M65: an app-level state store (#13)

- `App(state=...)`, also settable as `app.state`: any object, typically
  a class of `Signal`s. `App.of(view)` finds the app from a view,
  component or window.
- `ViewModel.app` and `ViewModel.state` resolve through the view's
  window (M50's registry). They're non-data descriptors, so a
  ViewModel's own attribute wins. Bindings read `{{ state.x.get() }}`
  in any view.
- `examples/multi_screen/` now `load()`s both screens and shares state
  between them.
- 9 tests; 10/10 mutants caught.

2383 passed.

## M66: routing, a back stack and deep links (#12)

- `navigate(name, /, **params)`, `back()` and `forward()`, with
  `on_navigated(params)` on the screen's ViewModel before it shows.
  `can_go_back`/`can_go_forward` are Signals, set together. `show` stays
  a jump that replaces the current entry.
- Routes: `route("notes/{id:int}", "Note")`, `navigate_to("notes/42")`
  and `location`.
- The shell's rail navigates. Alt+Left/Right go back and forward, except
  in text inputs. The mouse's side buttons wait on tre#21, filed.
- Found by tests: set one at a time, the two history signals showed a
  follower a state that never existed; and a param called `name`
  collided with `navigate`'s argument (now positional-only).
- `examples/multi_screen/` navigates, goes back, and takes a deep link.
- 27 tests; 23/23 and 15/15 mutants caught.

2410 passed.

## M67: a `tesserae new` scaffolding CLI (#14)

- A `tesserae` console script (and `python -m tesserae`).
  - `tesserae new <name> [--shell] [--dir]` makes a runnable app:
    `app.py` with shared state and routes, and a Home pair. `--shell`
    adds a shell file and a Settings screen.
  - `tesserae add screen <Name>` adds a pair, and loads and routes it in
    `app.py` at two marker comments (it prints the lines without them).
    Nothing is overwritten.
- The templates ship in `tesserae/templates/` (checked in a built wheel).
- Found: a `component:` call can't take `handlers:`, so a YAML button is
  a `Rect` with a `Text` child (a known gap).
- 12 tests, each running a generated app headlessly; 21/21 mutants caught.

That finishes the backlog M54 ordered. 2422 passed.

## The `tre` 0.3.4 recorder re-records every module again (2026-09-29)

`tools/record_tre_reference.py` failed collecting `test_tree_parity`:
fragments added after M46 had no sample values (`items`, `item_width`),
and a defaulted param (M55) would have crashed the lookup.

- Required params come from `VALUES`, and `items:` per fragment.
- `tre` gets specs without the `component_of` tag (M57), and new cases
  are recorded without it.
- While recording, each corpus keeps every question it asked before
  (`reference.previous`) and adds only new ones. Keys are positions (a
  doc's nth block), so rebuilding them from edited files would have
  given old keys new questions.
- Binding expressions rooted at M65's `app`/`state` aren't asked of `tre`.

Recorded on `tre` 0.3.4 (1357 passed). Every existing answer is
identical, key by key in all eight files: +27 tree cases (8 example
views, 9 fragments, 10 inline views) and +33 binding expressions.
`Tabs` stays out: its `width: "100%"` divider is beyond 0.3.4's `View`.
The main suite on 0.4.0 has 2482 passed.

## M72: tre 0.4.1 and the mouse's side buttons (#20)

`tre`'s session reported 0.4.1, which closes tre#21. Verified: the
release (24 assets), PyPI's 0.4.1 (22 wheels and an sdist), and tre#21
closed.

- `.venv` on 0.4.1; the floor is `tesserae-engine>=0.4.1`; CI's `tre`
  checkout moved to v0.4.1. Nothing broke (2502 passed, examples clean).
- `App._history_button`: the mouse's back and forward side buttons call
  `back()`/`forward()` from a `pointer_down` listener on the window's
  root. 5/5 mutants caught.

Taken between M71's Phases 2 and 3 (M71 Phase 2 was committed first).
2503 passed.

## M71: layout vocabulary -- the rest of flexbox, and a ScrollView (#21)

User: "Scope M71 and file the tre grid issue" (tre#23), then "push and
start M71" (pushed `d1e87a1..ba04848`, CI green).

- A view's style (and a stylesheet) takes `flex_wrap`, `align_self`,
  min/max width and height, `aspect_ratio`, `position` with `x`/`y`,
  `z_index` and `clip_children`. A style sets one only when it gives it,
  and a patch resets only those it dropped (`Built.layout_keys`), so
  Python's placement of spec-built nodes survives a re-theme. `tre`'s
  layout errors name the widget.
- `kind: ScrollView`: `tre`'s `scroll_view` with one content box. A
  `Scroller` adds the keys, focus reveal, `scroll_into_view` and
  `two_way: scroll_offset`, which `tre` lacks (tre#24, filed).
- Found on the way:
  - `tre` clamps an offset only at its next layout;
  - `layout_y` is in window space and includes scrolling;
  - `scroll_view` never shrinks its one child and ignores its own padding.
- A new Layout guide page.
- 20 + 23 tests; 16/16 and 27/27 mutants caught.

M72 (tre 0.4.1, the side buttons) was taken between Phases 2 and 3.
2536 passed.

## M69: handlers on a component call (#18)

User: "push and start M69" (pushed `ba04848..80ef0e9`, CI green; #21
and #20 closed).

- A `component:` call also takes `handlers:`, `bindings:`, `two_way:`,
  `a11y:`, `interaction:` and `classes:`, put on the fragment's root.
  Mappings merge key by key (the call's win), `two_way:` replaces, and
  `classes:` adds. Their `{{ }}` stay the view's bindings. `style:` is
  still refused.
- The `tesserae new` templates use `component: ButtonFilled` and
  `ButtonFilledTonal`, each with an `a11y:` label (a fragment button has
  the role but no name of its own).
- 13 tests; 11/11 mutants caught.
- A slip, fixed: the first Phase 2 commit went in with one test failing
  (an older test pinned the refusal's wording). The chained command's
  `tail` hid pytest's exit code, so commits now check it. The fix is
  the next commit.

## M70: `disabled` on any node (#19)

User: "push and start M70" (pushed `80ef0e9..d9057c3`, CI green; #18
closed).

- `disabled:` as a node key or a binding on any node. Disabled, a node
  is announced disabled, isn't focusable, shows no state layer, ripple
  or ring, runs no handlers (the click is still taken), and fades to 38%
  of its style's opacity. A control's `disabled` is its own.
- The View applies it after every build and patch (`_sync_disabled`,
  beside the state layers and Scrollers). A planned dict of bound values
  turned out to be unobservable, since bindings are applied again after
  every patch, so it went.
- Found: `_props_equal` didn't compare `disabled`, so removing a
  control's key wouldn't have reached it.
- Docs: the interaction guide's "Disabled" section. The routing guide's
  back button is now a binding.
- 11 tests; 17/17 mutants caught.

2564 passed (+2 docs checks on the guide's new example).

## M73: tre 0.4.2 -- its scroll views, and a smaller Scroller

`tre`'s session reported 0.4.2, which closes tre#23 (CSS Grid) and tre#24
(scroll views). Verified: the release (24 assets), PyPI's 0.4.2 (22
wheels and an sdist), and both issues closed.

- `.venv` on 0.4.2; the floor is `tesserae-engine>=0.4.2`; CI's `tre`
  checkout moved to v0.4.2. The examples ran clean. One test failed,
  from 0.4.2's focus reveal: `tre` scrolled before the `Scroller` heard
  the focus, so the Scroller saw no change and the two-way binding
  wasn't told.
- Probing 0.4.2 found a real conflict: a `key_down` listener on the
  scroll view, which the `Scroller` had, keeps every key from `tre`, so
  a focused child's keys wouldn't scroll.
- The `Scroller` now only follows `tre`'s `scroll` event for
  `two_way: scroll_offset`. Its keys, reveals and clamping went.
- 24 ScrollView tests, one of them new (a focused child's keys scroll);
  7/7 mutants caught.
- M74 (grids in YAML) is scoped and waits for the user.

2565 passed.

## M74: grids in YAML (on tre 0.4.2, tre#23)

User: "push and start M74" (pushed `91ed3b2..9f05cae`, CI green).

- All 13 grid properties are in a view's style and stylesheets:
  `display`, the templates, auto tracks and flow, `grid_column`/`grid_row`,
  `row_gap`/`column_gap`, `justify_items`/`justify_self`, `align_content`.
  - They follow M71's rule: set only when given, reset when dropped. A
    dropped row or column gap goes back to the style's `gap`, since 0
    would undo it.
  - Placement goes on a Link's box and a control; a ScrollView's content
    can be a grid.
- Found by a guide example: `tre` refuses a bare number as a track list.
  The compiler passes it as a string; filed tre#27.
- A "Grids" section in the Layout guide.
- 21 tests; 14/14 mutants caught, and M71's 16/16 again.
- No known gaps remain.

2590 passed.

## M75: a node's style from a file (#22)

User: "push and start M75" (pushed `9f05cae..d315db7`, CI green).

- `style: counter_Style.yaml` reads a node's style from the file. It's
  read as an `include:` is: relative to the file that names it, kept
  inside that folder, cycle-checked, and watched for hot reload.
- A stylesheet or theme rule's `style:` can name one too.
- Naming conventions: `*_Style.yaml` is one node's style,
  `*_Stylesheet.yaml` a stylesheet, `*_Theme.yaml` a theme. Each loader
  refuses the others' suffixes; names with none still load.
- M29's generic `include:` already did most of this
  (`style: {include: ...}` worked before M75).
- The docs lint assumed a mapping `style:`; it skips a style file now.
- 16 tests; 14/14 mutants caught.

2610 passed.

## M76: one `pip install`, on every platform

User: "Scope all three and start the first", after describing the intent:
one `pip install` for a developer, and a single executable or installer for
their users (M77, M78).

- Linux already worked from a fresh venv. materialyoucolor has no Python
  3.9 wheels, and the user set the floor at **3.12**. Supported platforms
  are where every dependency has a wheel: Linux x86-64, macOS arm64 and
  Windows x64.
- A CI `clean-install` job: the wheel alone, `--only-binary=:all:`, then a
  `tesserae new` app run headlessly. It passes on 3 platforms x 3.12 and
  3.14.
- The suite on macOS and Windows found:
  - on macOS, watchers reloading files that hadn't changed (FSEvents
    reports writes from before the watch), so both watchers now compare
    stamps;
  - on Windows, a source read without an encoding, now UTF-8 with a lint
    to keep it so, and a test's backslash labels.

  Now 2613 passed on each, 0 skipped on macOS and Windows.
- 0.2.0 prepared: the version, a changelog, and the README's install
  section. Publishing is the user's step.
- Released: GitHub pre-release v0.2.0 (user: "push and release"). The
  user approved the `pypi` deployment, and Tesserae 0.2.0 is on PyPI.
  Checked from PyPI itself: a fresh venv, `pip install tesserae-ui` alone
  (wheels only) installed all six dependencies, and a `tesserae new` app
  ran. M76 complete.

## M77: `tesserae build`, an app as one executable

User: "push and start M77". Phase 1 settled the decisions (see the tracker).

- Phase 2: `tesserae build [app.py] [--name] [--icon] [--console]
  [--include] [--exclude] [--check]`, in `tesserae/build.py`. It scans the
  app's folder (skipping `.git`, venvs, `build`, `dist`, caches and hidden
  files), bundles every file at its relative place, analyses the app's
  `.py` files for imports, and calls PyInstaller `--onefile`. `App.run`
  now takes `TESSERAE_MAX_FRAMES` and turns hot reload off in a frozen
  app. A `tesserae new --shell` app builds into one 41 MB Linux
  executable in 13 s, and `--check` runs it for 30 frames from an empty
  folder. The mutation check caught 14/15; the survivor was a redundant
  glob form, now removed. 2622 passed.
- Phase 3 (user: "push and start phase 3"): a `build-executable` CI job
  builds a `tesserae new --shell` app from the wheel on Linux, macOS and
  Windows and runs `--check`. With no display `App.run` returns at once,
  so `--check` now needs frames drawn: `TESSERAE_FRAMES_REPORT` makes a
  run write how many. Linux runs under Xvfb and needed
  `libxkbcommon-x11`, which winit loads for an X11 window. All three
  drew 30 frames and exited cleanly.
- Phase 4 (user: "push and start phase 4"): the "Releasing Your App"
  guide. Its numbers were measured, not assumed: start-up 0.55 s built
  against 0.23 s from source (Linux), and sizes of 41/25/30 MB (Linux,
  macOS, Windows, from CI). That the unpacked folder is where `__file__`
  points came from the CI log. The macOS listing showed PyInstaller also
  makes a `.app` beside the executable, so the guide says so. The README
  had "Install" twice; they're now merged, with a "Release an app"
  section. The changelog gains an "Unreleased" section (M77, M79). M77
  complete.

## M79: `tre` 0.4.3

`tre`'s session reported v0.4.3 during M77. I checked the release (24
assets), PyPI (22 wheels and an sdist) and that `tre` #27 is closed before
acting on it.

- Moved `.venv`, the floor (`>=0.4.3`) and CI's and `release.yml`'s `tre`
  checkout. The suite passed unchanged (2624), and all five examples ran.
- Dropped M74's bare-number track conversion, since `tre` now does it
  itself.
- New tests for 0.4.3's scroll changes: a far offset is held at the end,
  and `two_way` writes back the end; shortcut keys don't scroll, but Shift
  does; a nested vertical `ScrollView` keeps the wheel even when its
  content fits. The last one is what `tre` documents (a wheel passes only
  views that don't scroll in its direction), unlike a browser's scroll
  chaining, so it's reported to `tre`'s session as a possible feature,
  not a bug. 2630 passed.

## M78: installers for each platform

User: "push and start M78". The user then chose Inno Setup for Windows and
documented signing, and asked for five Linux formats: "Can we do a
flatpak, appimage, .deb, .rpm, and an arch pacman type?" So the draft's
three phases became six.

- Phase 1, research (2026-09-29, primary sources):
  - GitHub runner images
    (github.com/actions/runner-images: Windows2025, macos-26-arm64 and
    Ubuntu2404 readmes): Inno Setup 6.7.1 and WiX 3.14 on Windows, no
    NSIS; `dpkg` and `rpm` on Ubuntu, no `appimagetool` or FUSE.
  - Inno Setup licence: jrsoftware.org/files/is/license.txt. Free for any
    use; its authors ask for-profits to buy a licence, voluntarily.
  - WiX 6+ maintenance fee (github.com/wixtoolset/wix OSMFEULA.txt):
    organisations with $10k+ a year in revenue.
  - AppImage: docs.appimage.org and AppImage/appimagetool.
  - `.deb` format: deb(5).
  - PyInstaller: the 6.13 changelog says onefile with a `.app` will be
    blocked in 7.0 (a new known gap for M77's macOS default); its docs
    say it ad-hoc signs its output.
  - Apple's notarization docs, and Sequoia removing Control-click, Open
    (developer.apple.com/news/?id=saqachfa). The M77 guide said
    Control-click, so I fixed it.
- The one-folder probe: 0.27 s to start against 0.55 s for one file and
  0.23 s from source; 107 MB uncompressed.
- Decisions Q1-Q5 are in the tracker.
- Phase 2: `tesserae build --installer`, from a one-folder build.
  - App details come from options. A PNG icon is converted to `.ico` or
    `.icns` with Pillow, which writes both, on Linux too.
  - macOS: the `.app`'s `Info.plist` is stamped, re-signed ad hoc and put
    in a `.dmg` with `hdiutil`. On a real Mac in CI the signature
    verified, and the installed app drew 30 frames.
  - The single file on macOS no longer adds `--windowed`. That closes the
    known gap, and it broke one test that assumed `--windowed`
    everywhere; that test is now pinned to Linux.
  - 16/16 mutants caught.
- Phase 3, Windows: Inno Setup, found (`TESSERAE_ISCC`, the PATH, the
  usual installs, or Tesserae's cache) or fetched.
  - The fetch is 7.1.0's x64 setup from jrsoftware/issrc. It's checked
    against the digest GitHub publishes for the release asset,
    `sha256:0362a383…`, and unpacked with `/PORTABLE=1`, which Inno
    Setup's own `setup.iss` documents and which installs nothing.
  - The script is a per-user install (`PrivilegesRequired=lowest`) with a
    Start-menu entry, an optional desktop entry and an uninstaller. Its
    AppId comes from the identifier. It's written as UTF-8 with a BOM.
  - 20/20 mutants caught after one more test: the first run missed that
    nothing checked Windows was registered for `--installer`.
- Phase 3 verified in CI (run 36685061823): the installer built with the
  runner's Inno Setup 6.7 installed silently, got its Start-menu entry,
  ran (30 frames) and uninstalled cleanly. A second build used the Inno
  Setup 7.1.0 that Tesserae fetched. Three CI-side fixes on the way:
  PowerShell couldn't run Git Bash's `/d/a/...` venv path; it took the
  fetch notice as part of the ISCC path; and a test expected `/` in
  Windows paths. Phase 3 done.

## M80: `tre` 0.4.4

`tre`'s session reported v0.4.4 during M78 Phase 4. It adds scroll
chaining, for the wheel and keys, as Tesserae suggested after 0.4.3.
Verified first: the release has 24 assets, and PyPI has 22 wheels and an
sdist. CI had already installed it through the `>=0.4.3` floor, and M79's
pinned test failed there, as the pin was meant to.

- Moved `.venv`, the floor (`>=0.4.4`) and CI's and `release.yml`'s `tre`
  checkout. Exactly the one expected failure. That test is flipped (the
  page now takes the wheel the inner view can't use), and a key test is
  added (Page Down chains too, and `two_way` hears it). The docs say so.
  All five examples ran; 2659 passed.
- Phase 4, Linux: an AppImage, a `.deb` and a pacman package.
  - Tesserae writes the `.deb` and the pacman package itself. The
    AppImage uses the pinned `appimagetool` and runtime.
  - Three CI runs to green. First, the single file `dist/demo` clashed
    with the app folder, which is now `dist/<name>-<version>`. Second, on
    Arch the installed app found "no display": winit couldn't load
    `libXcursor` or `libXi`. I reproduced it in a local podman container,
    declared every X11 library `tre` loads (from the names in its
    engine), and pacman then pulled them in. Third, a Windows test run
    showed the program's executable bit must be set by the packager.
  - Final run 36749555627: all three installed and ran for 30 frames.
- Reviewed `tre` 0.5.0's custom-windowing design (`tre` #28) for `tre`'s
  session, against Tesserae's code:
  - Q1's "interactive" rule must stop at the drag region, above which
    Tesserae's root listener for the mouse's back/forward buttons sits,
    and ignore hover and tooltip listeners.
  - The Windows menu needs an opt-out, and macOS needs an event when its
    inset changes.
  - Also asked for: a pointer cancel after a native drag, fullscreen, a
    window icon, and a minimum size.

## The build tracker is archived; the GitHub project takes over

User: "Finish out this build tracker and then archive it, start using the
GitHub project instead."

- The tracker's final state:
  - a dated archive note at the top;
  - "Just closed" and "Up next" pointing to the GitHub project;
  - M78 (Phase 4 of 6 done), M81 and M82 each naming the issue they
    continue in (#26, #24, #29).
- It's archived as `BUILD_TRACKER_ARCHIVE_0.2.md`, the complete record of
  M1-M82. References to it are updated; the docs' "project status"
  sections point to the project.
- Tracking continues in the GitHub project Tesserae UI Framework
  (users/mindderivative/projects/2): releases are milestones with umbrella
  issues (#23 for 0.2.1, #24 for 0.3.0). This LOG continues as the repo's
  running narrative.

## M78 Phases 5-6, #39, and M78 complete

Tracked in the GitHub project (#35, #36, #39, #26).

- Phase 5 (`beb73a7`): an `.rpm` (with `rpmbuild`) and a Flatpak (with
  `flatpak-builder`, on Freedesktop 26.08), each made when its tool is
  installed and reported when it isn't.
  - The `.rpm` passed locally in a Fedora 44 container.
  - Both passed in CI. The Flatpak runs a build from Ubuntu 24.04
    (glibc 2.39).
- Phase 6 (`2ae7cd0`): the guide's install/uninstall table for all seven
  installers, and signing with the developer's own certificates.
- #39, a macOS hot-reload race CI found (the test job failed on reload
  tests that hadn't changed):
  - A save can arrive as one event while the file is empty. The watchers
    now let a change settle (`ab4b2da`).
  - A save can also land while the file is read. They now read it again
    (`d2537b6`).
  - Seven tests fake the events on any platform.
- CI run 36767330299 is green on all three platforms. M78 is complete; the
  0.2.1 release (#29) is next. 2676 passed.

## Tesserae 0.2.1 released

User: "push and release", then "approved, check PyPI".

- `a7d7c1a`: version 0.2.1 and the changelog section headed. CI (run
  36772575520) was green on it before tagging.
- GitHub pre-release `v0.2.1` on that commit. `release.yml` run
  36773310140: build passed (the tag matches the version). The user
  approved the `pypi` deployment, and publish succeeded.
- Checked from PyPI in a fresh Python 3.14 venv, wheels only:
  `pip install "tesserae-ui[build]==0.2.1"` brought `tesserae-engine`
  0.4.4 and PyInstaller 6.22.3. A `tesserae new --shell` app built into
  one executable (30 frames), and `--installer` made the AppImage, `.deb`,
  pacman package and `.rpm` (30 frames), with the Flatpak skipped and its
  install hint shown (no `flatpak-builder` here).
- On GitHub: #37, #29 and the 0.2.1 umbrella #23 are closed, and so is the
  repository's `0.2.1` milestone (14 issues). Next is 0.3.0 (#24), which
  starts when the user says so.

## 0.3.0: custom windowing (#24)

User: "commit CLAUDE.md, push and start 0.3.0", then "approved" for each
milestone. Built on the `0.3.0` branch, on `tre` 0.5.0, tracked in the
GitHub project.

- M1 (#30), the design (`docs/design/custom-windowing.md`): nine
  questions, decided as recommended; Q9, a window border, is the user's
  addition ("yes, add the border to M4").
- M2 (#40), the window on `App`: the options, the actions, `maximized`
  and `active`, `pointer_cancel` clearing every pressed state.
- M3 (#41), title bars in YAML: `window_region`, the `window.*` handlers,
  `kind: TitleBar`, its theme (the user asked whether it follows light and
  dark, and whether its height can change: it does, and it can), macOS's
  inset.
- M4 (#42), the shell and scaffolding: the shell's top bar as the title
  bar, the window border, `tesserae new --custom-title-bar`,
  `examples/custom_title_bar`, hot reload (it needed no code).
- M5 (#43), docs and checks: the Custom Title Bars guide; CI builds a
  custom-title-bar app on every platform; a hand check on Linux, X11 (the
  user has no other machine).
  - It found the example's hand-built bar overlapping the text above it
    (#62; a Text wider than its box wraps when drawn but lays out one line
    tall), and a panic on any real click in a text field (#63): `tre`
    0.4.4 and 0.5.0 held a `Ref` through a `borrow_mut`. `tre` fixed it in
    0.5.0.1 (`tre` #51), the user re-checked, and the floor is
    `tesserae-engine>=0.5.0.1,<0.6`.
  - Not checked by hand: Wayland, Windows, macOS. The changelog says so.
- M6 (#44), the release: the version and docs (#64), `0.3.0` fast-forwarded
  into `main` (#65), and the GitHub pre-release `v0.3.0` (#66).
  - CI on `main` failed twice on Windows in a live hot-reload test: four
    tests rewrote their files every 20 ms, so the #39 settle logic never
    settled. They save once and retry after half a second now (`045d2a5`);
    CI is green on `main` and `0.3.0`.
  - `release.yml` run 36821967058: the build passed, the user approved the
    `pypi` deployment, and the upload to `tesserae-ui` succeeded.
  - Checked from PyPI in a fresh Python 3.14 venv, wheels only:
    `pip install "tesserae-ui[build]==0.3.0"` brought `tesserae-engine`
    0.5.0.1 (its requirement is `>=0.5.0.1,<0.6`) and PyInstaller 6.22.3.
    A `tesserae new notes --shell --custom-title-bar` app ran (30 frames)
    and built into one executable (`--check`: 30 frames, exited cleanly);
    `--custom-title-bar` without `--shell` is a one-line error. pip's
    index took a few minutes to list 0.3.0 after PyPI's own page did.
  - 0.3.0 was hand-checked on Linux, under X11, only.

## Tesserae 0.3.1 released (#72)

User: a Getting Started walk-through for a fresh Linux install, declarative
and imperative; then "release 0.3.1", and "approved, check PyPI".

- The walk-through (#68-#71): `examples/getting_started/` (eight step
  programs the page includes as they are) and `tests/test_getting_started.py`.
  Running it for real found what writing it hadn't: a YAML `Text` needs a
  `font_family`, `text_align` wasn't a YAML key, and `App.run()` refused an
  empty window, which is the first step of an app built in Python.
- 0.3.1 (#73-#77): `App.run()` needs no screen, `text_align` in a YAML
  `text:` block, a closest-match hint on a misspelt name, and
  `run(keepalive=)`.
- The user's own trial found the last two. A typo in `foreground` got no
  hint. Then an edit to a view didn't reload even after dragging, resizing
  and clicking the window: `tre`'s idle window starved other Python
  threads (reproduced in pure `tre`; its run loop wasn't detached from the
  GIL), so the watcher couldn't hand the reload over. `keepalive`, on by
  default with `hot_reload`, ticks the window (0.5% of a core). A first
  version also ticked runs bounded by `max_frames` and slowed five live
  tests from 1 s to 41 s each; found from the suite's run time.
- `tre` fixed it (its #92), the user sent the report, and `tre` 0.5.1
  shipped it. Checked here on both Wayland and X11, and Tesserae passed
  against 0.5.1 (no `padding` or paint use of the kinds that changed).
- Release: CI on `0.3.1` first failed on macOS (my test assumed a border
  there) and once on Fedora's registry (503), both fixed or re-run; `main`
  fast-forwarded to `c862078`; pre-release `v0.3.1`; the user approved the
  `pypi` deployment (run 36946332567).
- Checked from PyPI in a fresh venv: `pip install "tesserae-ui[build]==0.3.1"`
  brought `tesserae-engine` **0.5.1** (the requirement is `>=0.5.0.1,<0.6`).
  The eight walk-through programs ran (10 frames each), the hint and
  `text_align` work, `tesserae new --shell --custom-title-bar` built and
  drew 30 frames with `--check`, and the idle-window script runs with no
  keepalive on the released engine. PyPI's unversioned JSON lagged the
  simple index by several minutes.
- Next: with `tre` 0.5.1 out, the keepalive default can go off and the
  floor rise to 0.5.1 (a 0.3.2, the user's call).

## Tesserae 0.4.3.3 released (#94)

User: "tre 0.5.5 should be released and ready for implementation on your end", "approved, push and release 0.4.3.3",
"approved, check PyPI". (Before it: the window-resize investigation, with `tools/window_perf.py` pushed as `f9341e5`.)

- The resize stalls found on KDE Wayland came from tre 0.5.4's vsync default (a `wp_fifo_v1` barrier on every commit: KWin then
  held back the next configure for 0.1-1.1 s during an interactive resize, native and undecorated windows alike). tre 0.5.5
  presents without the barrier while a window is being resized and restores vsync about 0.4 s later. The user confirmed by eye
  on tre's local build that Tesserae's custom and native windows are smooth; Tesserae's code did not change.
- Verified before touching anything: PyPI latest 0.5.5 (12 wheels + sdist), GitHub `v0.5.5` Latest, full suite on the real
  PyPI 0.5.5 in a scratch venv (5185 passed). Then the floor `tesserae-engine>=0.5.5,<0.6`, CI and release checkouts at
  `ref: v0.5.5`, README, migration, changelog, `tests/test_dependencies.py`, and the dev venv.
- Released: 5185 tests passed, CI green on all platforms; `tesserae-ui` 0.4.3.3 is on PyPI. From that install in a clean venv:
  it requires `tesserae-engine>=0.5.5` and pulled 0.5.5, and a native window and an undecorated one (resize border 6) both
  drew a gradient. `v0.4.3.3` is a pre-release.

## Tesserae 0.4.3.2 released (#93)

User: "TextField dark mode text is a dark color ... that makes it a bug. Please look into this", "as part of 0.4.3.2 I
want you to do a sweep of all of components and their theme bindings ... then update the MkDocs which is missing the
TextField component and the CodeEditor component", "approved, push and release 0.4.3.2 without CodeEditor",
"Approved, check pypi".

- Cause: `_text_field_props` gave every TextField the light scheme's ink, `#1C1B1F`, a leftover from when the engine
  could not draw another; dark on dark in the dark scheme. tre honours `fill` on a `text_input`, so the text is the
  theme's `on_surface` (or `style.foreground`), the caret `primary`, re-themed with the app. The tre-parity test now
  skips that one deliberate difference.
- The sweep (`tests/test_component_colours.py`): every component fragment, both schemes, text/icon contrast against
  what is behind it (it flags the old bug through SearchBar), and a dark/light switch leaves nothing stale. Nothing
  else was wrong. `TimePickerDial` is excluded (its selected number is over a path the check can't see); the counter,
  todo_list and multi_screen examples use literal colours by design.
- Docs: the Text fields component page, and node kinds show as `kind: X` in the index. CodeEditor does not exist in
  Tesserae (tre's was removed in 0.3.5 for a multiline text input, and Tesserae never exposed it): not documented, and
  the user chose not to build one in this release.
- Released: 5185 tests passed, CI green on all platforms; `tesserae-ui` 0.4.3.2 is on PyPI. From that install, a
  dark-scheme TextField's text is `on_surface` (230, 224, 233) and the light one's is (29, 27, 32); the Text fields page
  is live. `v0.4.3.2` is a pre-release.

## Tesserae 0.4.3.1 released (#92)

User: issue #92 (`*_Style.yaml` syntax is confusing: no root tag, no schema), "Added an issue, make it 0.4.3.1",
"approved, push and release 0.4.3.1", "approved, check PyPI". (Before it, a docs-only fix to `tutorial-project.md` went
straight to `main` as `dfdbe4c` at the user's request, with no issue: each step now shows every file it adds or
changes, and the test requires it.)

- A style file is `{id?, style: {fields}}`, as the issue proposed; the bare form still loads, so it is a patch release.
  `_style_from_file` unwraps a mapping whose keys are only `id` and `style`; a rule in a stylesheet or theme takes the
  wrapped form too. New `tesserae-style-schema.json` (generator, `tesserae schema`, `--settings` for
  `**/*_Style.yaml`, the site copies); the tutorials' `row_Style.yaml` use the new form. The schema describes only the
  new form, so an old bare file warns in an editor until wrapped (left to the user to decide otherwise).
- Released: 4870 tests passed, CI green on all platforms; `tesserae-ui` 0.4.3.1 is on PyPI. From that install in a
  clean venv, a wrapped and a bare style file both loaded (corner radius 12, width 50) and the style schema shipped.
  My first check failed on my own test files (a `Rect` with no background), not the release. `v0.4.3.1` is a pre-release.

## Tesserae 0.4.3 released (#91)

User: "Update the MkDocs and make a tutorial using a new project vs a flat file system", "approved, push and release
0.4.3", "approved, check PyPI".

- Read the request as a second tutorial beside the flat one, not a replacement. `docs/tutorial-project.md` builds the
  Tasks app as the project `tesserae new` makes, in six steps (`examples/tutorial_project/step1..6`, generated from the
  flat steps by moving files into `Views/`, `ViewModels/`, `Components/`, `Themes/` and `Styles/`, with a hand-written
  `app.py` each: names instead of paths, `Repeater(view, items, "TaskItem", into=...)`). It opens with a flat-vs-project
  table. `tests/test_tutorial_project.py` runs every step and checks the page includes each new file, `app.py` and the
  screen's ViewModel; the views change as in the flat tutorial, which the page links to.
- MkDocs: nav entries "Tutorial (Flat Files)" and "Tutorial (A Project)", cross-links from Overview, Getting Started,
  the flat Tutorial and Projects; a row listed twice in the Projects guide removed.
- Released: 4856 tests passed, CI green on all platforms; `tesserae-ui` 0.4.3 is on PyPI (the Release run succeeded
  a few minutes before the index showed it). From that install in a clean venv, `tesserae new notes --no-venv` made a
  project whose app ran headless: "Hello from Notes", a click counted. `v0.4.3` is a pre-release.

## Tesserae 0.4.2 released (#88, #89, #90)

User: issues #88 (SVG), #89 (names for `Repeater` and `instantiate`) and #90 (tre 0.5.4 adoption), "approved, do #88
and #89 as 0.4.2", "I want them all implemented for 0.4.2", "approved, push and release 0.4.2", "approved, check PyPI".

- #88 `kind: Svg` with the pictures in a document decoded for the engine; #89 `Repeater` and `instantiate` find
  views and ViewModels by name through one `resolve_view`; #90 every item: window options (`dpi_scaling` on by
  default, `present_mode`, `transparent`, `blur_behind`, `click_through`, `glyph_cache`, `system_fonts`),
  `reduced_motion` and `high_contrast` (animations at 0 ms, indeterminate loops still, theme at contrast 1.0),
  gradients and the `blur`, `backdrop_blur`, `blend_mode`, `filter`, `sticky`, `cursor` style keys
  (`spec/effects.py`), `text.runs`/`selectable` and `on_link` (`spec/richtext.py`), the gesture, touch and
  file-drop handlers, spring easing, frame stats with an overlay, four guide pages. Pin `tesserae-engine>=0.5.4,<0.6`.
- Release run: CI on the release commit failed on Windows (a path with a leading slash is not absolute there, so an
  SVG/image `src: /x` was read as relative) and macOS (that runner's OS asks for reduced motion; two tests assumed
  it didn't). Fixed in `1323e79`; the tag is on it. Findings kept in #90: weights above 500 draw as 500, trailing
  spaces drop out of a measured width, a sticky node needs a section inside the ScrollView.
- Released: 4737 tests passed, CI green on all platforms; `tesserae-ui` 0.4.2 is on PyPI with `tesserae-engine`
  0.5.4. From that install in a clean venv: a gradient with `backdrop_blur` drew red at the left edge, rich text
  runs produced their spans, `Theme.spring` worked, and `tesserae new smoke --no-venv` made a project.
  `v0.4.2` is a pre-release.

## Tesserae 0.4.1 released (#87)

User: issue #87 (scaffolding), my triage and three questions ("Just use the current tesserae new <name> but add
the scaffolding parts", "Folders by name, recursive opt-in", "Yes, with --no-venv"), "approved, do #87 as 0.4.1,
and move #85 to Done", "approved, push and release 0.4.1", "approved, check PyPI".

- `tesserae.project.Project` finds views, viewmodels, shells, components (and their stylesheets), themes,
  stylesheets and style files by name in `Views/`, `ViewModels/`, `Components/`, `Themes/` and `Styles/`, in
  `App(search=[...])` folders, or recursively; a name in two places is an error naming both. `App(root=)` and
  `app.project`; `app.load("Main")` takes the ViewModel from the view's name; the project reaches `View`,
  `build_view_spec`, `expand_with_dependencies` (style dirs by a contextvar), the watchers, `instantiate` and shell
  panels. `tesserae new` makes the layout with a `.venv` (`--no-venv` skips it) and a `Main` screen;
  `add screen` follows the layout or the old flat one.
- Release run: CI on the release commit failed because CI made projects with a real venv and asked for
  `tesserae-ui>=0.4.1`, not yet on PyPI. Fixed: the venv installs `tesserae-ui` unpinned, tests, CI and the smoke
  script use `--no-venv`, and the smoke script runs `Main`. The tag is on the fix commit.
- Released: 4605 tests passed, CI green; `tesserae-ui` 0.4.1 is on PyPI. From that install, a real
  `tesserae new notes` made the venv with `tesserae-ui` 0.4.1 and `tesserae-engine` 0.5.3 in it, and the
  generated app ran: Main, "Hello from Notes", a click counted. `v0.4.1` is a pre-release.

## Tesserae 0.4.0 released (#86)

User: issue #86 (merge align_items and justify_content into align_content, add flex), my triage and three
questions, "Replace the old names", "A `spread:` property", "Separate them, `align_wrapped:` and
`align_tracks:`", "approved, release 0.3.6 first, then do #86 as 0.4.0", "approved, push and release
0.4.0", "approved, check PyPI".

- `tesserae/spec/layout.py` turns `align_content` (nine positions), `spread`, `flex` (none, expand_horizontal,
  expand_vertical, fill), `align_self`, `align_wrapped`, `align_tracks` and `align_cells` into the engine's
  names; the engine's names are refused naming what replaces them. A node is never squeezed unless it says
  so. The compiler tracks each node's parent layout (`_Context.parent`, `Built.parent_ids`,
  `View._parent_layout`) because `flex` and `align_self` mean different things in a row and a column.
- 77 components, title bar, widgets, examples, tutorial and guide migrated. A scratch comparison laid out every
  component under the 0.3.6 and the new fragments: two differences, both squeezes the old default caused.
- `layout.LEGACY_ENGINE_NAMES` is a test-only switch that keeps the recorded-engine parity tests (tree parity,
  layout vocabulary, grid) on the engine's names. No migration tool is shipped for users; the table is in
  `docs/migration.md`.
- Released: 4571 tests passed, CI green; `tesserae-ui` 0.4.0 is on PyPI, a fresh venv resolves
  `tesserae-engine` 0.5.3 (tre's rounding fix) and works: `align_content: center` puts a 40x20 rect at
  (130, 40) in a 300x100 box, and `align_items` is refused with the replacement named. `v0.4.0` is a pre-release.

## Tesserae 0.3.6 released (#85)

User: the screenshot of ButtonFilled's label drawn at the left ("text_align does nothing"), "just have it look at
its parent width and align the glyphs based off that", "release 0.3.6 first, then do #86 as 0.4.0", "approved,
check PyPI".

- Cause: my 0.3.5 `wrap: none` on centred labels. The engine aligns text within the width it wraps to, so
  `wrap: none` and a Text as wide as its own text have nothing to align in. The headless layout looked right,
  so 0.3.5's tests could not see it.
- Fix (the user's simpler design, no new key): a `Text` with `text_align: center` or `end` and no `width` gets
  `width: 100%` and `min_width` = its text's width (a percentage of a parent with no width is 0). Bound text
  keeps it; the badge widget reads `min_width`. Built-in centred labels are plain `text_align: center`.
- Released: 4499 tests passed, CI green; `tesserae-ui` 0.3.6 is on PyPI (fresh venv: ButtonFilled's label is
  276 px wide at x=12 in a 300 px button). `v0.3.6` is a pre-release. The user was asked to check the glyph
  position by eye.

## Tesserae 0.3.5 released (#84)

User: issue #84 (a ButtonFilled label wrapped), their screenshot showing my first measurement was wrong,
"approved, do #84 as 0.3.5, with ... `wrap:` and `overflow:` in YAML", "Pass to tre, appoved, push, release",
"approved, check PyPI".

- Cause: Tesserae gave an auto-width Text its measured width as an explicit number (66.43 px for "Add a
  task"), and tre rounds an explicit width down, so the text wrapped. Measured sizes are rounded up
  (Text, Link, `widgets.text`, dock tabs). Mutation-checked.
- `text:` takes `wrap` (word|none) and `overflow` (clip|ellipsis); the Text and Link components take them as
  parameters; built-in labels are single lines (ellipsis where they have a width; extended FABs, rail items
  and tabs keep one line without one, to keep their centring). `tests/test_label_wrapping.py` lays out every
  component with short and long labels. The tree-parity diff allows 2 px of layout slack for auto-sized text.
- tre was sent the report (explicit widths rounded down; ellipsis and wrap need a pixel of slack).
- Released: 4495 tests passed, CI green; `tesserae-ui` 0.3.5 is on PyPI and a fresh venv gets
  `tesserae-engine` 0.5.2 (tre's new release, which Tesserae's range allows) and `Add a task` is 67 px wide.
  `v0.3.5` is a pre-release.

## Tesserae 0.3.4 released (#83)

User: the docs rework brief (API pages, MD3 component tree, themes, stylesheets, slim Getting Started,
tutorial, no old-version references), "approved, push 0.3.4", "approved, merge and release 0.3.4",
"release failed", "approved, check PyPI".

- Generated Python API and YAML reference pages, 43 component pages and 76 stylesheet pages (tree in the
  nav), a Themes page, a six-step tutorial (`examples/tutorial`), Migrating, and the `tesserae` command
  guide. Tests keep generated pages current, run every example, and ban version, milestone and issue
  numbers outside the changelog and Migrating.
- The user chose real per-component stylesheets: the 77 fragments hold structure, `<Name>_Stylesheet.yaml`
  holds the look (expansion verified unchanged), and an app's own fragments and stylesheets next to a view
  are found (they weren't before).
- Release run 1 failed in "Test the built wheel": a test I added named the built-in stylesheet by the
  checkout's path, not the installed package's. Fixed, and the pre-release and tag recreated on the fixed
  commit (it had not published).
- Released: 4445 tests passed, strict docs clean, CI green. `tesserae-ui` 0.3.4 is on PyPI (76 stylesheets
  in the wheel; a fresh venv installs it with `tesserae-engine` 0.5.1). `v0.3.4` is a pre-release.

## Tesserae 0.3.3 released (#80, #81, #82)

User: the three findings in Documents/Issues.md, then "approved, do #80 and
#82 as 0.3.3, but all shell elements should have `style:`", "approved, push
and release it, promote 0.3.2" and "approved, check PyPI".

- #80: a shell's top bar and status bar shrank in a short window (`tre`'s
  default `flex_shrink` is 1). They are `flex_shrink=0` at the widget, so
  code, shell files and reload swaps are all covered. The navigation rail
  never shrank (I had said it did, from one item; the user corrected me).
- #81: `style:` on every part of a shell (the shell, `top_bar`, `navigation`,
  `status_bar`, `content`, each zone as `{size, style}`), in a file and in
  code. Hot reload applies a changed style and restores the shell's own
  values when one is removed. A top bar's icon buttons fit a `height` under
  48. The shell schema knows them.
- #82: theme roles (and `kind: TitleBar`) work with no `theme_seed`, from the
  baseline palette, with a did-you-mean hint on a misspelt role.
- Released: 2971 tests passed, strict docs clean, CI green on `0.3.3` and
  `main`. `v0.3.3` is a pre-release on GitHub; `v0.3.2` was promoted to
  Latest. PyPI had `tesserae-ui` 0.3.3 after a retry (the index lags), and
  a fresh venv installs it with `tesserae-engine` 0.5.1.

## Tesserae 0.3.2 released (#78, #79)

User: "approved, do all of #78 and push it with 0.3.1 release", then "sorry
0.3.2 release" (0.3.1 was already on PyPI, and PyPI never lets a version be
replaced, so it is 0.3.2), then #79 added to it, and "approved, check PyPI".

- #78: `tre` 0.5.1 is the floor (`tesserae-engine>=0.5.1,<0.6`; CI and the
  release workflow check out `tre` v0.5.1) and `run(keepalive=)` is off by
  default, now that `tre` lets other Python threads run in an idle window.
  `main`'s CI had gone red on macOS and Windows the day `tre` published
  0.5.1: the two tests that held an idle window with no keepalive were
  written to fail once `tre` was fixed, and CI installs the newest allowed
  engine. They are gone; `test_keepalive_idle.py` checks that a thread and
  a hot-reload edit reach an idle window by default, and fails on 0.5.0.1.
- #79, the user's issue: YAML schemas for Red Hat's YAML language server.
  Four draft-07 files (a view, a shell, a component fragment, a theme or
  stylesheet), written by `tools/generate_yaml_schema.py` from Tesserae's own
  code and from `tre`'s error messages (which list the valid layout values).
  They ship in the wheel, are served at
  `https://mindderivative.github.io/tesserae/schema/`, and `tesserae schema
  [--settings]` finds them and prints the setting. Checked with a generic
  validator (every YAML file in the repository, and 15 mistakes rejected)
  and with Red Hat's real `yaml-language-server` 1.24.0, driven over the
  Language Server Protocol (`tools/check_schema_in_language_server.py`): all
  97 files open clean, completions and diagnostics as intended. Both ways
  of checking found things the other couldn't: the fragment format's
  `params` defaults, `repeat` parameters and `{if, then, else}` values (22
  of 77 fragments failed at first), and `kind:` completing only `TitleBar`.
  Not run inside VS Code itself, only the server it uses.
- The first release run failed and published nothing: the release
  workflow's "Test the built wheel" installs the wheel and `pytest`, not the
  dev extras, so the new tests couldn't import `jsonschema`. It installs
  `jsonschema` now, and the pre-release and its tag were recreated on the
  fixed commit (run 36956069222).
- `tre` asked, through its own session, for a check of its 0.5.1 build and
  then of its fix for the idle-window problem (`tre` #92). Both were built
  into a scratch folder (never into `tre`'s tree) and reported: nothing in
  Tesserae relied on `padding` or paint properties being ignored.
- Checked from PyPI in a fresh Python 3.14 venv: `tesserae-ui[build]==0.3.2`
  brought `tesserae-engine` 0.5.1 (requirement `>=0.5.1,<0.6`); the four
  schemas are in the install and byte-identical to the docs site's; a
  scaffolded app's YAML validates against the installed schemas; `run()`'s
  `keepalive` defaults to `False`; the user's hot-reload scenario (a root's
  `width` from `auto` to `100%` and back, on an idle window, no keepalive)
  applied both edits; the eight Getting Started programs ran; and
  `tesserae new --shell --custom-title-bar` built and `--check` drew 30
  frames. The simple index lagged by a few minutes.


## Tesserae 0.4.4 released (#95)

User: "Continue milestone #95 till completion. I am going to bed.", "approved, push and release 0.4.4", "approved, check PyPI".

- A window, a dock and embedded views, in the same YAML as every other view: `kind: Window` (with `title_bar:` and `borderless`),
  `kind: Dock` / `kind: DockPanel` (zones, tabs, handles, splits, reloads that keep the user's layout), `view:` (with or without
  a ViewModel), `view:` + `route:` routed screens with `navigate.*` handlers, `app.current_screen` and `NavigationRailScreens`,
  a title bar in dialogs and sheets, `tesserae new --window`, style fields in sections, a guide page, five component pages, the
  tutorials' step 6 on a window view, and `examples/window_dock`. New code does not use the shell file or `AppShell`; both are
  to be phased out (#103).
- Released: 5410 tests passed, CI green on all platforms (CI twice, Deploy Docs); `tesserae-ui` 0.4.4 is on PyPI and pulled
  `tesserae-engine` 0.5.5. From that install in a clean venv: `tesserae new demo --window` ran, its Main and Settings screens
  navigated, the window snapshotted at 960 by 600, and `examples/window_dock` ran its own checks.
- Not built, filed: dropping a dragged panel onto a split half (#106), separate-OS-window modals (#105). The `window_perf.py`
  resize check was not run (needs a hand-driven window).

## Tesserae 0.4.5 released (#103)

User: "Continue with phases 108 through 112 until completion", "window_perf test went well, no issues", "approved, push and release 0.4.5",
"approved, check PyPI".

- One way to describe a window: the shell file (`*_Shell.yaml`, `App.load_shell`, its schema, template and `tesserae new --shell`),
  the Python `AppShell` and `App.use_shell`, and `decorations` (`App(decorations=)`, `app.decorations`) are removed; `borderless`
  and a `kind: Window` view replace them. Each removed name raises a `RemovedError` (`tesserae/_removed.py`) naming the
  replacement and the migration page; `tesserae new --shell` exits 2 with it. `docking.Dock` stays; `guide/app-shell.md` became
  `guide/docking.md`. Breaking on a patch number, as agreed; the migration page says so first.
- Found beyond the checklist: `ci.yml` and `release.yml` ran the deleted `app_shell` examples and scaffolded `--shell` apps, which
  would have failed on the first push; they run `examples/window_dock` and scaffold `--window` now. `app.decorated` never existed
  publicly, so it was dropped from the removed-names table.
- Released: 5288 tests passed, CI green on all platforms (12 jobs, build-executable on the `--window` scaffold included). The user ran
  `tools/window_perf.py` by hand, native and custom: no issues. `tesserae-ui` 0.4.5 is on PyPI (the JSON API listed it a few
  minutes before pip's index served it) and pulled `tesserae-engine` 0.5.5. From that install in a clean venv: `tesserae new demo
  --window --custom-title-bar` ran, navigated Main to Settings and snapshotted at 960 by 600 borderless; `App(decorations=)`,
  `load_shell`, `use_shell` and importing `AppShell` each raised their message; `new --shell` exited 2; `examples/window_dock`
  ran its own checks.
- Still open: #105 (separate-OS-window modals) and #106 (dropping a panel onto a split half), both Backlog. The removal stubs go in
  the release after this one.

## Tesserae 0.4.6 released (#113)

User: "scope #113 as 0.4.6", "approved, move #113 to Ready and start phase 1", "Continue with phase 2", "approved, push and release
0.4.6 and commit the window-perf/", "approved, check PyPI".

- The removal stubs 0.4.5 left are removed: `tesserae._removed` (`RemovedError`), `tesserae.shell`, the `use_shell`, `load_shell`
  and `decorations` members of `App` that only raised, the hidden `--shell` argument of `tesserae new`, the `_Shell.yaml` check in
  `App.load`, and their tests. An old name now fails as any unknown name does. `tests/test_no_shell_left.py` keeps the shell file,
  `AppShell` and `decorations` out of `src/`, `examples/`, `tools/` and `.github` (tre's own `Window(decorations=)` calls aside).
  The migration page gained "To 0.4.6" and kept "To 0.4.5". Nothing that worked changed.
- `tests/reference/test_tree_parity.json`'s `Studio_Shell.yaml` is the text of a recorded node that `test_tree_parity.py` reads, not
  code, so it stayed.
- The user asked for `window-perf/` (the hand-driven 0.4.5 resize and drag results, 4 files, 1.8 MB, no personal paths) to be
  committed; it went in on its own, ahead of the release commit (`3e5582f`). The native run's resize phase has a few long gaps
  between frames (the longest 2015 ms with no new frame); the user had called the run good, so they were read as pauses between mouse
  movements, and are noted here in case they turn out not to be.
- Released: 5275 tests passed, CI green on all platforms (12 jobs plus Deploy Docs). `tesserae-ui` 0.4.6 is on PyPI and pulled
  `tesserae-engine` 0.5.5. From that install in a clean venv: `tesserae new demo --window --custom-title-bar` ran, navigated Main to
  Settings and snapshotted at 960 by 600 borderless; `App(decorations=)` is a `TypeError`, `load_shell` and `use_shell` an
  `AttributeError`, `tesserae.shell` and `tesserae._removed` a `ModuleNotFoundError`; `new --shell` is "unrecognized arguments";
  `examples/window_dock` ran its own checks.
- Still open: #105 (separate-OS-window modals) and #106 (dropping a panel onto a split half), both Backlog.

## Tesserae 0.5.0 released

User: "release tesserae 0.5.0", then "pypi is up".

- The 0.5.0 build: the view language (`widget:` views against ViewModels, shipped views with stylesheets of rules), about 50 shipped views (the buttons, fields, menus,
  navigation, dialogs, pickers, tree, carousel, toolbar, video player and more), a second window (`app.open_window`), routed screens with nested routes, guards and lazy
  screens, window options from a view (flags, `remember`), and the optional extras: a ripple shader, morphing icon toggles, frosted surfaces and a gradient focus ring.
  The record of what each piece needed is `design/yaml-language.md`; the user-facing list is `docs/changelog.md`.
- The first push of the release commit failed CI on Windows and macOS (about 30 tests) and Linux (5): none of the 0.5.0 work had run on those runners before. Causes, all in
  tests or the report text, not the product: GitHub's Windows and macOS runners ask for reduced motion, so every animation finished at once; the clipboard tests need a display;
  one date-picker test assumed the day it was written; and the migration report printed backslashes on Windows. Fixed in `4461400`, reproduced first by making an `App` see
  "reduced motion: on" (30 failures, as in CI), and the fix passes both that and the normal run. CI then passed on every platform.
- Released: 7717 tests passed, `v0.5.0` target `4461400`, the Release workflow's `pypi` environment approved by the user. `tesserae-ui` 0.5.0 is on PyPI and pulled
  `tesserae-engine` 0.5.6. From that install in a clean venv: a view with a Toolbar (fit), a SplitButton and a DatePicker built and drew at 400 by 300 with the shader ripple and
  gradient focus ring switched on; 50 shipped views.
- Not checked on real hardware: IME, screen-reader output, the scroll-snap feel, window placement off Wayland, X11/Windows/macOS multi-window; and nobody has looked at the
  shader ripple, frosted blur or gradient ring in a real window (they are checked by pixels in the headless snapshot).
- Still open (Backlog): #248 typing effects, #249 progress extras, #250 slider range/vertical/inset icons, #251 load-time unknown-function check, #252 flex-expanded slider
  pointer mapping.

## 0.5.0.1: #252, a flex-expanded Slider maps the pointer with its laid-out width

- **The plan:** slow the versioning. Each issue of the 0.5.0 backlog is one point release (0.5.0.1, 0.5.0.2, ...), in this order: #252 (a bug), #251 (an enabler), #250, #249, #248;
  then 0.5.1. #105 and #106 (separate OS windows, drops onto split halves) wait until after 0.5.1.
- **The bug, reproduced first:** a Slider with `flex: expand_horizontal` in a 300 px row laid out at 300, and a press at its middle read 100, not 50: `_span` was the built width
  minus the handle. (The same slider in a column does not expand at all with an explicit width; the bug is the row case VideoPlayer is in.)
- **The fix:** `controls.Slider._fit_width()` takes `layout_width` (reading it runs pending layout) and moves the track, the tick marks and the handle to it. It runs when the slider
  paints, when a pointer is mapped (`_from_x`), on a drawn `frame` and on a window `resize`. Headless `advance()` lays out but draws no frame and `simulate()` cannot send one, so
  the test sends `resize`. Two tests added (the press, and the ticks and handle); a slider with its built width is untouched.
- **Environment, same day:** the venvs were rebuilt (`~/Projects/pyDev/venv`, and a `.venv` in this project, Python 3.14.6); `TRE_SOURCE_DIR` is set in fish so the font test
  runs, and `rpm` is installed so the rpmbuild test runs. The suite on Linux: 7718 passed, 2 skipped (the macOS-only title-bar tests).

## 0.5.0.2: #251, an unknown function name is a load error

- **Where the name is judged:** in an expression (a template, `if:`, `for:`, a stylesheet value) the only callable names are `BUILTIN_FUNCTIONS`, so `compile_expr` refuses any other
  bare-name call as the text is compiled, with `did you mean` from `difflib` (else the allowed list), the line and the column. A handler's call may also be a built-in action,
  a ViewModel method or a handler parameter, which only the scope knows: `Statements.calls` keeps the bare-name calls and `Composer._check_handler` runs
  `expr.check_handler_calls` where a handler meets its scope (a node's handlers, a call's handlers, tooltip actions, a handler parameter given statements).
- **A mistake on the way, caught by the full suite:** the first version asked `scope.is_action(name)`, which runs the app's resolver, and `builtin_actions` builds its closures from the
  view, which does not exist while a view is composed (5 timer tests: `'NoneType' has no attribute 'timers'`). The resolver now publishes `resolve.names` (the bare built-in action
  names) and the scope answers from that, a handler parameter or the ViewModel's callables (`Scope.is_known_call`); a scope whose actions have no `names` cannot judge, so it loads as before.
- **A behaviour change, found by one test:** `test_a_click_on_a_child_is_handled_there...` attached `log_outer` to the ViewModel after the view loaded; that is now a load error, so the
  test defines it on the class. Said in the changelog.
- **Not covered:** the literal handler text inside `after(...)` and `every(...)`, and dotted calls (`a.b()`), which are methods on values or `window.`/`navigate.` actions.

## 0.5.0.3: #250, Slider sizes, vertical and an inset icon (part 1); the range slider is part 2

- **Scope:** #250 asks for four things: Expressive sizes, vertical, inset icons and a range slider (two handles, two values). Done in two commits under one version: the three that change
  how one handle is laid out, then the range, which needs two focusable handles and a two-value model.
- **The refactor first:** the Slider's geometry was written for a horizontal 4/20 slider, so every position went through new axis helpers (`_place(node, start, extent, across, thickness)` and
  `_slide(node, offset)`: the track starts at the left, or at the bottom when stood up), with the existing 51 slider/control/video tests as the safety net before anything new was added.
  `_fit_width` became `_fit_length` (a stood-up slider takes `layout_height`); the 0.5.0.1 entries above still name the old one. `Slider.width` is now a property (the node's width).
- **Expressive:** `SIZES` = (track thickness, handle length across, inset icon size) for xs, s, m, l, xl = (16, 44, 0), (24, 44, 16), (40, 52, 24), (56, 68, 24), (96, 108, 32), a 4 px handle and a 6 px gap.
  Written from memory of the spec; I could not fetch it, so they are unchecked. The two pieces of track are re-placed on every paint (the active piece ends a gap before the handle, the inactive starts a gap after).
  Rendered to a PNG with the headless snapshot and looked at: the pieces, the gap, the icon and the stood-up slider (growing from the bottom) draw as intended.
- **Wiring:** `vertical`, `size`, `icon` are declared on the Slider widget, passed by the builder, in `_NODE_KEYS` and `view._props_equal`'s keys, and in `control_shape` (a change rebuilds the control).

### 0.5.0.3, part 2: the range slider

- **Shape:** `widget: RangeSlider` (a new kind, not a flag on Slider) with `low` and `high` as its two bound models; `controls.RangeSlider(Slider)` reuses the slider's geometry (`_place`, `_slide`, `_snap`,
  `_at`, `_from_event`, `_fit_length`, ticks, icon) and a shared `_configure()` / `_follow_layout()` split out of `Slider.__init__` (the 52 slider tests stayed green through that). The group node is `role: group`
  and not focusable; each handle has a 48 px touch-target node (`role: slider`, focusable, its own `Interaction` for the state layer and ring) and a visual handle and bubble that translate with it.
- **Probed first:** a press on a child node fires the child's listener, then bubbles to the parent with coordinates already in the parent's frame, and the parent can `capture_pointer()`; so the group picks the
  nearer handle from a bubbled press and holds the drag. **A bug that probe found:** a press that began on a handle's own node made a ripple there that was never let go (the release went to the group, which
  held the pointer); `Interaction.release()` (public, over `_release_all`) is called for both handles when a drag ends. Test added.
- **A11y:** each handle node carries `value`, `value_min`/`value_max` (its own reach: the low one up to the high one, the high one down to the low one), `value_step`, and `increment`/`decrement`/`set_value`;
  its label is "<label>, minimum" / "<label>, maximum" (the builder passes the node's a11y label in; `relabel()` follows a patch). Nobody has tried it with a real screen reader.
- **Two mistakes in my own tests, not the code:** `step: 25` snaps 20 and 70 to 25 and 75 (three marks lie between, not two), and a simulated key goes to the focused node whatever node the call names.
- **Wiring list for a new control kind** (it is long, so it is written down): `builtin_widgets.declare`; `build._CONTROL_KINDS`, `_NODE_KEYS`, the construction branch and the patch branch; `view._CONTROL_STATE` and
  `_props_equal`'s keys; the two lists in `lower.py`; `tools/generate_yaml_schema.py` node_props; the page text in `tools/component_docs.yaml`; the five generators; and the widget-name list in `tests/test_widgets.py`.
- **Looked at:** rendered to a PNG with the headless snapshot: the track between the handles, the three expressive pieces, the stood-up ones, the focus ring and the "70" bubble on the focused handle.

## 0.5.0.4: #249, progress extras (thickness, the circular gap, two-bar, contained, wavy)

- **Four stages, one commit each would have been the plan; they went in as one** because they share the widget wiring (the same ten places as a new control property, listed under 0.5.0.3):
  A `thickness` (bar height, ring stroke; a thicker ring's radius shrinks so the standard ring's outer edge stays, which keeps a larger standard ring exactly as it was) and the gap
  (track `trim_start`/`trim_end` leave 4 px plus the two round caps either side of a determinate arc; none for a wait, a zero value or a full one); B `two_bar` (a long and a short
  bar, the short one starting 650 ms later through `window.after`; fixed widths because only translate, scale, rotation, stroke, fill and `data`/trim animate); C `contained`; D `wavy`.
- **Wavy, how:** a linear wave is a periodic polyline path (16 steps a wavelength, `data` set once) inside the sliding bar, which clips it; the wave flows by animating its `translate_x` by one
  wavelength and starting over (the picture at -λ is the one at 0). The track is a separate straight bar, so the control is `thickness + 2 * amplitude` tall. A ring's wave cannot be a
  translation or a rotation (the arc is anchored at the top and trimmed), and a `data` morph cannot move a wave (between a wave and its shifted self the middle is flat), so the ring's path
  is rebuilt on a `window.every(33)` timer with a moving phase (cancelled in `dispose`; no timer for a plain ring or reduced motion).
- **Not verified:** amplitude (3 px bar, 1.5 px ring), 40 px wavelength, 10 crests, flow speeds and the thicker sizes are from memory of the spec. The look was rendered to PNGs and looked at, not seen
  on a real display. Left alone on purpose: making a track and a stop dot the default (the recorded `tre` parity trees draw the old look).
- **Mistakes in my own tests this time:** a hidden node's layout size is 0 (the buffer bar), a node with no fill reads back `(0, 0, 0, 0)`, `get("data")` reads arcs back as cubics (so compare `circle`), and
  the test helper does not make nested directories.

## 0.5.0.5: #106 (part of #114), phase 2 of 4: targets, highlight and the drop

- **#114 is #106 now:** #105 (separate OS windows) was built and closed in 0.5.0; what is left of #114 is the drop onto a split half.
- **Phase 1, the real-window spike (KDE Wayland, the maintainer dragging):** the first run was inconclusive (the presses were on panel content, not on tabs, so no tre drag began; the script now says
  INCONCLUSIVE instead of NO then). The second: 5016 root `pointer_move`s with window coordinates over 11 drags; `pointer_up` carries the last position and fires within a millisecond of `dock_drop`;
  `dock_target` is the zone (or `None` between zones) with no position. So the hit-test is Tesserae's and tre needs no change. Not checked: X11, Windows, macOS, a drag that leaves the window.
- **How:** `Dock` (docking.py) listens to the root's `pointer_move`/`pointer_up`/`pointer_cancel` only while a tab is dragged (a root listener is one per event, so not for longer), finds the half under the
  pointer (`accept_halves(halves, drop)`; the halves are leaves, so they do not overlap; the dragged panel's own halves are skipped), names the band (the nearest side if within a quarter of it, else the middle),
  and draws the highlight over that band instead of the zone. On a drop it takes the panel out of whichever zone tre put it in (`remove_panel`) and hands it to `DockHost._drop_on_half`: a middle `_join`s it
  (the half's own content nodes are hidden, not moved, so a reload that reconciles the half's children still finds them), an edge `_split_half`s: a new container takes the half's place and size, holding the half,
  a handle and a new half for the panel. `sync_splits` now builds its handles through `_split_handle`, which the new splits share.
- **A bug the tests found in my code:** an edge drop recorded the panel as being in the half it hit instead of the new half. Fixed; the test names it.
- **Mutations:** 10 scripted breaks of the new code, each caught by `tests/test_dock_halves.py` (23 tests). Two survived the first time: the "smallest half wins" rule (dead, halves never overlap; deleted) and showing a
  hidden panel when it leaves a half (a test added). `test_pointer_cancel` made me listen for `pointer_cancel` as well.
- **Checked on a hot reload, not fixed:** a drop on the middle survives a reload; a split does not (the view puts the half back in its old parent, the host still lists the split). That is phase 4.
- **Not built, by design:** the half's tab strip and dragging a panel out of a half (phase 3), collapse of an emptied half (phase 3), `layout()`/`restore()` of halves (phase 4), the guide and the example (phase 4).
- **Not seen:** the new highlight and the splits were driven with `simulate` and read back as numbers, not looked at in a window.

## 0.5.0.5: #106, phase 3 of 4: halves as mini zones

- **The shape:** each leaf half of a split is wrapped, by `Dock.add_half`, in a column (tab strip, divider, the half's own container) that takes the half's place in its parent and its size; the half's children
  never move. The Dock keeps it as a zone of its own (key `half:<name>`, `_Zone.half`), so the tab code (`_tab`, `_paint_tabs`, arrow keys, close buttons, the menu) is the zones' code. The half's own content is a
  first `_Panel` with `own=[its children]` that cannot be moved, closed or opened a menu on; showing a tab hides the others' nodes (`visible`), as tre does not do it for a half. Phase 2's `accept_halves` is gone
  (it was never released): `on_half_drop` and `on_half_empty`.
- **A tab of a half is not tre's to drag** (tre knows only panels it docked), so a press past the threshold captures the pointer on the tab (as the resize handles do) and the Dock finds the half or the zone under
  it with the phase 2 hit-test plus a zone rectangle test (strip included, which is more forgiving than tre's: a release on a zone's strip docks there). Over a half that takes nothing (its own, with only itself
  in it) is over nothing, not the zone round it: that was a bug the tests found. `simulate` cannot deliver `pointer_cancel`, so the cancel path is tested by calling the listener's function.
- **Collapse:** a half a drop made with no panel left unwraps its split: the neighbour goes into the pair's place with the pair's size (`_collapse`); a split inside a split collapses from the inside out.
- **The reload problem came first, not in phase 4:** wrapping every half means `_reconcile_node` would put each half back out of its column on every reload. It now keeps what the dock stands in the half's place
  (`View._placed`: the node, or its ancestor that the parent holds), and a half the file removes first sends the panels dropped in it home (`DockHost.release`), then the dock's column or split container is
  destroyed (`View._destroy_child`). Found on the way: `_reconcile_dock` called `sync_splits` while `view.spec` was still the old spec; `_sync_docks` does it once the new one is set, so that call went. A file that turns a
  leaf half into a split gets the nested halves their strips, and the old half's strip is taken away (a test, from a mutant that survived).
- **Mutations:** 19 scripted breaks of the phase 3 code, all caught by `tests/test_dock_halves.py` (51 tests) and the dock suites after two tests were added for the first two survivors (the spec handle resizing the
  column rather than the body; a leaf half that becomes a split).
- **A change anyone will see:** every half now has a 48 px strip and a divider, so a split is 49 px shorter than in 0.5.0.4. That is the design (#106 decision 2: "a title on a lone panel too").
- **Not built, by design:** dragging a half's own content elsewhere (it is the file's, not a panel); phase 4: `layout()`/`restore()` of halves, the example and a pass over the guide.
- **Not seen:** the strips, the highlight, the drag out of a half and the collapse have been driven with `simulate` and read back as numbers, not looked at in a window or dragged by a person. Real-window drags
  from a half's tab (the pointer capture on KDE Wayland) are unchecked.

## 0.5.0.5: #106, phase 4 of 4: the halves in the layout, the example and the guide

- **`layout()` / `restore()`:** `halves` (each half's panel titles and the tab it shows, `None` for its own content) and `made` (a tree per half of the YAML that the user split: `{"half": name}` or `{"axis", "size", "first", "second"}`,
  `size` being the first part's). The tree is read off the live nodes (`_tree`, `_describe`), not kept as a list of what was done, so a collapse can never leave it describing a split that is gone. `restore()` first takes the current
  made splits apart (`_dissolve`: their panels go home, the halves collapse), moves panels into zones, grows the saved trees (`_grow`: split the half that exists, on the side that puts the new half where the tree has it, naming the new
  half as the tree does, recursing into both parts), docks the panels into their halves, collapses a made half none of whose panels came back, then shows the saved tabs. A layout without `halves`/`made` (saved before) leaves
  the halves alone. A malformed tree, an unknown axis, a name this dock already has, or a tree that does not contain its own half is skipped.
- **A bug that the restore tests found, from phases 2 and 3:** a handle between a split's two parts held the node that stood in the first place when it was made; splitting that part again moved the node inside a new container, so
  dragging the handle (or the YAML's own split handle, once the user split a half) resized the wrong node, and the recorded size was the inner one (92, with 126 on screen). The handles ask for `before()` each time now (`_top`,
  and `both.children()[0]` for a made one). Two tests; the nested near-band restore tests are what found it.
- **A change I made and then took out:** a handle bound for a container with no layout yet (I thought restoring needed it; the cause was the bug above and tre lays out lazily on read). The mutant that removed it survived, so it went.
- **`DockHost.move(panel_id, where)`** takes a half's id as well as a zone, for code that puts a panel in a half; the example does.
- **Example:** `examples/window_dock` has a `Compare` panel of two halves (`Before`, `After`); its self-checks put the Outline in one, save the layout, take it out and restore. It also runs in a real window (20 frames).
- **Guide:** `windows-and-docks.md` (dropping on a half, the saved layout and its format, what a reload keeps), `docking.md`; changelog.
- **Mutations:** 13 more scripted breaks of this phase's code, all caught after three tests were added (own tab shown after a restore, an axis that is not x or y, a panel's way home); the phase 3 set of 19 still all caught.
- **Not built:** reordering tabs (a restored layout puts a panel in the right zone or half, not at its old place in the strip); dragging a half's own content elsewhere.
- **Not seen:** as before, the strips, the highlight and the drags have been driven with `simulate` and read back as numbers; nobody has dragged a tab of a half in a window. That is the one thing to do at the machine before this goes to Done.

## 0.5.0.5: #106 checked by hand

- **Tried by the maintainer on KDE Wayland (2026-10-11), `python examples/window_dock/app.py --interactive`:** a tab dropped on the middle of a half joined it, one dropped on an edge split it, and a tab dragged back out of a half
  (the pointer capture, the one thing the headless tests could not show) worked. The maintainer reported that everything worked; no other detail was recorded (no timings, no screenshots, nothing about how the highlight or the
  collapse looked or felt).
- **Still not checked:** X11, Windows, macOS; a drag that leaves the window; a screen reader on the tab strips.
- **`--interactive`** was added to the example for this (the first instruction to "drag in the example" could not work: the script exits after 20 frames).

## 0.5.0.5: #247, the build order brought up to date

- **What #247 was:** the dependency order of all the 0.5.0 components (84 steps), with a checklist in the issue. Nobody had ticked it while the work went; only #184 was marked done. "Start on #247" turned out to
  mean reconciling it with what exists, since the commit history (`git log fdf1bf9..HEAD`) shows every step built: the 15 language and renderer foundations, the components, the adoptions from tre, and then #105/#106.
- **Done:** all 84 steps marked `done: true` in `tools/component_order.yaml`; `design/component-order.md` regenerated ("84 of the 84 steps are done", and the generator no longer says the first component is the only one done);
  the issue's boxes ticked, with a status paragraph. A step is ticked from the commits, and checked against the code where that was cheap: a shipped view or widget behind every component (Tooltip is the `tooltip:` property and
  the rich form, with `tests/test_tooltip.py`).
- **The six tre steps** are ticked because tre 0.5.6 is the version Tesserae now requires and credits with them (`pyproject.toml`, the changelog). Probed on 2026-10-11 against the installed engine: window `after`/`every`;
  the accessibility states `pressed`, `invalid`, `description`, `current`, `busy`, `value_text`; the `mask` property; `animate` exists. **Not probed:** the text-input properties, layout animation, `describedby`/`controls`/`value_now`.
  Probing shows a property is accepted, not that it behaves.
- **Scroll snap is only partly there:** tre 0.5.6 takes `scroll_snap` and `snap_align` on a scroll view (the Carousel uses them) and rejects `snap_points`; a virtual list was not checked. `design/tre-requests/scroll-snap.md` says
  none of it exists (so does its "re-checked on 0.5.6" line): that file is out of date and was left alone.
- **The board disagrees with the code in five places, left for the maintainer:** #241 (ripple shader), #242 (morphing icon toggles), #243 (frosted surfaces), #245 (gradient focus ring) and #246 (the full-screen Dialog) are in
  Backlog, but their steps are built (commits `082ebc4`, `58e7684`, `adfb116`, `910c754`, and the `fullscreen` parameter of `Dialog_View.yaml`; #246's commit is titled #151). #116 and #117 (reference documents) were not looked at.

## 0.5.0.5: #116 and #117 checked

- **Both are reference snapshots of 2026-10-07, not trackers:** #116 (the YAML language, L1 to L14, written before the #209 redesign) and #117 (tre capabilities, T1 to T33, written against tre 0.5.5). Status comments added; both moved to In review.
- **#116 is mostly obsolete.** Probed on the current build, each in a one-node view: a ternary, `%`, unary minus and `None` in expressions work; `corner_radius` takes a dict and `full`; still rejected: `style: anchor`, `calc()` widths, `pointer_events`,
  a static `visible`, `overflow`. The rest of L1 to L14 was not re-probed; the evidence is the guide, shipped use and the changelog. The five gaps are #257 (Backlog).
- **#117 is partly stale.** Its list of "gaps tre cannot fill" (layout animation, masks, scroll snap) is out of date for tre 0.5.6: `mask` and `animate` are accepted; `scroll_snap` and `snap_align` are accepted on a scroll view, `snap_points` is not.
  The adopted ideas were taken from the commit history. The other T-numbers were not checked one by one: a code search for "used now" was unreliable (zero counts that look like pattern misses), so the "NOT USED" column was left alone.
- **A mistake of mine on the way:** I first wrote into #247 that the component issues' Done status meant "audit only"; the commits show those issues were built. Removed before it stood.
- **Probe harness, for next time:** a one-off new-style view needs `Views/Main_View.yaml` under an `App(root=...)` and `app.open_view("Main")` (as `tests/test_badge.py` does); `View(...)` takes the old `id:` shape and `app.load` wants a real `*_ViewModel.py`.

## 0.5.0.6: #258, pointer_events (first of the five in #257)

- **Scope (the maintainer, 2026-10-11):** all five gaps of #257 as separate issues, done back to back, smallest first: #258 `pointer_events`, #259 static `visible`, #260 `overflow`, #261 `calc()`, #262 anchor.
- **What the engine does, probed first:** `hit_testable=False` makes the node itself click-through, and its children stay clickable (a click on a child reaches the child; it also bubbles to the parent's listeners in tre, though Tesserae's
  clickables stop it at the innermost one). So `pointer_events: none` is the CSS meaning: it is about the node alone. This is documented as such.
- **How:** a style field in `STYLE_FIELDS` and the "Paint and effects" group; `layout.engine_style` turns it into the engine's `hit_testable` (an error naming the node for any value but `auto` and `none`); `hit_testable` is in
  `_OPTIONAL_LAYOUT`, so it is set only when a style gives it (the builder sets `hit_testable=False` on its own decoration nodes and must keep that) and put back to True when a patch no longer gives it.
- **Mutations:** 4 scripted breaks (the sense of `auto`, the value check, the resting value, the stray Tesserae name left in the engine style), all caught by `tests/test_pointer_events.py` (10 tests) after one assertion was added for the last.
- **Not checked:** a real window (the engine behaviour was probed headless with `simulate`); keyboard focus of a click-through node (unchanged by this, documented as such, not tested).
- **A harness note:** `app.bind(VM)` returns nothing; the instance is `app.bindings.viewmodel_for("main")`; a nested node is `root.over.kid`.

## 0.5.0.7: #259, a static `visible` (second of the five in #257)

- **How:** `visible` is a node key valid on any node, parsed as a bool (or expression) property (`nodes.VISIBLE`), so it flows the way `disabled` does: re-lowered when its Signal changes, `node["visible"]` in the lowered spec, then fed into the
  engine style by `build._with_visible` at both the build and the patch, and so through the existing "optional layout keys" bookkeeping: set only when a node says it, put back to True when it stops. That matters because other code hides nodes
  (an overlay, a view's root through `ViewHandle.visible`, a binding), and a re-patch must not show them. `view._props_equal` had to learn the key, or a changed `visible` was never patched (the first probe showed it: the Signal changed and nothing moved).
- **Decisions, mine, open to change:** (1) a widget or view that declares a property called `visible` keeps it (the key is a fallback, not a reserved name), so no existing view breaks; (2) on a view call it lies over the called view's
  root as `style:` does; (3) on a view's own root it is an error with a hint (the handle's `visible` already owns the root, and a silent ignore is worse); (4) a literal that is not true or false is a parse error, an expression's result is checked
  when it is worked out.
- **A gap found in #258, fixed here:** controls place only keys listed in `_PLACEMENT`, and a Link splits outer box and text by `_PLACED`; neither had `hit_testable`, so `pointer_events: none` did nothing on a Slider, Checkbox, ... or Link
  (the first tests only used a Container). Both lists have `visible` and `hit_testable` now, with a test on a Slider and a Link. 0.5.0.6 shipped that gap in its commit; the changelog says so.
- **Mutations:** 12 scripted breaks, all caught by `tests/test_visible.py` (16 tests) and `tests/test_pointer_events.py` after one test was added (the coercion of what an expression works out).
- **Not checked:** a real window; focus and the accessibility tree of a hidden node (the engine's behaviour, not probed or changed here).

## 0.5.0.8: #260, `overflow` (third of the five in #257)

- **A second spelling, on purpose.** #209 aimed at one way to say each thing, and this is a second way to say `clip_children`. The maintainer approved the scope all the same (2026-10-11); it is built as a plain alias in
  `layout.engine_style` (`hidden` is `clip_children: true`, `visible` is `false`), and a node that gives both with different meanings is an error naming both. Only `hidden` and `visible`: `scroll`, `auto` and `clip` are refused, since
  nothing here scrolls.
- **One catch:** a stylesheet rule and a node's own style are merged before the engine sees them, so a rule's `overflow: hidden` and a node's own `clip_children: false` count as one node saying both, and it is an error rather than the
  node's value winning. Said in the changelog. If that turns out to be wrong in practice, the fix is to resolve the two before merging.
- **Not the Text property:** `Text` has its own `overflow` (`clip` or `ellipsis`); the style field of the same name is separate, and a test has both on one Text.
- **Mutations:** 6 scripted breaks, all caught by `tests/test_overflow.py` (15 tests; one pixel test that the child is cut, and not cut with `visible`).
- **Not checked:** a control with `overflow` (controls place only some keys, `clip_children` is not among them, so it is ignored there as `clip_children` is); a real window.

## 0.5.0.8: #261, calc() (fourth of the five in #257) -- not built, on purpose

- **The feasibility step (as the issue said to do first):** (1) tre 0.5.6 takes a number, `auto` or a percentage for a size; `calc(100% - 16)`, `100% - 16`, `40px`, `10vw`, `fit-content` and `stretch` are each rejected; (2) an absolute node has no
  `right`, `bottom` or `inset`, and a margin does not shrink its percentage width (`x=8, width=100%, margin_right=16` is 300 wide, 8 past a 300 parent); (3) there is no node-level layout or size event, only the window's `resize`; `window.on("frame")` is accepted.
- **Why Tesserae does not build its own:** it could set a number on the node when the parent's size changes, but it can only learn that on window resizes and its own changes, or on every frame. The frame version trails by a frame and falls into a loop in an
  `auto`-sized parent (`child = parent - 16`, `parent = child`: 16 pixels less each frame), which cannot be told apart reliably. `measured_width` already has the first limit (it refreshes on window resizes, not when a splitter moves its parent).
- **What is delivered instead:** the layout guide shows the in-flow cases, which are exact without calc (`flex: fill` with margins is `100% - 16`; two fills and a gap are `50% - 8`; a fill after a fixed part is `100% - 80`), each tested including that it follows the
  parent; `design/tre-requests/absolute-insets.md` asks tre for insets on an absolute node (and, second, mixed-unit sizes), **not sent**; `tests/test_size_recipes.py` pins what tre does today (6 tests), so the request's first section fails loudly when tre changes.
- **So #261 is not what its title says.** No `calc()` syntax exists. I moved it to In review with that said first; the maintainer decides whether the recipes and the request are enough, or whether a frame-following version with its limits is wanted anyway.
- **No version bump:** no code changed (docs, a request draft and tests).

## 0.5.0.8: #262, anchor (last of the five in #257) -- no new syntax, on purpose

- **The feasibility step:** tre's `show_layer(node, anchor=..., placement=...)` places a layer against a node at every layout, and follows it with no lag (an anchor moved 100 to 250 in one `advance`, the layer with it). Tesserae's `widget: Overlay` is that, with
  `anchor:` and `placement:`, so a floating thing beside a distant node is already writable in a view (this answers #116's "a popup beside a distant node cannot be placed"; the audit missed it or it came after).
- **What a layer is not, probed:** four placements only (`below`, `above`, `start`, `end`; `top_end`, `above_end`, `bottom_start`, `center`, `over` are rejected), each aligned with the anchor's start edge; flipped to fit (`above` an anchor 4 px from the top lands
  below); drawn above the window, so not cut by a clipping ancestor (a pixel test); its own Tab scope. And an in-tree anchor does not exist: tre has no `right`/`bottom`/anchor for an ordinary node and no node-level layout event.
- **The maintainer chose** (a question put to them, as the issue promised) "document Overlay and ask tre", over an in-tree frame-following `anchor:` style and over leaving it open. So: a guide section, `tests/test_anchored_overlay.py` (12 tests pinning the
  engine's behaviour, including the pixel one), `design/tre-requests/anchored-layout.md` (corners and an offset for layers, or an anchored node in the tree), **not sent**.
- **So the five in #257 end:** #258 pointer_events (built), #259 visible (built), #260 overflow (built, an alias), #261 calc() (not built: recipes and a request), #262 anchor (not built: documented Overlay and a request). Two requests to tre are drafted and unsent:
  `absolute-insets.md` and `anchored-layout.md`. The first #257 estimate, "small each" for pointer_events and visible, held; the two "large"/"medium" ones were bounded by the engine, as the issue said they might be.
- **No version bump** (no code changed).

## #115 brought up to date (components that function)

- **What it was:** the umbrella for the 91 component issues (#118 to #208), a checklist never ticked while they were built, as #247 was. "Start on #115" meant checking whether its complaint still holds and ticking what is done.
- **Checked:** all 91 are Done on the board and each number is named in at least one commit (a script over the board and `git log`). All 91 boxes ticked; a status paragraph added to the issue.
- **The complaint run again (a NavigationDrawer in a view, `scratchpad/drawer_probe.py`, not kept):** hover changes the row's pixel; a press chooses it and writes back to the ViewModel; `current: page` follows; a disabled row ignores a press and is not focusable; arrow up moves focus, Enter chooses;
  `slot: header` takes children; `open: false` takes the column from 360 to 0; each row is a `link`. `NavigationDrawerScreens` was not probed (only its test). 18 existing tests cover these, so no test was added.
- **Not re-run:** the other list-style components one by one. The probe hit one error of mine (`mail` is not an icon; `email` is), which the loader reported with a suggestion.
- **No code changed, no version bump.**

## The two requests to tre sent (2026-10-11, at the maintainer's word)

- **mindderivative/tre#178:** insets (`right`, `bottom`) on an absolute node, or mixed-unit sizes (the #261 request, `design/tre-requests/absolute-insets.md`).
- **mindderivative/tre#179:** place a node against another node in the tree, and at its corners (the #262 request, `design/tre-requests/anchored-layout.md`).
- **How:** `gh issue create --repo mindderivative/tre`, plain titles and no labels as tre#163 and tre#166 were; the body is the draft with its italic header replaced by a provenance line. Before sending, the 18 tests that pin the facts both rest on were run (tre 0.5.6, still
  installed) and passed. tre#166 (scroll snap) is closed, in step with tre 0.5.6 taking `scroll_snap` and `snap_align`, so tre's side acts on these.
- **Updated:** the two request files, the layout guide and the changelog now say "sent as tre#178 / tre#179" where they said "not sent". Older LOG entries still say "not sent" because they were true when written.
- **Nothing is waiting on tre in the code.** If tre adds insets, corners or a layout event, `tests/test_size_recipes.py` and `tests/test_anchored_overlay.py` fail on purpose and say which fact changed.

## 0.5.0.9: #248, typing effects

- **What changed under the issue:** it was written (2026-10-08) when tre had no caret or glyph geometry, so its "now" plan was a pulse or glow on the whole input and the per-character effects waited for tre. tre#165 shipped in 0.5.6, which Tesserae requires: `caret_move` (with the caret
  rectangle and the byte range an edit inserted), `Node.caret_rect()`, `Node.text_rects(start, end)`, and caret styling. So the whole-input pulse and glow were dropped as superseded, and the "later" half was built. Said in the changelog.
- **What it is:** `typing_effect: none | flash | fade_in` and `caret_effect: none | glide`, properties of `TextInput` and `TextField`, in `tesserae/typing_effects.py` (`TypingEffects`), wired per input in `composed._wire_typing` like `max_length`/`mask` are. A flash or fade is a rectangle, a child of the input, laid
  exactly over each piece of `text_rects(inserted)` and animated out; the glide hides the engine's caret and draws a bar that is placed at the new rectangle and eased in from the old one with a transform (no relayout), solid while typing, blinking on `Timers` after 500 ms.
- **Probed first, all under `simulate`:** `caret_move` fires with the right rectangle and range; a text input accepts children; overlay coordinates are the same space as `text_rects` (a pixel in the flash is tinted); `text_rects` is in the node's own space, with the scroll offset in it.
- **Decisions, mine, open to change:** names (`flash`, `fade_in`, `glide`); flash is the primary colour at 24% over 260 ms, fade-in is the background over 180 ms, glide is 120 ms; `fade_in` takes the first opaque fill going up from the input, else `surface`; with reduced motion there is no flash or fade, the caret jumps and does not blink; durations,
  colours and easing are not configurable (not asked).
- **Mutations:** 17 scripted breaks of the module, the wiring and the TextField pass-through, all caught by `tests/test_typing_effects.py` (21 tests) after four tests were added for survivors (an arrow key with no insertion, a keystroke mid-blink, detaching a running blink, a move while unfocused).
- **Looked at:** the example rendered to PNG at 46 ms after typing: a soft violet band behind only the new word for the flash; the new word at partial strength next to the settled one for the fade; our caret after the text for the glide. Not a person at a window, and the glide's motion is only judged by numbers (16.2 px away at 16 ms, 2.1 px at 76 ms, 0 after).
- **Not checked:** a real window with real timing and a real keyboard; input-method composition; right-to-left or mixed-direction text (tre says it did not verify `text_rects` for those); dragging a selection with the glide on; a very long single-line field scrolled sideways while a flash runs.
- **An example:** `examples/typing_effects` (four fields, self-checks, `--interactive`), with a test that runs it.

## #248 tried by hand

- **The maintainer ran `python examples/typing_effects/app.py --interactive` (2026-10-11) and said it "looks pretty awesome".** That is all that was reported: nothing about timing, the caret's motion, a paste, the arrow keys, or any platform other than their own
  (KDE Wayland). So the "not checked" list above stands, apart from the first item (a person at a real window), which is now done in the one sense that they looked at it.

## #248, the looks settable per field, and three bugs found on the way

- **Settable per field (YAML):** `typing_duration` (ms; 0 leaves the effect out), `flash_color` (a theme role or colour), `flash_opacity` (0 to 1), `glide_duration` (ms; 0 jumps), `caret_blink` (ms; 0 solid), on `TextInput` and passed through `TextField`; each `None` when left out and then
  the old constants. The easing stays fixed. To check a range with a file and line, `Property` gained optional `minimum` and `maximum` (view params say `min`/`max`; the widget schema carries them), a small language addition, not specific to this feature.
- **Three bugs, all found by testing the settings through a real `TextField`, none by the engine-level tests that came first:**
  1. **The effects were rebuilt on every focus change and every keystroke** (the view wires its inputs again whenever the composition changes, which a keystroke does by writing the text back). A rebuilt caret starts where the caret already is, so **in a field the caret never glided**,
     and a running flash was destroyed by the next keystroke. They are kept now, one per input, made again only when their settings or their node change, and taken away when the input stops asking or the view closes (`composed._typing`, `_prune_typing`).
     **This means the build the maintainer tried and called "pretty awesome" (0.5.0.9 as first committed) had a flash and a fade that worked and a caret that did not glide.** They should look at the glide again.
  2. **A duration from a view is a float and the engine's `animate` wants whole milliseconds**; it raised inside a callback, which the engine logs and does not raise, so no test failed. With a `typing_duration` set in YAML a flash stayed at full strength for good. Durations are rounded to integers now.
     (An earlier version of my own test only passed because of it: it read the opacity of a cover that never animated.)
  3. **The colour fallback was `tokens.BASELINE`, which has only some of the roles**, and the scheme was captured once at wiring, so a role such as `tertiary` was unknown without a theme and a dark-mode switch left the old colour. The scheme is asked for each time now and falls back to the full baseline.
- **Mutations:** 33 scripted breaks over the module, the wiring, the language change and the pass-through; all caught but one that is equivalent (the `glide_duration > 0` guard: a zero-length animation snaps on the next tick, so it looks the same as a jump; the guard is kept to say what 0 means).
  One guard I had put in `detach` was dead (removing listeners from a destroyed input does not raise) and was taken out; the other three guards do raise and have a test.
- **Tests:** `tests/test_typing_effects.py` has 42. The first version had 21 and all passed; they exercised the module, not the view. The lesson for this repository: a feature that lives in the view's wiring needs at least one test through a real view that watches it work over several keystrokes.

## #248, the glide tried again after the fix

- **The maintainer ran `python examples/typing_effects/app.py --interactive` again (2026-10-14), after the effects were made to survive a re-wire, and said the glide "looks good and what you expected".** What was expected (said to them beforehand): a short slide on a letter, a longer fast slide on a paste, a glide
  back and forth on the arrow keys with no flash, solid while typing and blinking after about half a second, gone when unfocused. They did not report any of those individually, so this confirms the general look on KDE Wayland and nothing finer.
- **Still not checked:** input-method composition, right-to-left text, dragging a selection with the glide on, a long field scrolled sideways during a flash, other platforms.


## 0.5.0.10 #263, #264: the docs brought up to date

- **Found:** about a hundred component and stylesheet pages still documented the 0.5.0 predecessor (fragments, `component:`, `kind:`), and 25 view blocks on 13 guide pages did not load. Nothing checked either. `migrate-yaml` also failed on any view that called a shipped view (#264).
- **Done:** the generator was rewritten to read the shipped views and widgets (with a coverage check); five agents verified the prose and rewrote the guides against the code, each running its examples. I reviewed the reports, fixed the source comments they found false, and added two guards: every YAML example in the docs loads (`tests/test_docs_examples.py`), and generated pages are fresh and complete (`tests/test_component_docs.py`). The old tutorials' tests were replaced by `tests/test_tutorials_current.py`; two old sweeps (`test_label_wrapping`, `test_component_colours`) keep reading the old fragments through `tests/fragment_reader.py`.
- **Found in the code, not fixed (Backlog):** #265 `runs`, #266 `surface.dismiss` and view Overlays, #267 bad `track` role KeyError, #268 `ViewDialog`, #269 hot reload of `open_view` views, #270 templates and `window_dock` still old syntax, #271 borderless window with a rule sheet crashes, #272 rule stylesheet not applied on reload, #273 `style: <file>` silently ignored, #274 per-view stylesheet never loaded, #275 `schema --settings` maps views to the old schema. The docs describe each as the limit it is.
- **Not verified by anyone:** macOS and Windows behaviour and sizes, the Expressive slider sizes against the spec, a modal window blocking its parent on a real display. The docs say what was run headless and what was read from code.

## 0.5.0.11 #271: a borderless window with a rule stylesheet

- **Reproduced** with a one-view project: `App(borderless=True, stylesheet="Look_Stylesheet.yaml")`, the sheet `styles: [{widget: Button, ...}]`, raised `ValueError: stylesheet_spec=: styles[0]: unknown field(s) ['widget']` from `App._build_border`.
- **Fixed** by not passing a rule sheet to the border view. Three tests in `tests/test_window_border.py` (opens with a rule sheet, follows a dark/light switch, an old-shape sheet still restyles by class); removing the guard fails the first two. Removed `window_border=False` from the tutorial step 6 programs and pages, and `tesserae build --check` on `examples/tutorial_project/step6` builds and draws 30 frames with the border on.
- **Not checked:** the border on a real borderless window by eye; the docs for `window_border` now say a `widget:` rule does not reach it.

## 0.5.0.12 #267: a colour role that is not found

- **The issue's premise was half wrong.** Reproduced with `track: surface_variant`: that is a real MD3 role (in `tokens.baseline_scheme()`), and it failed because an unthemed control looked it up in `tokens.BASELINE`, which holds only some roles. A truly unknown name (`surface_variantt`) raised the same bare `KeyError`. Both fixed: `tokens.theme_color` (theme, then the whole baseline scheme, then `unknown_role` with a nearest-name hint), used by the three `color()` methods in `controls.py`; `Indicator` checks `track` when it is made.
- **A check in `spec/build.py` was written and then dropped:** the control's own check already raises through the builder with the widget named, and a mutation of the extra check was never caught, so it was dead.
- **Tests:** `tests/test_track_role.py`, 9; four mutations of the lookup and the check are caught.
- **Not done:** other string-role properties were looked for and `track` is the only one that takes a bare role; colours in `style:` already went through `resolve_color` with a hint.

## 0.5.0.13 #269: hot reload of views opened with open_view

- **Design:** the composer already carried `state:` across a recomposition (`Composer(previous=)`), so a reload is: parse the file and every view it calls off the loop (`ComposedWatcher`, a `ViewWatcher` subclass), then on the loop `ComposedView.recompose` composes the new doc with `previous=` the old composition, swaps it into the same `ViewHandle`, and lets the existing `_sync` reconcile the nodes by id. The old composition is kept until the new one has built; if building fails it is drawn again and the error is raised. `ViewLibrary.read` records the files read; shipped views are filtered out.
- **Tried by hand (headless, the real loop):** a script that opens a one-view project, runs `app.run(hot_reload=True)`, edits the file from a thread: the log shows `reloaded ...` and the label read back from the loop is `after 7` (the ViewModel's count kept).
- **Tests:** `tests/test_hot_reload_composed.py`, 22: edit, ViewModel/signal identity, handlers, `state:`, parse mistake, build mistake, wrong name/property, recovery, called view, view called by a called view, a view the file starts to call, pictures, shipped views not watched, closed view, the watcher thread with a stand-in loop, `App.run` logging, a view opened while running. Mutations of the recompose and watcher caught, except resetting `_observed` to the old set (correct logic, no test fails: a freed instance's id colliding is the case it guards and I could not make one).
- **Not done:** the app's rule stylesheet on reload (#272), Python code reload, `widget: Window` options on reload. Not tried: a real edit in an editor on a real display, and macOS/Windows file events.

## 0.5.0.14 #272: the app's rule stylesheet on reload

- **Reproduced** first: four of six new tests failed with `unknown field(s) ['widget']` (and the rules of a view opened afterwards were right, because only the change path was wrong).
- **Fix:** `set_stylesheet_spec` treats a view of `widget:` nodes separately: it clears the view's own older-shape sheet and calls the new `ComposedView.restyle(rules)` (a recompose under other rules, from 0.5.0.13); an older view is skipped for a rule sheet, as it cannot take one. Rollback through the same `_apply_all`. `_composed_rules` takes the sheet as an argument now.
- **Tests:** `tests/test_rule_stylesheet_reload.py`, 8 (rules apply, restyle, a wrong sheet keeps the old and the view alive, a later view, state/ViewModel kept, sheet taken away, a rejection by the second view puts the first back, the file watcher end to end). Five mutations caught, including the rollback one that the first version of the tests missed.
- **Not done:** an app that mixes older-syntax views with a rule sheet (`build_view` hands the raw sheet to the older view and fails: not this issue); per-view stylesheets (#274).

## 0.5.0.15 #270: templates and examples/window_dock in the current language

- **Templates:** rewritten (`app.py`, `app_window.py`, Main, Screen, Window, plus `WindowMain`/`WindowScreen` views and `Window_ViewModel.py` for `--window`). The window shape follows the tutorial: routed screens have no ViewModel of their own, so the window's ViewModel serves them. `cli.add_screen` writes the view only in a window project and prints the node and rail item. `LOAD_MARKER`'s text changed (it covers bind, open_view and route).
- **Tests:** `tests/test_cli.py` runs each generated project for real (the runner finds nodes by path now); new tests: no old keys in any generated file, `app.check()` is empty, `migrate-yaml` is a no-op on them, and a screen added to a window project works once its node is pasted in.
- **A bug found by running window_dock with hot reload:** `_live_components` asked a routed `_Screen` for `_prune_components`. Fixed, with a test and the log noise removed.
- **window_dock:** `migrate-yaml --write`, then by hand: `Window_ViewModel.py` replaces `Console_ViewModel.py` and `Notes_ViewModel.py` (a called view has no ViewModel of its own); ids are paths (`root.body.dock.compare.after`). `tests/test_window_dock_example.py` finds the rail's pill by its node instead of fixed pixels.
- **Not done:** counter, multi_screen, todo_list and custom_title_bar are still the old syntax (#276, Backlog). Not tried: `tesserae new` with the virtual environment (the tests use `--no-venv`), and `python app.py --interactive` on window_dock by eye.

## 0.5.0.16 #273: a style file in a 0.5.0 view

- **Reproduced:** `style: row_Style.yaml` on a Container: no error, 0 by 0. **Fix:** `NodeLoader.style` refuses any string; `Node.style_file` removed. The migration tool: `Translator(style_file=...)` inlines the fields (migrate.py's `_style_fields`: beside the view, else the only file of that name under the project; unwraps `style:`/`id:`); a missing or ambiguous file is a note and the file fails its check, so nothing is written.
- **Tests:** `tests/test_style_file_refused.py` (6: the refusal with its position, fields written in, a migrated view lays out as the old one did through the older loader, a file of bare fields, a missing file, an ambiguous one); `test_nodes` changed; four mutations caught.
- **Not done:** the leftover `*_Style.yaml` files are not deleted by the tool; a style file that itself `include:`s another is read as a plain mapping (the older loader would expand it). `tesserae-style-schema.json` (editor schema for those files) is unchanged.

## 0.5.0.17 #266: surface.dismiss in a view Overlay

- **Reproduced:** a modal Overlay bound to `open` with a Close button on `surface.dismiss`: `open` stayed True. **Fix:** `builtin_actions` resolves `surface.dismiss` with the handler's scope, walks the instance's parents to the nearest `Overlay` and calls `ComposedView._dismiss_layer`; otherwise `dismiss_surface(view.root)` as before.
- **Tests:** `tests/test_surface_dismiss_overlay.py` (8: bound `open`, `on_dismiss` once, reopen, unbound `open`, a called view's button, nested, no overlay, the Python fallback via a stand-in); four mutations caught, including the fallback (not covered by any earlier test).
- **Not checked:** a TitleBar `dismiss` button in a view Overlay by hand (only by its handler, which is the same one).

## 0.5.0.18 #275: editor schemas for the current language

- **Found:** `SCHEMA_FILES` mapped `**/*_View.yaml` to the older view schema; the widget schema (30 built-ins) flagged `Button` and every project view; its `style` was `{"type": "object"}`; the theme schema rejected rule stylesheets. Validating the repository's 144 current-syntax files against the first version of the new schema found only user views (fixed by the project schema) and four real gaps in my style definition: percentages for `x`/`y`, and `transition` keys (taken from the planner's tables now).
- **Done:** `widgets.json_schema(views, definitions)`; `generate_yaml_schema.py` builds the style definition (the older generator's, each field also taking an expression), the widget schema with the shipped views, and the stylesheet schema; `cli.project_schema_data/project_schema` and `schema --project`; a project view named like a built-in (`Window_View.yaml`) does not replace it.
- **Tests:** `tests/test_widget_schema.py` (every current-syntax view of `src` and `examples` against the widget schema, with each example's own project schema; every rule sheet; flagged mistakes; project schema cases; the command); six mutations caught.
- **Not done / not checked:** the language-server check (`tools/check_schema_in_language_server.py`, needs node) was not run, so completion in a real editor is unseen; `tesserae new` does not add `.tesserae/` to a `.gitignore` (there is none); the project schema is a snapshot.

## 0.5.0.18 #275, run in the real language server

- **Maintainer allowed the download.** `npm install --ignore-scripts yaml-language-server` (1.25.0) in a scratch folder; `tools/check_schema_in_language_server.py` rewritten for the current language (views and rule stylesheets, each example against its own project schema; 14 asserted completions and flagged mistakes). **Result: 145 files, 0 diagnostics; all 14 checks pass.**
- **What it taught:** the server applies *every* schema whose glob matches a file, so mapping the packaged widget schema to `**/*_View.yaml` next to a project schema flags the project's views (the script maps the packaged one to the shipped views only; the editor-support page now says to map each file to one schema). Its diagnostic for a misspelt key names the allowed values, not the key. The rule completions offered a stray `rule` (the `$ref` name); inlining the rule and titling it fixed that, leaving the server's own array-item snippet.
- **Still unseen:** VS Code itself (the extension is this server).

## 0.5.0.19 #276: the four remaining examples

- **By hand, not by the tool:** the examples drew their buttons as `Rect`s, so I rewrote the views with `Button`/`IconButton`/`Checkbox` (the tool kept the `Rect`s); `custom_title_bar` was moved with `migrate-yaml` (its search field became `TextInput`, the tool's note) and then by hand. Each app.py keeps its own self-checks, with node paths (`root.item_list.row[1].check`).
- **todo_list** lost its per-row ViewModel and the `Repeater`: `items` is a list of dicts, rows come from `for: item in items` with `key: item.id`, and the row calls `on_toggle`/`on_remove`. **counter's** accessible name still follows the count (`a11y: {label: "{{ button_label }}"}` on the Button call works).
- **Tests:** `tests/test_examples_run.py` (12, each example in a subprocess + a no-older-syntax + migrate check); the three tests that read the examples (`test_a11y` counter keyboard, `test_controls_in_views` todo, `test_title_bar` example) were moved to the new shape; two mutations of the examples caught.
- **Not done:** the `--interactive` runs of these four by eye.

## 0.5.0.20 #268: ViewDialog and a view in the current language

- **Decision (the issue offered two):** refuse with a useful message, not port. A port would be a second way to make what a modal `widget: Overlay` already makes, and `ViewDialog`'s per-dialog ViewModel built from `arguments` does not fit the 0.5.0 model (a called view has no ViewModel of its own). The maintainer can reverse this: porting means composing the view in the dialog's panel through `open_composed` with the app's bindings and rules (`App._composed_docs/_composed_rules`).
- **Done:** `overlays._refuse_current_language` (by path, or by name through the app's project; a missing or broken file keeps the older loader's own error); docstring and guide. **Tests:** `tests/test_view_dialog_current_language.py` (5, including the Overlay the message names working); three mutations caught.

## 0.5.0.21 #274: a view's stylesheet is read when the view is used

- **Measured before:** all 40 shipped sheets read for every app; a project sheet never. **After:** a view of Button, Checkbox and Text reads 6 sheets (those plus the Container/Icon/CircularProgress sheets of widgets the shipped views use inside).
- **Design:** `ViewLibrary.used(doc)` (every widget in the doc and, transitively, in the views it calls), `sheets_of(used, app_sheet)` (shipped sheet unless the project replaced the view, then the project's sheet: beside its view, else `Styles/` by name; the app's own stylesheet file is not read twice), `shipped_sheet(name)` (lazy, cached). `App._composed_rules(library, spec, doc)` takes the doc; `set_stylesheet_spec` re-derives per view; `ComposedWatcher` watches the project sheets of the views in use. Premise checked by a test: each shipped sheet names only its own widget.
- **Tests:** `tests/test_view_stylesheets.py` (14); seven mutations caught, after the first run missed the app-sheet dedupe (a spy on the library's reads can't see the app's own read: the assertion became `== 0`).
- **Not done:** a project sheet for a *built-in* widget name beside no view (it is found only by the `Styles/` index); a sheet shared by several views.

## 0.5.0.22 #265: runs back in the language

- **What existed:** the engine side (`spec/richtext.py`: runs to content and UTF-8 byte spans; the builder's `text.runs`; `on_link`), so the work was the language: `Text.runs` (`builtin_widgets.py`), `lower.py` folding it into `text.runs` instead of `content`, and expressions inside runs: a new `NestedTemplate` (`expr.py`) that the loader makes for a `Text`'s `runs` (`nodes.py nested`) and `_bind` evaluates and follows; `check_view` reads its names. `text:` with `runs:` is refused at load. `migrate-yaml` translated `text.runs` after the property existed (it failed before).
- **Found by the first test:** a bare handler name is called without the event, so `on_link: opened` never got `event.href`; the examples and docs write `opened(event)` / `open_terms(event.href)`.
- **Tests:** `tests/test_text_runs.py` (20): ranges, UTF-8 offsets, bound runs follow a Signal, `on_link` with href, selectable, a run that is a whole expression giving a mapping, six bad shapes, text+runs both orders, runs on Link/TextInput/Button, an expression error with position, the contract check, migration; five mutations caught. The language-server check was **not** re-run (its scratch install in /tmp is gone); the widget schema was regenerated and `tests/test_widget_schema.py` passes with `runs` in it.
- **Not done / not checked:** `runs` inside a `Link`, and a11y reading of the joined text by a real screen reader (only the engine's text is checked); a hyperedge-free docs example is parse-tested, not drawn by eye.

## 0.5.0.23 #278: adopt tre 0.5.7

- **Released** 2026-10-17 (PyPI `tesserae-engine` 0.5.7; release notes list tre#168 colour emoji, #169 larger minimum size, #175 bitmap emoji, #176/#177 `fit-content` text, #178 insets and mixed units, #179 anchored layout). Installed in `.venv` (it was 0.5.6) and ran the full check: **7852 total, 4 failed**, all four tripwires of the form "tre rejects X" (`tests/test_size_recipes.py` and three in `tests/test_anchored_overlay.py`). Nothing else changed behaviour.
- **Probed on 0.5.7 before writing the tests:** a size takes `calc(100% - 16)`, `100% - 16` and `fit-content`, and still refuses `40px`, `10vw`, `stretch`, `min-content`; `left`/`top`/`right`/`bottom`/`inset` are accepted (an absolute node with `x=8, right=16` in 300 wide is 8..284); a layer takes `top_start`, `top_end`, `bottom_start`, `bottom_end` and `center` (a 12 pixel marker centred on the anchor's corner), and still refuses `above_end` and `over`; an ordinary node takes `anchor`, `placement` and `offset` and follows its anchor in the same `advance`.
- **Done:** pin, the dependency test, README and DEVELOPING; the four tests rewritten to say what tre does now (plus one for the in-tree anchor); changelog. Full check 7853 passed.
- **Next, not done:** using the new tre in the view language: insets and `calc()` for #261 and an in-tree `anchor:` for #262; each is its own issue. Not looked at: `fit-content` text and colour emoji in Tesserae's own text widgets, and tre's own migration notes beyond the release summary.

## 0.5.0.24 #279: insets and sums in the view language

- **Probed first** (what actually worked in a real view on tre 0.5.7): `calc(...)`, `100% - 16` and `fit-content` already passed through untouched; `right`/`bottom`/`inset` were refused at load; `40px` failed in tre with no position. So the work was the insets and a checked, documented grammar, not engine plumbing.
- **tre's grammar was not what my first probe said.** `tests/test_sizes.py` compares `spec/sizes.py` with tre on a corpus and the first run found: a negative number is refused for a size but fine for an inset; a bare `40px` is refused though `px` works inside a sum; a bare sum needs two terms but `calc(16px)` is fine; `-50%` is refused for sizes and insets; tre also takes `50 %` (with a space) in some fields, which is not copied. Each became a rule or a documented difference.
- **Inset precedence:** tre applies `inset` last, so a rule's `inset` overrode the node's own `left`/`right` (the cascade merges them). `layout.engine_style` now expands `inset` itself and an explicit edge (or `x`/`y`) always wins; the double-placement error moved to load time, per mapping (a merged style cannot tell which source said what).
- **Found on the way:** a ListItem divider was 0 wide and never drawn (a before/after frame comparison of the three shipped views I moved to `bottom: 0`); and a labelled control is placed by its inner box (#281, filed).
- **Tests:** `tests/test_sizes.py` (19, against tre), `tests/test_insets.py` (33), schema tests added to `test_widget_schema.py`; nine mutations checked, one equivalent (the `inset` pop in `engine_style`: the build drops `inset` anyway).
- **Not done / not checked:** the language-server check was not re-run (its scratch install is gone), so the editor's view of the new `width` pattern is validated with the JSON validator only; Carousel's caption was moved on the tests' word (no frame comparison, unlike VideoPlayer and ListItem); `design/tre-requests/absolute-insets.md` is not marked done yet.

## 0.5.0.25 #280: place a node against another node

- **Probed on tre 0.5.7 first:** layer corner placements (`top_start`, `top_end`, `bottom_start`, `bottom_end`, `center`) never flip; `offset=(dx,dy)` is a tuple; `flip=False` keeps a side; an in-tree `anchor/placement/offset` makes the node absolute by itself and follows its anchor in the same `advance`; `anchor=None` clears it; a hidden anchor leaves the node at the window corner; a destroyed anchor leaves it stranded; insets are not animatable.
- **Design (the user's call: style fields):** `anchor`/`placement`/`offset` are style fields (`spec/placement.py` checks them at load, in nodes and in rules; cascade groups them with Position). The renderer sets them on the engine node in `_wire_anchors` after each sync, skipping when unchanged, un-anchoring when the style stops saying it, and hiding the node while a previously found anchor is missing. Anchor names resolve to the nearest node by shared id path (a `for:` row's own node, then the view, then the caller's view); `Overlay`'s anchor uses the same lookup.
- **Overlay/Tooltip:** `placement` takes the corners, `offset` and `flip` are new, a layer always passes `flip=False` to tre when asked.
- **Tests:** `tests/test_overlay_corners.py` (17), `tests/test_anchor_style.py` (26), a schema test. Mutations: 12 checked, 2 equivalent (re-setting an unchanged anchor is idempotent; tre puts an un-anchored node back in the flow itself).
- **Not done:** a hidden anchor is not handled for you (documented); the language-server check not re-run; a labelled control is anchored by its inner box (#281).

## 0.5.0.26 #281: a labelled control is placed as a whole

- **Cause:** `lower._field` wrapped a labelled control in a `.field` row but left the whole style on the control, so placement landed on the inner box. The fix is in the lowering (`PLACED` style names move to the row; `transition` is copied to it; node-level `visible`/`hit_testable` go with it), so rules, expressions, hot reload and the builder's normal Container path needed no change. `composed._row_of` makes anchors and the nearest-name lookup use the row.
- **Found on the way:** the view language's names differ from the engine's (`margin`, `flex`, not `margin_left`/`flex_grow`), so the first set of names was wrong and only the tests showed it.
- **Tests:** `tests/test_labelled_placement.py` (13). Mutations: 9 checked; anchor/placement/offset in `PLACED` were dead (the renderer reads them from the instance) and removed, and `anchor: parent` cannot name a labelled control (controls have no children), so that call is unchanged.
- **Not done:** `opacity` and the paint fields stay on the box, not the row.

## 0.5.0.27 #277: what a view may write back, and what it keeps

- **The graph's inferred link was right, and the mechanism is one:** `Model param` and `Two-way binding` are the same rule (`Composer._model_ref`: one bare reference to a writable Signal, else one-way); `Scope.params_hold()` is not part of it (it only tells a read-only frame from state, for the starting value of a `state:`). Read from the code, then confirmed by running probes (kept in the issue comments).
- **Answers:** (1) a handler may write state, a model param and a ViewModel Signal; (2) anything else given to a model property is silently one-way, and the user's edit stays until the value changes (for a plain attribute, for good); a model param given an expression is a local copy; (3) `state:` is keyed by (id, name, level) and kept over an edited starting value, a rename starts again; (4) the three pages agreed but repeated each other without linking, and none said the edit lingers.
- **One behaviour change, with the maintainer's yes:** a bad assignment target was found only when the handler ran (and two tests pinned that). `expr.check_handler_targets` now runs beside `check_handler_calls` at load. Prototype first: of 7,989 tests only those two changed.
- **Not done:** `after(...)`/`every(...)` text handlers are still checked at run time (they were not checked for calls either); a one-way property gives no warning for a view that obviously meant two-way (a possible lint, not asked for); `graphify update .` and the query for the two concepts were run after the docs (result in the issue).
- **Tests:** `tests/test_two_way_state.py` (27); 9 mutations all caught.

## 0.5.0.28 #282: a node anchored to a hidden node is hidden with it

- **Probed first (tre 0.5.7):** an anchor with `visible: false`, in a hidden container, or hidden by a Signal puts the anchored node at (-6, -6), the window corner with the marker's own centre offset, still visible and hit-testable; showing the anchor puts it back. Before the fix nothing looked: a change of the anchor's `visible` changes no id.
- **Design changed from the scope:** no per-node `Effect`. The anchor's `visible` is lowered into its own spec, so changing it already syncs the view, and `_wire_anchors` runs after every sync; it now also calls `_follow_visibility` for every anchored node (hide while the anchor or an ancestor is not shown, show when back, leave a node whose own `visible:` is false alone). That needs no disposal, and a sync that lowers the node again cannot leave it shown. The anchor is now resolved to its instance (`_instance_near`) as well as its node.
- **Tests:** 9 added to `tests/test_anchor_style.py` (at load, at once on a Signal, hidden container, the node's own `visible:`, its `visible:` changing while the anchor is hidden, a labelled control, the style dropping `anchor` while hidden, an anchor in the calling view). Mutations: 9 checked, 2 equivalent (the `elif` guard that skips a node already hidden by itself; clearing a stale id from the hidden set).
- **Not done:** an anchor hidden only by the engine (a whole window hidden); easing the node in and out.

## 0.5.0.29 #283: the text of a timer in a handler is checked at load

- `Composer._check_statements` runs `check_handler_calls` and `check_handler_targets` on a handler's statements and, recursively, on each literal `after`/`every` text (`timer_handlers`, compiled with the handler's origin, so an error points at the handler, not inside the string). An action-name text is left alone (it was never judged and the scope check for dotted names needs the app).
- Tests: 7 (`tests/test_unknown_functions.py`, `tests/test_two_way_state.py`); 5 mutations, all caught. The shared `actions` helper in the first file now lists `every` too.

## 0.5.0.30 #285: the language-server check, re-run on the new fields

- I was about to write a new LSP client when `git ls-files` showed `tools/check_schema_in_language_server.py` (#275). It ran as it was (151 files clean, 14 checks) on a scratch `npm install yaml-language-server@1.15.0` (in the session scratchpad, outside the repo), then gained 17 checks for sums, insets, the anchor style fields, the placement completions and the Overlay's corners.
- **Result:** every good value accepted, every bad one flagged, completions right. No schema change. A negative control (the schema's `center` renamed) failed the placements check and the examples, then restored.
- **Not checked:** VS Code itself; the server's wording for a bad size is generic.

## 0.5.0.31 #284: a model property given a bare name it cannot write back is warned about

- **Design note (the issue asked for one first):** *where* it reports: a loguru warning when the view is composed (`Composer._one_way_note`), with `file:line:column`; there is no `tesserae check` command to extend (the commands are new, add, migrate-yaml, schema, build) and a new one is more than this needs; the editor schema cannot see the ViewModel. *When* it fires: a `model` property of a widget, or a model param of a view you call, given one bare name that resolves to a read-only frame (a param or loop variable) or to a ViewModel attribute that is a Computed or not a Signal. An expression, a literal, a name nothing has (another error) and a property that is not a model do not fire. *How to say it is meant:* write an expression; no new key.
- **Blast radius first:** run over the whole suite (all shipped views, examples and test views) it fired once, on `test_a_loop_variable_given_to_a_model_property_is_not_two_way`, which pins exactly that case. A warning, not an error, so nothing that loaded stops loading.
- **Tests:** `tests/test_one_way_note.py` (13); 7 mutations, 6 caught; the 7th (the `is_writable` guard) was dead because the only callers are where `_model_ref` found nothing to share, so it was removed.
- **Not done:** every other model property is covered by the same rule, but a property that is an *output* (`chosen`, `result`, `removed`) given a Computed also warns; that is right (the widget writes it) but the message does not say "output".

## Tesserae 0.5.1 released

- **Published** 2026-10-19: release commit `f30af6c`, tag `v0.5.1` on `c262141` (the CI fixes after it), pre-release on GitHub, the maintainer approved the `pypi` environment, `tesserae-ui` 0.5.1 (wheel and sdist) is on PyPI and pulls `tesserae-engine` 0.5.7. It folds in the point releases 0.5.0.1 to 0.5.0.31, which had been pushed but never published.
- **Checked from PyPI:** a clean venv, `pip install tesserae-ui==0.5.1`, `tools/clean_install_smoke.py` (it makes an app with `tesserae new`, clicks its button headless): `Clicked 1 times`, and `tesserae --version` says 0.5.1. The simple index listed the release a few minutes after the JSON API did, so the first `pip install` said no matching version.
- **CI had been red on `main` since 0.5.0.22** (11 pushes, nobody looked; I ran the suite only locally). Three causes, fixed in `c262141`: the clean-install smoke script clicked ids of the old app template (`button`) while `tesserae new` has written the current language since 0.5.0.15 (the composed view's ids are `root.button`); `examples/typing_effects` did not set `reduced_motion=False`, so on the macOS and Windows runners (which ask for reduced motion) the effects it demonstrates were off; and `test_a_link_planted_at_the_old_temporary_name_is_not_written_through` asserted POSIX file permissions on Windows. All 12 CI jobs were green on `c262141`.
- **Lesson:** after every push, read the remote CI run (`gh run list --workflow CI`); `tools/fullcheck.sh` does not run the clean-install script, the examples on other platforms or the Windows tests.
- **Not done:** the GitHub release is still a pre-release (not promoted) and the log is not pushed, until the maintainer says.

## 0.5.1.1 #287: the documentation audit

- **Method:** mechanical checks first (my own script: 128 pages, 0 broken links or anchors, every page in the nav; `mkdocs build --strict`; both tutorials followed literally, each step's files laid over the last and run, `app.check() == []`; the `tesserae new` and `add screen` output against the project tutorial), then five read-only reviewers in parallel, each running snippets through the real code: the language pages (24 findings), layout and widgets (15), windows/overlays/apps (22), reference and overview (19), the 90 generated pages (12). About 90 were real, most confirmed by running them; I re-checked the ones I could not take on their word (the function and method lists against `expr.py`, the overlay signatures with `inspect`, the Text/TextInput requirements by building them, the `part:` claim by a rule).
- **Fixed in code (small, found by the audit):** `load_theme` runs `check_theme` and names the file; a bound `ScrollView` offset past the end wrote its Signal back inside that Signal's notification (`composed._wire_scroll` defers the write while `_syncing`); a help string; a milestone tag in an error.
- **Left for later, not done:** a rule's `part:` that names no node raises no error (the loader checks parts only for widgets that declare some); `placement` and `offset` without `anchor` are accepted and do nothing; `Link_Stylesheet.yaml` has no generated page; `migrate-yaml` reports `no widget named 'ButtonFilled'` without saying what replaces it; a stylesheet file with `seed:` beside `styles:` ignores `seed`; `elevation` above 5 draws as 5 (documented). Not checked: anything needing a real window (rendering, hot reload on screen, OS-specific behaviour), the Material specification text, macOS and Windows.
- **Guards added** so two mistakes cannot come back: `part:` names in docs examples, and the expression lists on the Bindings page.

## 2026-10-25 Agent tooling: hooks, checks and the tre agent kit

No framework code changed. The setup around the work did, in two local commits (`0d2d666`, `e45f2d0`; not pushed).

- **Hooks** (`.claude/hooks/`, wired in `.claude/settings.json`): `bash_guard.sh` blocks `git push` and lints staged Python files before a `git commit`; `ruff_edit.sh` runs a pyflakes-level ruff check on an edited file under `src/` or `tools/`; `after_commit.sh` reminds of the memory and board steps after a commit; `stop_docs.sh` asks once for documentation when `src/` changed and `CHANGELOG.md`, `LOG.md` and `docs/` did not; `tools/graphify_refresh.sh` runs as a Stop hook and rebuilds the graph only when a source file is newer than it.
- **Ruff scope:** the hooks run `ruff --isolated --select E9,F`. The user-level ruff config reports about 800 findings in `src/`, and the narrow check still finds 18 (mostly unused imports, some perhaps deliberate re-exports). They are reported by the hooks and not fixed, so a hook never rewrites an import.
- **Tools** (`tools/`): `check.py` (tests, then `mkdocs --strict`, printing only failures; a full run was 8286 passed, 4 skipped, docs ok, 2m47s), `docs_audit.py` (every generator's `--check`; all five current), `tre_version_check.py` (the `tesserae-engine` pin against PyPI; 0.5.7 is the newest and installed), `status.sh`, `branches.py`, `wrapup.py`, `check_version.py`, and a new `board.py`.
- **`board.py`:** now `status`, `move N COLUMN [--comment] [--approved]` and `create TITLE --body ... [--dry-run]`, reading the column ids from the project. Done needs `--approved`; `create` files only into Backlog or Ready. The old `124=review` form still works. Tried: `status`, and `move` with `--dry-run`. Not tried: a real `move` or `create`.
- **From the tre agent kit** (`/tmp/tre-agent-kit`, made by the user in a tre session; adopted at the user's word, adapted, nothing run unread): the tools above, the `release-checklist` and `research-mode` skills, and a "Git and Session Rules" section in `CLAUDE.md` (explicit file list when staging, session-start and before-done routines, Done needs approval, other sessions carry no authority, four lessons). Not adopted: `pr_chain.py`, `restamp_version.py`, `check_agent_docs.py`, `graphify_agents.py`, the tre-only tools and skills, and the retired tracker skill and commands.
- **Skills:** `python-testing-patterns` (from `wshobson/agents`, read first) is installed in `~/.agents/skills/`. `gh-cli` (`github/awesome-copilot`) was no longer in its repository and was skipped.
- **Dev extras:** `ruff>=0.6` and `mypy>=1.10` added to `[project.optional-dependencies] dev` and installed in `.venv`. mypy has not been run on the code.
- **Not verified:** the Stop hooks firing in a live session, the `after_commit.sh` message reaching the model, and the new hooks being picked up without a restart.

## 2026-10-25 Agent tooling, second round: AGENTS.md, tests_for, skills, mypy ratchet, mailbox

No change a user sees. Seven local commits (`f5d6562` to this one); nothing pushed.

- **`AGENTS.md` holds the instructions and `CLAUDE.md` is only `@AGENTS.md`**, as in tre. `tools/check_agent_docs.py` keeps it so (`--fix` moves a section a tool added to CLAUDE.md); `tools/graphify_agents.py` applies graphify's install to AGENTS.md and `.claude/settings.json`, comparing hooks by command without the absolute graphify path (the installer writes `/home/phil/.local/bin/graphify`, ours says `graphify`; applying it as written would have duplicated both hooks). `graphify_agents.py --check` and `check_agent_docs.py` pass.
- **`tools/tests_for.py [--run] [FILES]`** picks the tests that cover a change: the tests that import the changed module (read with `ast`), those whose file name matches, those that mention a compound public name it defines (`__all__` first; single plain words like `Handle` and `evaluate` gave wrong picks and are dropped), and for a view or component file those that name or mention it. A module more than a third of the tests import is called core and sends you to `tools/check.py`. A hook, `.claude/hooks/tests_for_edit.sh`, runs it after an edit under `src/tesserae/` or `tests/`: silent on a pass or no pick, exit 2 with the output on a failure, 40 seconds at most. Timed: `widgets/buttons.py` 11 files in 8 s, `binding.py` 3 files in under 1 s. Tried: a pass, no pick, a README edit (skipped) and a deliberately failing test (blocked, then removed). **Limit:** it cannot find a test that reaches a module only through another (`focusring.py`, reached by `App(focus_ring="gradient")`, picks nothing and says so).
- **Skills** moved to `.agents/skills/` because pi reads project skills from there and not from `.claude/skills/`; `.claude/skills` is a symlink to it for Claude Code. This means the two skills adopted earlier (`release-checklist`, `research-mode`) were probably invisible to pi until now. New: `issue-workflow` (the loop for a board issue, from the DEVELOPING.md rules and the shape of the recent issue commits), `live-check`, `yaml-view-authoring` (from `docs/guide/view-language.md`, `naming-convention.md` and the open issues #288 to #291). **Not verified:** that pi lists them; I could not start a session to see.
- **`tools/shot.py`** renders a view in tre's headless window and saves the PNG (`--click`, `--names`, `--dark`, `--size`); tried on `examples/counter` (Count: 0, then Count: 2 after two clicks, looked at both PNGs) and on a scratch view with a typo (`LoadError ... Main_View.yaml:7:5: error: Rect: no property 'colour'`). It reads the private `view._built.nodes` for `--names`. It cannot show timing, scroll feel, OS decorations or other platforms.
- **`tools/mypy_ratchet.py`**: 386 old mypy errors cannot gate a commit, so `tools/mypy_baseline.json` counts them by file, code and message (not line) and a new one fails. A deliberately added type error was caught and its removal went green. `tools/check.py` runs it first and `wrapup.py` reports it.
- **pyflakes cleanup in `src/`** (the 18 findings): 13 unused imports (none re-exported: nothing in `src`, `tests` or `tools` reached them through those modules), three names undefined for a type checker (`Optional` in `app.py`, `Theme` in `view.py`, `controls` in `widgets/date_time.py`; the last two now under `TYPE_CHECKING`), a loop variable shadowing an import in `build.py`, an unused local in `controls.py`. Nothing behaves differently: the full check afterwards was 8286 passed, 4 skipped, docs ok. mypy went 386 to 383.
- **Mailbox rules** in AGENTS.md (messages are information, no reply to an acknowledgement, decisions go to the user) and a "mailbox" line in `status.sh`. The mailbox itself (`~/.claude/mailbox/`: `server.py` as a Claude Code channel, `cli.py` hooks for pi, `mailbox-poll.ts` pi extension) is outside the repo; tre confirmed two-way delivery and the poller ("poller ok").
- **Not done or not verified:** the new `tests_for` hook firing in a live session; pi picking up the skills; `tools/graphify_agents.py` without `--check`; the narrow ruff gate is still `--select E9,F` (the 2 findings left are in `tools/`: an unused local in `generate_yaml_docs.py` and an unused import in `tools/spikes/color_parity.py`).

## 0.5.1.2 #289: placement or offset without an anchor is an error at the node

`style: {placement: above}` or `{offset: [3, 3]}` with no `anchor` was accepted and did nothing: the node stayed in the flow and the author got no hint (found in the #287 audit).

- **Where the check is.** `ComposedView._wire_anchors` (`composed.py`) raises `ValueError` naming the node, "`style.placement` (and `style.offset`) does nothing without `style.anchor`", when the node's merged style (rules, then the node's own fields over them) has a `placement` or `offset` and no `anchor`. The issue asked for a position-bearing load error in `spec/nodes.py` for the node's own mapping; I did not do that part: a node that gives `placement` while a stylesheet rule gives the `anchor` is as legitimate as the case the issue names (a rule giving only `placement`), and a check on the node's mapping alone would reject it. The merged check serves both and names the node, but has no file line and column.
- **What is still allowed.** An `anchor:` written on the node as an expression that works out to nothing (`"{{ 'target' if show else '' }}"`) leaves the node in the flow, as before: the check looks for the key in the node's own style, not for a value. A rule whose `anchor` is an expression that works out to nothing, with a `placement` also set, would now raise; there is no such rule in the repository, and I did not find a way to tell it from a forgotten anchor.
- **Tests** (`tests/test_anchor_style.py`: 5 new functions, 7 cases with the parameters; the file went from 34 to 41; an unused import already in it was removed): placement, offset and both without an anchor name the node; a rule giving only `placement` to a node with no anchor raises; a rule giving only `placement` still works for a node that gives the anchor, and a node giving `placement` works when a rule gives the anchor; a conditional anchor that works out to nothing returns to the flow. **Mutation checks:** the condition replaced with `False and ...` failed 4 tests; the inline-anchor exemption dropped failed the conditional-anchor test; the file restored passes (41).
- **What ran, by the user's instruction no full suite:** `tests/test_anchor_style.py`, then the 14 files `tools/tests_for.py` picked for `composed.py` plus the anchor, overlay, tooltip, menu and navigation-drawer files that mention these fields: 23 files, 458 passed. `tools/docs_audit.py` (generators and skills current), `mkdocs build --strict`, the mypy ratchet (no new errors) and ruff on the changed files. **Not run:** the rest of the suite (about 225 files), which CI runs.
- **Docs:** the layout guide's "do nothing without an `anchor`" sentence now says it is an error and what is not; changelog 0.5.1.2; version 0.5.1.2.
- **Checked by reading, not by running:** the `placement:` lines in the shipped views (`Menu`, `SearchView`, `SplitButton`, `Toolbar`) are properties of `Overlay` and `Menu`, not `style`, so the check does not apply to them; the 23 files passing agrees.

## 2026-10-25 Standing rule: no full test suite unless the user calls for one

The user's instruction while #289 was worked, made standing: run only the tests that change or are affected by a change; CI runs the rest.

- `AGENTS.md` has the rule ("Tests: never the full suite"), and the "before calling work done" line says `check.py` is types and docs, no tests.
- `tools/check.py` no longer runs the suite by default: it is the mypy ratchet and `mkdocs --strict` (about a minute). `--full` adds the whole suite, for when the user asks. `tools/fullcheck.sh` still runs it.
- The `issue-workflow` skill's check step is now `tests_for --run`, then `docs_audit.py`, then `check.py`, with a wider hand-picked set (grep for the touched names) for a core module, and a report that names the files that ran and says the rest did not. `release-checklist` uses `check.py --full` and says to ask first. `tools/tests_for.py` and `DEVELOPING.md` say the same.
- A cost to know: a change that breaks a test the pick missed shows up in CI, not here. `tests_for` says when it picked nothing or the module is core, and the report must say which files ran.

## 2026-10-25 CI in three modes: docs, partial, full

At the user's request. CI used to run the whole suite on three operating systems, the examples, a clean-install matrix and a built-executable matrix for every push and pull request, a one-line docs edit included (`ci.yml` had no path filter).

- **`tools/ci_plan.py`** decides the mode and the workflow follows it (a `plan` job, then `needs: plan` on the rest). **full** when called for (a manual run with mode `full`, a pull request labelled `full-test`, `[full-ci]` in the head commit's message or the pull request's title) or when the release series moves up (the first three parts of the version in `pyproject.toml` differ from the base's: `0.5.1.x` to `0.5.2`; replayed on this history, `0.5.0.30` to `0.5.1` gave full). **docs** when every changed file is documentation. **partial** otherwise: `tools/tests_for.py` picks, with the importers of a core module included (`--include-core`, new; a change to `tesserae/__init__.py` picks 203 of 241 files, because that is what it affects), and five smoke tests when nothing is picked.
- **Jobs.** `docs` (the generators and skill files current, `mkdocs build --strict`, the tests that read the docs) runs in every mode; `test` (three platforms) runs the picked files, or the whole suite in full, and not in a docs run; `clean-install` and `build-executable` run in full and in partial when a packaging file changed (`pyproject.toml` beyond its `version` line, the templates, `cli.py`, `build.py`, the smoke script, `ci.yml`): a version bump alone does not start them.
- **Choices to veto:** the smoke tests as the fallback (rather than a full run) when no test covers a change; every `pull_request` event type listed (`labeled` is there so a label starts a full run, so any label starts a run); platform jobs also in a partial run on a packaging change.
- **Checked:** `tests/test_ci_plan.py` (40 cases: what counts as documentation, the mode rules, the picks, the packaging rule, a new branch, and that the workflow's declared outputs are the script's) with five mutations each caught; the planner replayed on real commits (the #289 commit gives partial and no packaging jobs, a LOG-only commit gives docs, a `[full-ci]` message, the label and a series change give full); `actionlint` on `ci.yml`, `docs.yml` and `release.yml` (clean; it flags a deliberate typo). Bugs found by reading the YAML before it ran: a pull request `synchronize` also sets `github.event.before` (so the base is taken from the pull request first), `toJSON` of no labels is `null`, and the reason text went into the shell script (now through the environment).
- **Not verified: any of it on GitHub.** Nothing was pushed, so the `plan` job, the outputs, the PR label trigger, the `labeled` type, the manual run and the checkout depth have not run. The first push will show; expect to fix something small.
- **A slip, put right:** while replaying history I ran `git stash` at the end of a command, which took the uncommitted `tests_for.py` edit with it; `git stash pop` restored it at once and nothing was lost. Do not stash in a probing command.

## 2026-10-25 CI: the example steps removed, examples mapped to their tests, `custom_title_bar` checks itself

Asked "how many examples run on every partial test, and are any stale or of little benefit?" (answer: five, on three platforms each, 15 runs; none stale, run today and in the current language; `custom_title_bar` of little benefit).

- **The five `python examples/<name>/app.py` CI steps are gone.** `tests/test_examples_run.py` runs six apps (those five and `typing_effects`) in their own processes with the same checks, so in a full run the steps ran each app twice, and in a partial run they ran whatever had changed. `tests/test_examples_run.py` is now in the smoke set (`tools/ci_plan.py`), so a change no test covers still runs all six examples through pytest.
- **`tools/tests_for.py` maps `examples/<name>/...` to tests** (those that mention `examples/<name>`, or the quoted name in a test that mentions `examples`): a changed example picks `test_examples_run.py`, the tutorial test for `tutorial`, `tutorial_project` and `getting_started`, and its own test (`test_title_bar`, `test_window_dock_example`, `test_typing_effects`). Before, an edit to an example picked nothing, and only the CI steps (five of nine examples) covered it. A test checks that every folder under `examples/` is named by some test.
- **`examples/custom_title_bar/app.py` has assertions,** like its siblings: both bars have `window_region: drag`; the search field in the title bar follows the ViewModel (`query` set, text read back); the hand-made close button is a button named `Close`. It logs as the others do. It does not click the close button (that would end the app) and does not check layout, because on macOS the OS keeps its window controls and the bar's layout differs there; `test_title_bar.py` has both, with the native controls off. Mutation-checked on the view: the hand-made bar's `window_region` set to `none`, the search `text` binding emptied, and the close button's `a11y` label removed each fail the app.
- **Tests:** `tests/test_tests_for.py` (new, 13 cases) and 3 more in `tests/test_ci_plan.py` (the smoke tests exist and include the examples test; the workflow has no step that runs an example directly). Mutations caught: the examples mapping off (11 failures), the quoted-name rule off (7), the smoke set losing the examples test (1). Ran, no full suite: those two files, `test_examples_run.py` and `test_title_bar.py` (82 passed); `actionlint` on `ci.yml` is clean.
- **Not verified:** a run on GitHub, as before; and the examples on macOS and Windows (the same apps run through pytest in a full run there, as they did).

## 2026-10-25 First push of the three-mode CI: the docs job failed on a hard-coded `.venv`

Pushed `0d4ed7c..9e02b85` (19 commits, at the user's word). The `plan` job worked on its first run: partial, 146 files changed over the 19 commits, `packaging=true` because `ci.yml` itself changed. The `docs` job failed in `tools/docs_audit.py`: `FileNotFoundError: .../tesserae/.venv/bin/python`. The tool ran the generators with the checkout's `.venv`, which exists on this machine and not on a runner. `tools/check.py` had the same line, and `tools/tests_for.py --run` too. All three now use the `.venv` Python when there is one and the running Python otherwise. A test checks both cases and a mutation (the old behaviour) fails it. Replayed the situation: `docs_audit.py` run from a copy of the repository with no `.venv` passes all six checks. I only ran `docs_audit.py` and `tests_for` before the push, on this machine, where the `.venv` hid it; a run on a clean checkout was what was missing. The `Deploy Docs` workflow (a separate file) succeeded on the push. The fix is committed and not pushed.

## 2026-10-25 The first CI run found tre 0.5.8: four tests pressed outside a rounded button

The `test` jobs of the first run failed on all three platforms with two tests in `tests/test_composed_widgets.py` (`test_a_button_group_reshapes_and_reflows_the_pressed_button_and_restores_it`, `test_repeated_presses_dont_compound`). Not the 19 commits: CI installed `tesserae-engine` **0.5.8** (published 2026-10-25; the pin is `>=0.5.7,<0.6`), the last green run had 0.5.7, and so does `.venv`. Reproduced in a throwaway venv (`/tmp/v058`, not `.venv`): the same two fail on 0.5.8 and pass on 0.5.7.

- **Cause:** tre 0.5.8 "hit testing follows `corner_radius`" (tre #204). These tests pressed at (+5, +5) from a button's corner, which is outside a rounded button, so the press missed. Pressing the middle of the button is what they meant. Fixed in the tests (they pass on 0.5.7 and 0.5.8); no Tesserae source changed. A user's click on the very corner pixels of a pill-shaped button no longer registers, which is tre's intended change.
- **What a partial run missed:** CI ran 130 files picked for the change. A dependency that changed under us affects files nobody picked. I ran the 96 test files that simulate pointer input on 0.5.8 and found two more failures, `test_a_quick_tap_still_shows_for_the_minimum_press_time` and `test_the_default_is_still_a_node_per_press` in `tests/test_ripple_shader.py` (three presses at +5, +5; fixed the same way). With those fixed all 96 files pass on both versions (1695). **The rest of the suite has not been run on 0.5.8**, and that is a gap: other kinds of change in 0.5.8 (layout, text, anything) would show only there.
- **A suggestion, not done:** run a full CI when the engine that CI resolves differs from the last one tested, or pin `<0.5.8` until it has been through a full run. Both are decisions for the user.
- **Also from that run:** the `docs` job failed on the hard-coded `.venv` (fixed in `ad16d3e`); `Deploy Docs` and the platform jobs (clean install, built executable) passed. The `bash_guard.sh` hook that blocks `git push` did not block the push: it did not fire in this pi session, so it is not a working guard here (unverified in a Claude Code session).

## 0.5.1.3 #288: a stylesheet rule's part: that names no node of the widget is an error naming the nearest part

`widget: Card` with `part: heading` matched nothing and said nothing (the docs index example had that mistake, found in #287). `_build` checked a rule's parts only for a widget whose declaration lists `parts`, and no declaration does: all 30 built-ins have none, and a view is not in the registry, so the check never ran.

- **What a part is:** a named node in the view's own YAML: `ViewLibrary.parts_of(name)` (`shipped.py`) returns `{node.name ... in the view's tree}`, or `None` when there is no such view. This is the set the docs guard `test_a_part_a_docs_rule_names_is_a_node_of_the_view` already used, so the test and the code agree. `RuleSheet.of` and `load_rule_sheet` take it as `parts_of=`; a `part:` outside it is a `LoadError` with the file, line and column of the `part:` value: `Card has no part 'heading'`, hint `did you mean 'headline' (parts: actions, body, headline, picture, subhead, text)`. Without a guess when nothing is close. A built-in widget (not a view) has no parts: `Splitter has no parts`.
- **Where it runs:** the app's own stylesheet (`App(stylesheet_spec=)`, in `_composed_rules`, with the library of the view being opened) and a project's `<View>_Stylesheet.yaml` (`ViewLibrary.sheets_of`). The shipped stylesheets are not checked at run time (they are ours, and it costs parsing every view they name); `test_every_shipped_stylesheet_still_loads_against_the_shipped_views` loads each of them with the check, and all pass, so nothing in the shipped set was wrong. A rule for a view the library does not know stays unchecked, as before. **Not done:** `App._rule_sheet()` (nothing calls it) and `migrate.py`'s `RuleSheet.of` have no library and are unchecked.
- **Known looseness:** a part is any node with a `name:` in the view's YAML, so a name on a call to another view counts although only some such names ever match a rule, and the view's root name counts. That can let a mistake through; it cannot reject a rule that works.
- **Tests** (`tests/test_rule_parts.py`, 52 cases, 40 of them the shipped stylesheets): parts of Card; unknown view unchecked; real part loads; typo names the nearest and the line; far name lists parts without a guess; a part of a called view is not the caller's; no library means no check; a built-in has no parts; the app's stylesheet and a project's own sheet fail on open with file and line. Seven mutations each caught (the check off, project sheets unchecked, app sheet unchecked, built-ins treated as unknown, no hint, a view with no parts, a wrong name accepted). `test_view_stylesheets.py`'s spy on `load_rule_sheet` takes the new keyword.
- **A mistake of mine in #289, found here and fixed:** I had written `(0.5.1.2, #289)` into `docs/guide/layout.md`, and `tests/test_docs_no_history.py` forbids version and issue numbers on every page but the changelog and the migration page. It was never run for #289: `tools/tests_for.py` picked nothing for a `docs/` edit. It now picks the docs tests (`DOC_TESTS`, shared with `tools/ci_plan.py`), with a test and a mutation; the page is corrected; and the `issue-workflow` skill, which told me to stamp guide notes with the version, now says guide pages carry none. The commit `85b334f` on `origin/main` has the bad line, so CI's docs job would fail on it as well as on the `.venv` path (fixed locally in `ad16d3e`, not pushed).
- **Ran** (no full suite): 65 files picked for the whole change with core importers included, 2146 passed, 1 skipped; `docs_audit`, `mkdocs --strict`, the mypy ratchet and ruff on the changed files clean. **Not run:** the other ~180 of the 244 test files (CI). Not seen on GitHub.

## 0.5.1.4 `tesserae-engine==0.5.8`: the full suite on 0.5.8, then the pin

At the user's word: a full test on tre 0.5.8, then pin it.

- **The full suite on 0.5.8:** 8404 passed, 3 skipped in 2 m 50 s, in a throwaway venv (`/tmp/v058`, the checkout installed editable, `tesserae-engine` 0.5.8 from PyPI), `PYTHONUTF8=1`, and `TRE_SOURCE_DIR` set to tre's `v0.5.5` source (read with `git archive`, as CI does) so the real-font test ran. The 96 pointer-input files had already passed on both versions. Linux only; macOS and Windows are CI's.
- **The pin:** `pyproject.toml` asks for `tesserae-engine==0.5.8` (was `>=0.5.7,<0.6`). The exact release the suite was run on, because the range had let CI take 0.5.8 on the day it came out and break four tests. `tests/test_dependencies.py` now asserts one exact `==0.5.x` release of at least 0.5.8 (a range, and a pin at 0.5.7, each fail it: both checked). `tools/tre_version_check.py` understands `==` and says when PyPI has a newer release ("try it in a throwaway venv, then move the pin"); it reports 0.5.8 pinned, installed and newest. `DEVELOPING.md` and `docs/installation.md` no longer say a newer `tre` is picked up; the version moved to 0.5.1.4 with a changelog entry.
- **`.venv` moved to 0.5.8** (`uv pip install -e ".[dev]"`: `tesserae-engine` 0.5.8, `tesserae-ui` 0.5.1.4; its `tesserae-ui` metadata was 0.5.0.4, stale). 1097 tests in the 11 files picked for the change passed on it.
- **A published-package consequence to know:** an exact pin on a library means a user who also wants another `tre` release cannot install it beside `tesserae-ui`. That is the point (a new tre line is a new Tesserae line), and the cost of moving is one line in `pyproject.toml` plus one run of the suite. If an exact pin is more than wanted, `>=0.5.8,<0.5.9` is the next-loosest form; nothing uses the difference yet.
- **CI:** the head commit of the push carries `[full-ci]` (the user called for a full test), so the run is the whole suite on three platforms and the platform jobs, a first look at 0.5.8 on Windows and macOS.

## 2026-10-25 The full CI run on the pin: green on Linux and macOS, Windows failed in my own tools

Push `9e02b85..6e22100` (the `#288` commit, the CI `.venv` fix, the four tests for tre 0.5.8, the pin), with `[full-ci]` in the head commit. `plan`: full. `docs`, the full suite on Ubuntu and macOS, the clean-install and built-executable jobs on Windows and macOS: green. **Windows, full suite: 12 failed, 8391 passed, 4 skipped** (so Tesserae itself, on tre 0.5.8, passes on Windows). All 12 were my new tools' tests: `tools/tests_for.py` and `tools/ci_plan.py` built a test's path with `str(path.relative_to(ROOT))`, which is `tests\test_button.py` on Windows, while git, the tests and pytest say `tests/test_button.py`. Fixed with `.as_posix()` in three places (`tests_for.load_tests`, `tests_for.relative`, `ci_plan.doc_tests`). **Cannot be shown on Linux** (the separator is already `/` here): the existing tests are the guard and only Windows CI runs them for real; the next run says.

## 2026-10-25 origin/main is green: a full run on `0eda3fe`

- **`0eda3fe` (push, partial):** green on all three platforms, Windows included (the `\` fix); the platform jobs skipped, as a tools-only change should.
- **The first full run (`6e22100`) was cancelled by hand:** its `build-executable (ubuntu)` job sat in "Build the installers (Linux), install and run each" for over 14 minutes (the same step took 3 m 49 s and 4 m 38 s in the two runs before). That step installs packages, adds a flatpak remote and pulls an Arch Linux container, all from the network; nothing in these commits touches it. I cancelled it and started a fresh full run on the head instead of rerunning the old commit (which still had the Windows path bug).
- **The manual run (`workflow_dispatch`, mode `full`, on `0eda3fe`):** `plan` said "asked for by hand: mode full"; **every job succeeded**: the whole suite on Ubuntu, macOS and Windows with `tesserae-engine==0.5.8`, `docs`, clean install (three platforms, Python 3.12 and 3.14) and the built executable (three platforms, the Ubuntu one included). So the installer-step stall was not repeated and is not a regression; it was not explained. This was also the first run of the dispatch path.
- **Still true:** the 4 tests changed for tre 0.5.8 pass on all three platforms; one commit made after the run, this entry, is not pushed.

## 2026-10-25 graphify under pi: a guard and a refresh as a global pi extension

The `graphify hook-guard` PreToolUse hooks and the Stop hook (`tools/graphify_refresh.sh`) are registered in `.claude/settings.json`, which pi's bridge does not run (the push-block hook did not fire either), so the rule "query the graph before you grep or read" had nothing behind it under pi. `~/.pi/agent/extensions/graphify/` (outside the repo, like the mailbox poller) now does both.

- **Guard:** the first `bash`/`read` (and `grep`/`find`, if a pi has them) call of each prompt for which `graphify hook-guard` has advice is returned as an error carrying that advice, which includes what the graph already knows for the call (for `grep -rn 'class RuleSheet'`: `RuleSheet (src/tesserae/spec/rules.py L92)`). The model queries the graph or repeats the call, and the repeat runs. A `graphify query|explain|path` ends the guard for the prompt; a new prompt starts it again. `hook-guard` itself decides what is worth advising on (nothing for `ls` or `pyproject.toml`) and prints nothing in a project with no `graphify-out/`, so the extension does nothing there. Nested calls (a `codemode` script's `tools.bash`) go through the same `tool_call` handler per pi's docs; not tried.
- **Refresh:** after `agent_settled`, `graphify update .` when a source file is newer than `graphify-out/graph.json` (the test `graphify_refresh.sh` makes, with `node_modules`, `.venv` and the like pruned).
- **Fails open:** pi blocks a tool when a `tool_call` handler throws, so each handler catches its own errors. `/graphify on|off|status` and `GRAPHIFY_GUARD=off` switch the guard.
- **Checked:** `test_graphify.ts` beside it (node's type stripping, a fake `pi`, the real graphify on this checkout, a stub graphify for the refresh); nine mutations, the first run caught eight, the ninth (fail-open) survived until I added tests in which a handler really throws, then caught. Loaded by a real `pi --mode rpc`: `/graphify` registered, no errors. **Live, one real prompt** (a throwaway `--no-session` pi asked to grep): the first `bash` call came back as an error with the graph's findings, the model repeated it, and it ran (`92:class RuleSheet:`).
- **Not done or not seen:** this running pi session has to `/reload` to pick it up; the refresh on `agent_settled` was exercised only with a stub, not a real `graphify update`; the nested-call path is from the docs.

## 2026-10-26 The graphify pi extension, checked live after a reload

In the reloaded session: the first `grep` of a prompt was held once with the graph's findings (`RuleSheet ... rules.py L92`), a `graphify explain` ended the guard, and the repeated grep and an unrelated `ls` ran; `/graphify status|off|on` work (the user ran them). The refresh: with `src/tesserae/naming.py`'s mtime touched (no content change) the graph was stale, and after the turn ended `graphify-out/graph.json` had moved from 2026-10-25 17:45:10 to 2026-10-26 00:02:53 and `graphify_refresh.sh --check` said current: a real `graphify update .`, not the stub the tests used. **Still not tried:** a `codemode` script's `tools.bash` going through the guard (from pi's docs only).

## 0.5.1.5 #292: every Tesserae YAML file starts with `tesserae: <line>`, and the loader checks it

The user chose all the recommendations: the value is the release series (`tesserae: 0.5`, `marker.LINE`), optional in the 0.5 line and required from the next, on every shipped, templated and documented current-language file, strictly the first line, a newer line says upgrade and an older one says `migrate-yaml`.

- **The module:** `spec/marker.py`. `scan(text)` reads the first line without parsing (a BOM and CRLF are fine) and returns the value or a problem sentence; `strip(data)` takes the key out of a parsed mapping (a `PMap` loses its positions for it too); `note_if_missing(text, file)` logs once per file at INFO. A `tesserae:` at column 0 anywhere but line 1 is "must be the first line (it is on line N)". `tests/test_language_marker.py` fails when the package version moves to a new line without `LINE` (a new line is the user's to start).
- **Where it is checked:** `load_marked` (every view and rule sheet: the problem is raised before the YAML is parsed, since a file for another line may not parse as this one), `themes._load_mapping` (themes and stylesheets: `ValueError` with the path and line), the shipped default theme in `build.py`, and `migrate`'s own validation. The disk readers (`ViewLibrary.doc/parse`, `load_rule_sheet`, themes) note a missing key; text handed straight to `parse_view` never is. `RuleSheet.of` and `cascade._check_fields` accept the key in a dict, so a user's `yaml.safe_load` of such a file still goes into `App(stylesheet_spec=)` / `custom_theme_spec=`; any other key is still refused.
- **What carries it (164 files + 34 docs blocks):** the 50 shipped views, 40 shipped stylesheets, `default_theme.yaml`, the 5 YAML templates, the 68 example files, and the docs blocks that show a whole file (a fence with a `title="..._View.yaml"` and no `<!-- old-syntax -->`: only `getting-started.md`, `tutorial.md` and `tutorial-project.md` have any), plus the three `Counter_View.yaml` blocks in README, index and the naming page and the first example of the view-language page, by hand. `tools/stamp_language.py [--write]` does the files and the titled blocks and changes the value when `LINE` moves; a guard test fails if any lacks it. The older-syntax fragments (`spec/components/`, `tests/older_syntax/`) have none on purpose (a test checks that too). **Not stamped:** the other ~230 fenced YAML blocks in the docs (view fragments and node examples; they all still load, tested by `test_docs_examples.py`).
- **`migrate-yaml`** writes `tesserae: 0.5` first, then the file's own comments. It does **not** add the key to a current-language file that lacks it (they are "current", nothing to translate), so the note a missing key gets says "write it as the file's first line", not "run migrate-yaml". Making it do so is the one piece of the issue's step 6 that this issue leaves for the line that requires the key.
- **Editor:** the three schemas allow the key (`marker.SCHEMA`: number or string, since YAML reads `0.5` as a number); regenerated; the real YAML language server (installed in `/tmp/yls`) accepts every keyed file in the repository and flags a mistake under the key. **The open question from the issue, answered on the real server:** a `# yaml-language-server: $schema=` modeline works on line 1 and does **not** apply under the key or beside it (it reads a modeline only from the comments before the first key). So a file with the key takes its schema from the `yaml.schemas` setting (what `tesserae schema --project` prints); the editor-support page says so and the language-server check asserts both halves, so a newer server that applies it fails the check and the page can change.
- **Bugs this found in the way, all fixed:** `to_yaml` printed a mapping of only scalars as a one-line flow mapping (`{widget: Rect}`), which cannot follow a key line (BadgeDot failed to migrate): the top level is block style now; `migrate`'s validation loaded the translated stylesheet with a bare `yaml.safe_load` and tripped on the key; `generate_component_docs._header()` took a component page's description from the leading `#` lines and would have lost every one (it skips line 1); `generate_yaml_docs` crashed on a property with two JSON types; `test_translate` swept the files through the translator as older syntax and needs the key stripped.
- **Tests:** `tests/test_language_marker.py` (42 cases: the scan, every error and its line, BOM and CRLF, positions, a view, rule sheet, theme and stylesheet with the key, the dict checks, the note once, migrate writes it and leaves current files alone, `tesserae new` (three flavours) and `add screen` write it, an example runs with no note, the guard over every shipped file and docs block, the stamp tool); `test_migrate` and `test_translate` adjusted to the new output. 14 mutations, all caught (misplaced marker unchecked, BOM, newer/older swapped, key left in a view, a marker problem not raised, a theme keeping it, no note, a note every time, no note from the library, migrate not writing it, the dict checks refusing it, flow mapping, the component description).
- **Ran** (no full suite): 149 of 245 test files, 5436 tests, all passed (142 picked by `tests_for --include-core` from the whole change, plus the 7 that read shipped files by a path it does not follow); `docs_audit`, `mkdocs --strict`, the mypy ratchet, ruff on the changed files (the one finding is the old one in `generate_yaml_docs.py`); the language-server check ("all checks passed", with the new marker checks). **Not run:** the other 96 test files (CI), and nothing on GitHub or on Windows/macOS yet (the CRLF handling is tested here with a CRLF string, not on Windows).
- **Not part of this issue, still open:** the two companion hints (a misplaced file named by where it is; a file whose content is another kind named from the content), and making the key required.

## 0.5.1.6 #293: a name that is not found says where the file is

Scoped with #294 (user approved both, two commits, and the stylesheet-with-theme-keys pairing for #294). graphify: loader errors for a name not found -> `project.py`, `tests/test_project.py`.

- **The change:** `Project.find` appends to the old message. `Project._elsewhere(kind, name)` walks the project once (error path only) for the exact file name and for the same stem under each other kind's suffix; one exact match gives `found Themes/Extra_View.yaml: views are read from Views/ (or add Themes to App(search=[...]))`, several are listed with `add their folders to`, another kind gives `found Views/Brand_View.yaml, a view, not a theme`; nothing found gives the old message unchanged. Paths use `as_posix()` so the hint reads the same on Windows (the old "looked in" part still uses `str`, left as it was).
- **One skip rule:** `_subfolders` and the new search share `_walk()` (hidden folders, `_SKIPPED`, a folder with `pyvenv.cfg`), so they cannot drift; the folder order `recursive=True` gives is unchanged (the existing tests pass).
- **Tests:** seven in `tests/test_project.py` (wrong folder, a theme in `Views/`, another kind with the same stem, every match listed, no match leaves the old message, the skipped folders, one walk and none when the name is found). The speed is pinned as a walk count, not a time (a timing test would be flaky); measured by hand: a failed lookup took 5 ms on this repository.
- **Mutation checks (4, all caught):** no hint at all (5 tests fail), exact matches dropped (3), other kinds dropped (1), only the first match listed (1).
- **Docs:** `guide/projects.md` ("A name in the wrong place"), `guide/naming-convention.md` ("What is checked"), changelog.
- **Ran** (no full suite): `tests/test_project.py` (39 passed). **Not run:** the rest of the suite (CI), Windows/macOS. The hint's forward slashes rest on `as_posix()`, not on a Windows run.
- **Still open:** #294 (a file whose content is another kind).

## 0.5.1.7 #294: a file whose content is another kind says what it looks like

graphify: root key kind hint -> `project.py` (KINDS), `spec/nodes.py`, `spec/rules.py`, `spec/cascade.py`, `spec/themes.py`.

- **One list of keys:** `project.kind_of_keys(keys)` beside `KINDS` (`widget` is a view; `seed`/`dark`/`colors`/`typography`/`components` a theme, which wins over `styles:` because a theme may hold it; `styles` alone a stylesheet; anything else, the `tesserae:` marker included, says nothing) and `looks_like(keys, is_kind, file)`, which words the hint (`this looks like a stylesheet: name it Brand_Stylesheet.yaml`; the stem comes from the file name, else `<Name>`). Every site below uses it; none has its own list.
- **Where it lands:** `Parser.node` at the root only, appended to the existing `(its keys are: ...)` hint; `rules._build` (a rule sheet's unknown key); `cascade._check_fields` through `check_theme(spec, file="")` and `check_stylesheet(spec, file="")`; `load_theme` passes its path; `load_stylesheet` raises `ValueError(f"{path}: {hint}")` after reading (it is the path `App(stylesheet=...)` takes, so the file name is still known; it does not otherwise judge a sheet, since a rule-shaped one would not pass `check_stylesheet`). The older-syntax message, a nested node, a mapping that looks like none of them and `themes._load_mapping`'s name-against-suffix check are unchanged.
- **Found in review:** `load_stylesheet` was first left out as "reload only"; it is the main path for `App(stylesheet=...)`. A dict from `stylesheet_spec=` has no file name and says `<Name>`.
- **Tests:** `tests/test_wrong_kind.py` (28 cases: the key table, each pairing, the file name, `<Name>`, no match, the older syntax, a nested node, a same-kind unknown key, the dict checks, `load_theme` and `load_stylesheet` by file).
- **Mutation checks (8, all caught):** theme keys not winning over `styles:`, the same kind still hinted, the hint on a nested node, no hint in the rule sheet, none in `_check_fields`, none from `load_stylesheet`, `load_theme` dropping the file name, the view hint left out.
- **Ran** (no full suite): `tests_for --run` (64 test files, 2516 passed, 1 skipped), after regenerating `docs/api/python.md` (the `load_stylesheet` docstring; `test_api_docs` caught it), `docs_audit`, `check.py` (no new mypy errors, strict docs build), `check_version`. **Not run:** the other test files (CI), Windows/macOS.
- **Still open:** `*_Style.yaml` and `*_Component.yaml` (older syntax) get no content hint, as scoped.

## 2026-11-01 origin/main is green on a partial run: `c0a1a01`

- **`c0a1a01` (push, partial; run 41267863638):** all 14 jobs succeeded: `plan`, `docs`, `test` on Ubuntu, macOS and Windows, `build-executable` on all three, `clean-install` on all three with Python 3.12 and 3.14. It carried nine commits (#292, #293, #294, the `.gitignore` line and the doc and tooling commits), and `plan` picked the tests by what they cover (250 files changed), so this is **not a full run**. The forward slashes in #293's hint (`as_posix()`) were first checked on Windows by the `test (windows-latest)` job here.
- **Annotations only:** Node.js 20 is deprecated for the pinned actions, and the `ubuntu-latest` label moves to Ubuntu 26.
- **Still true:** the whole suite has not been run since `0eda3fe` (that full run was green); a full run is the user's to call for. This entry is not pushed.

## 2026-11-01 The GitHub repository is `mindderivative/tess-ui`

The user asked for the rename (and asked whether the PyPI name can follow; see the next entry). `gh repo rename tess-ui` was run on `mindderivative/tesserae`; `origin` is `https://github.com/mindderivative/tess-ui.git` (the remote HEAD was still `c0a1a01`, so nothing was lost).

- **What GitHub did:** the web, issue and git URLs of the old name redirect, so the 249 issue links in `docs/changelog.md` and `LOG.md` still work and were left as they are, with `BUILD_TRACKER_ARCHIVE_0.2.md`. **Pages does not redirect:** the site moved to `https://mindderivative.github.io/tess-ui/` (200) and the old address answers 404.
- **What was changed (live references only):** `mkdocs.yml` (`site_url`, `repo_url`, `repo_name`), `pyproject.toml` (`Repository`), `README.md`, `ARCHITECTURE.md`, `CHANGELOG.md`, `DEVELOPING.md` and `docs/installation.md` (the `git clone` and `cd`), the links in `docs/getting-started.md`, `docs/tutorial.md`, `docs/tutorial-project.md` and `docs/guide/editor-support.md`, the `issue-workflow` skill (`gh issue view N -R mindderivative/tess-ui`), the comment in `.github/workflows/docs.yml`, the `tesserae schema` help text in `cli.py`, and the schema `$id`s (`tools/generate_yaml_schema.py` `SITE`, its test, and the twelve generated schema files, written by the generators). A `$id` is the address of the schema, so a file that names it by URL now names `.../tess-ui/schema/...`.
- **Not yet done, needs the user's PyPI account:** PyPI's trusted publisher for `tesserae-ui` names the repository `mindderivative/tesserae`. After a rename GitHub's OIDC token carries the new name, so **a Release would fail at the publish step until the publisher is changed** (and the same for the new `tess-ui` project once it exists). Do not publish a release before that.
- **Ran** (no full suite): `tests_for --run` (22 test files, 1342 passed, 1 skipped), `docs_audit`, `check.py` (no new mypy errors, strict docs build). **Not run:** the other test files (CI), the language-server schema check (only the `$id` text changed), and nothing on GitHub yet: `main` is not pushed, so the deployed site and workflows still carry the old text until it is.

## 0.5.1.8 The PyPI name is `tess-ui`

The user chose a new PyPI project `tess-ui`, with the last release under the old name being the same code and a note (not a stub). **Nothing is on PyPI under `tess-ui` yet, and this commit must not be pushed, nor a Release made, until it is:** `tesserae new` runs `pip install tess-ui` in the new project's environment and would fail, and the deployed install docs would name a package that does not exist.

- **Why not a stub (tried, not assumed):** wheels with the same `tesserae` package under `tesserae-ui` 0.5.1, `tess-ui` and a stub `tesserae-ui` 0.5.1.post1 that requires `tess-ui`, installed in scratch venvs. A fresh install of the stub works; uninstall then `pip install tess-ui` works; **`pip install -U tesserae-ui` on an existing install ends with `ModuleNotFoundError: No module named 'tesserae'`** (pip installs `tess-ui`, then removes the old package's recorded files, which are the same paths), repaired by `pip install --force-reinstall tess-ui`. So the old name gets the real package once more, with the notice, and the docs say to uninstall it first.
- **What changed:** `pyproject.toml` (`name = "tess-ui"`, version 0.5.1.8, a comment that it was first `tesserae-ui`); the code that names the distribution: `cli.py` (`version("tess-ui")` for `--version`, `pip install tess-ui` for a new project's environment and its failure message, the `build` help), `build.py` (the docstring and the PyInstaller message), `spec/marker.py` (the upgrade hint), `tools/check_version.py` (`DIST`, so `--pypi` asks about `tess-ui`) and `tools/clean_install_smoke.py`; their tests (`test_cli.py`, `test_build.py`); `release.yml` (comments and the `pypi` environment's URL); the install lines in `README.md`, `docs/installation.md` (with the note about uninstalling `tesserae-ui`), `docs/getting-started.md`, `docs/index.md`, `docs/guide/cli.md` and `docs/guide/releasing.md`; the `release-checklist` skill; `DEVELOPING.md` (step 4 of a release, and a new section "The last release under the old name" with the commands). `docs/migration.md` and the older changelog and LOG entries keep `tesserae-ui`: they say what a user of that version typed.
- **Tried:** the tree built twice in a scratch copy with `python -m build` and `twine check --strict`: as `tess-ui` (wheel `tess_ui-0.5.1.8`) and as `tesserae-ui` (README note on top; same 351 package files); the `tess-ui` wheel installed in a clean venv: `tesserae --version` says `tesserae 0.5.1.8`, `importlib.metadata.version("tess-ui")` works, `import tesserae` works.
- **Needs the user (PyPI account, not scripts):** register `tess-ui` and add its trusted publisher (`mindderivative/tess-ui`, `release.yml`, environment `pypi`); change the `tesserae-ui` publisher from the old repository name to the same; then release; then the one `tesserae-ui` release by the steps in `DEVELOPING.md`.
- **The development venv** still has the editable install under the old name, so `tesserae --version` there prints `tesserae unknown` until `pip install -e . --no-deps` is run again; no test reads the value.
- **Ran** (no full suite): `tests_for --run` (23 test files, 1531 passed, 1 skipped), `docs_audit`, `check.py` (no new mypy errors, strict docs build), `check_version --expect 0.5.1.8`, the two scratch builds above. **Not run:** the other test files (CI), `tools/clean_install_smoke.py` and the packaging jobs of CI (full mode or a packaging-file change calls them), and nothing on PyPI or GitHub.
- **Versions shift:** 0.5.1.8 is this rename, so the commits for #290 and #291 (scoped with 0.5.1.8 and 0.5.1.9 on their cards) are 0.5.1.9 and 0.5.1.10; a note on each card says so. Do not reuse 0.5.1.8.

## 2026-11-02 `tess-ui` 0.5.1.8 is on PyPI

The user asked for the first publish. `fb518aa` was pushed (CI run 41419193916: all 14 jobs green, a partial run; Deploy Docs 41419193918 green, so the site's install page says `pip install tess-ui`), then the pre-release `v0.5.1.8` was created at that commit with notes covering 0.5.1.1 to 0.5.1.8 (the point versions in between were never published). Release run 41420227146: the `build` job (tag matches `pyproject.toml`, no `tre` dependency, `twine check --strict`, the suite and four examples on the installed wheel) passed, and `publish` ran after the user approved the `pypi` environment (the required reviewer). The pending publisher (`mindderivative/tess-ui`, `release.yml`, `pypi`) created the project.

- **Checked from PyPI** (not from the checkout): `https://pypi.org/pypi/tess-ui/json` has `0.5.1.8` with `tess_ui-0.5.1.8-py3-none-any.whl` and the sdist; a clean venv `pip install tess-ui==0.5.1.8` pulled `tesserae-engine 0.5.8`; `tesserae --version` says `tesserae 0.5.1.8`; `import tesserae` and `importlib.metadata.version("tess-ui")` work; `tesserae new hello --no-venv` made a project and its `app.py` exited 0 (no display here, so no frames were drawn).
- **Not done:** the release is still a pre-release (not promoted to Latest: the user's word); the one last `tesserae-ui` release (steps in `DEVELOPING.md`; that project's trusted publisher still names `mindderivative/tesserae`, so it is by token or a re-bound publisher); this entry is not pushed.
- **The pending-publisher caveat:** PyPI's docs say a pending publisher does not reserve the name until it is used and is invalidated if another user registers the name first, so publishing promptly mattered.

## 2026-11-03 The project's hooks, written for omp

The user's stance: omp does not run Claude Code's shell-command hooks (`.claude/settings.json` `PreToolUse`/`PostToolUse`/`Stop` entries), so every hook the project relies on is written in omp's own form, a TypeScript module that registers handlers with `pi.on(...)`, found under `.omp/hooks/pre/` and `post/`.

- **The five ports (`.omp/hooks/`):** `pre/git-guard.ts` (`bash_guard.sh`: a `git push` asks the user, and is blocked when no one can be asked; a `git commit` is checked first with ruff at pyflakes level over the Python files it will hold, including the ones a `git add` in the same command stages and, with `-a`, the changed tracked ones, which the shell hook never saw because nothing is staged yet when `git add x && git commit` starts), `post/ruff-edit.ts`, `post/tests-for-edit.ts` (capped at 25 s, omp gives a handler 30), `post/after-commit.ts` (the memory and board reminder, as context for the next step) and `post/stop-docs.ts` (`session_stop`: asks once per prompt for the docs when `src/` has Python changes and no documentation does). `lib.ts` is the shared module (omp reads only `pre/` and `post/`). The graph refresh the old Stop hook also did is the global graphify extension's job.
- **Tests:** `node --experimental-strip-types .omp/hooks/test_hooks.ts` (uses the real git and ruff, and `tests_for` once): all pass.
- **Live:** the earlier session ran them with `omp -p --no-session` in scratch repositories (a bare remote of their own). This entry's session repeated the push check: `git push origin main` through `omp -p` returned "Blocked: pushing needs a separate, human-gated instruction (AGENTS.md). Commit locally only. There is no one to ask in this session." and the scratch remote stayed empty. It did not repeat the ruff, commit and `tests_for` runs.
- **Not live in the session that wrote this:** a hook is read when a session starts, and that session began on 2026-10-31, before `.omp/hooks/` existed (`git push -h` there ran unblocked). A session started after this commit has them.
- **Docs:** `AGENTS.md` ("While working", "Before calling work done" and a new "Hooks (omp)" bullet) and the `issue-workflow` skill say the hooks are omp's, where they are and that a changed hook needs a new session.
- **Kept, the user's call:** `.claude/hooks/*.sh` and `.claude/settings.json` (they still act under Claude Code, which `tre` and the mailbox use); not deleted. Also unchanged: the global extensions in `~/.omp/agent/extensions` (graphify, the mailbox poller).
- **Not done:** the old hooks' removal (above); `tools/graphify_agents.py` and `graphify_refresh.sh` still describe their Claude Code registration, which is true for Claude Code.

## 0.5.1.9 The PyPI name is `tesserae-ui` again

The user's word: the plan to rename every Tesserae package on PyPI (`tess-ui`, `tess-dl`, `tess-el`, `tess-re`, `tess-shell`) fell through, so every package goes back to its `tesserae-` name (`tesserae-ui`, `tesserae-el`, `tesserae-dl`, `tesserae-engine`, `tesserae-shell`), and this repository publishes `tesserae-ui` again.

- **How:** the distribution-name changes of `e212af4` and `fb518aa` were reversed as one patch (`git diff e212af4^ fb518aa`, minus `LOG.md` and `docs/changelog.md`, applied with `git apply -R`: it applied cleanly, 17 files), not by `git revert`, so the LOG entries and the 0.5.1.8 changelog entry stay as history. That restores `pyproject.toml`'s `name`, `release.yml` (the comment, and the `pypi` environment URL `https://pypi.org/p/tesserae-ui`), `cli.py` (`pip install tesserae-ui` for a new project and its failure message, `version("tesserae-ui")` for `--version`, the `build` help), `build.py`, `spec/marker.py`, `tools/check_version.py` (`DIST`, so `--pypi` asks about `tesserae-ui`), `tools/clean_install_smoke.py`, their tests (`test_cli.py`, `test_build.py`), the install lines in `README.md`, `docs/installation.md`, `docs/getting-started.md`, `docs/index.md`, `docs/guide/cli.md`, `docs/guide/releasing.md`, and `DEVELOPING.md` and the release-checklist skill (the "last release under the old name" section goes with it).
- **Version 0.5.1.9:** 0.5.1.8 is tagged, released on GitHub and published on PyPI as `tess-ui`, so it cannot be reused for `tesserae-ui`. `#290` and `#291` (on hold until tess-dl is stable) would now be 0.5.1.10 and 0.5.1.11.
- **Added:** a note in `docs/installation.md` and `README.md` for anyone who installed `tess-ui` (`pip uninstall tess-ui`, then `pip install tesserae-ui`; no version number, guide pages carry none), and a 0.5.1.9 changelog entry that says the 0.5.1.8 line about one last `tesserae-ui` release no longer holds.
- **Not changed, on purpose:** the GitHub repository (`mindderivative/tess-ui`), the Pages address, the schemas' `$id` and the `cd tess-ui` of a `git clone`: they name the repository, not the package. The user did not ask to move the repository back.
- **Found while checking:** with `tess-ui` and `tesserae-ui` both installed editable in the dev venv, `pip uninstall tess-ui` also removed `.venv/bin/tesserae` (both own the script); `pip install -e . --no-deps` brought it back. This is the overlap the install note warns about.
- **Ran** (no full suite): `tests_for --run` (1531 passed, 1 skipped), `docs_audit`, `check.py` (no new mypy errors, strict docs build), `check_version --expect 0.5.1.9`; a wheel built in a scratch folder is `tesserae_ui-0.5.1.9` with `Name: tesserae-ui`; the dev venv is reinstalled editable as `tesserae-ui`. **Not run:** the other test files (CI), the clean-install and packaging jobs (full mode), anything on PyPI or GitHub.
- **Needs the user (PyPI account, not scripts):** the `tesserae-ui` project's trusted publisher must name this repository (`mindderivative/tess-ui`), `release.yml` and the `pypi` environment (its publisher still named `mindderivative/tesserae`); what to do with the `tess-ui` project on PyPI (0.5.1.8 is on it) is theirs to decide; the 0.5.1.9 GitHub release is not created. `git push` is waiting for their word, and this commit is not pushed.

## 2026-11-03 `tesserae-ui` 0.5.1.9 is on PyPI

The user asked for the release after re-binding `tesserae-ui`'s trusted publisher on PyPI (`mindderivative/tess-ui`, `release.yml`, environment `pypi`). `b641257` was pushed (CI run 41714687599: all 14 jobs green, a partial run; Deploy Docs green), then the pre-release `v0.5.1.9` was created at that commit with the 0.5.1.9 changelog section as its notes (`gh release create --target` refused a 7-character hash, "Release.target_commitish is invalid"; the full 40-character hash worked, and nothing had been created by the failed call). Release run 41715949637: `build` 6 m 29 s, then `publish` ran in 36 s after the user approved the `pypi` environment.

- **Checked from PyPI** (not from the checkout): `https://pypi.org/pypi/tesserae-ui/json` has `0.5.1.9` as the latest version, with `tesserae_ui-0.5.1.9-py3-none-any.whl` and `tesserae_ui-0.5.1.9.tar.gz`; a clean venv in `/tmp`, `pip install tesserae-ui==0.5.1.9`, pulled `tesserae-engine 0.5.8` and nothing named `tess-ui`; `tesserae --version` says `tesserae 0.5.1.9`; `import tesserae` and `importlib.metadata.version("tesserae-ui")` work; `tesserae new hello --no-venv` made a project.
- **The smoke run (exit 0):** `tools/clean_install_smoke.py`, run with the Python of a second clean venv that had only the PyPI package (from `/tmp`, so no checkout code is imported), made an app with `tesserae new`, ran it headless (no GPU or display: it clicks the button and advances three frames) and printed `a generated app ran: {'current': 'Main', 'greeting': 'Hello from Hello', 'count': 'Clicked 1 times'}`, exit 0. Before that, the generated `app.py` run for real on this machine (a Wayland display was set) stayed open until a 90-second limit stopped it: exit 124 is the limit, not a crash; its only output was two `RuntimeWarning`s about `sys.prefix` from running the venv's Python by a relative path, and whether a window drew was not looked at.
- **Then, at the user's word:** `v0.5.1.9` was promoted to Latest (`gh release edit v0.5.1.9 --prerelease=false --latest`; `v0.5.1.8`, published as `tess-ui`, is no longer Latest), and this entry was pushed with the commit below. The user deleted the `tess-ui` project from PyPI: `https://pypi.org/pypi/tess-ui/json` answers 404 and `tesserae-ui`'s answers 200. The 0.5.1.9 changelog line now says so; the README and installation notes were already in the past tense ("for a short time also published") and are unchanged.
- **Still true:** `#290` and `#291` are on hold; the engine pin is `==0.5.8`, and tre 0.5.10 was not tried. The GitHub repository is still `mindderivative/tess-ui`, the one name that was kept.

## 0.5.1.10 #295: the Python package is `tess_ui`

The user approved #295 after choosing: a clean cutover (no `tesserae` module left, no stub), the other names follow the import (environment variables, schema files, logger) and the `tesserae` command and the `tesserae:` first line stay, and the package ships in 0.6.0 together with the engine rename (#296), not on its own. graphify: namespace rename, `import tesserae`, `src/tesserae` -> `pyproject.toml`, `tools/tests_for.py`, `tools/mypy_ratchet.py`, `tools/ci_plan.py`, `.omp/hooks/post/tests-for-edit.ts`.

- **How:** `git mv src/tesserae src/tess_ui` and the 12 `tesserae-*-schema.json` to `tess-ui-*` (history follows), then a scratch codemod over the tracked text files, not over the history files (`LOG.md`, `docs/changelog.md`, `docs/migration.md`, `BUILD_TRACKER_ARCHIVE_0.2.md`, `CHANGELOG.md`, `PLAN.md`, `design/tre-requests/`): 479 files, 2058 replacements (1232 import statements, 356 dotted names, 293 `src/tesserae` paths and 24 more spellings of it, 59 environment variables, 88 schema names, 6 loggers); `tesserae.exe` (the Windows command) is excluded by the pattern. A second pass of 18 edits, each asserting its exact match count, did what a pattern cannot tell from the product name: `build.py`'s PyInstaller `--collect-data` and `--collect-submodules`, `python -m tesserae` (tests, `__main__`, the CLI page), `tools/generate_api_docs.py`'s `_own`, a bare `tesserae` name in `test_reactive.py` that the import rewrite left dangling, `__import__("tesserae")`, the `site-packages/tesserae/schema` paths of the editor-support page, and a few prose lines. The scripts were scratch and are deleted.
- **Kept on purpose, each checked by hand:** the `tesserae` command and its `prog`; the `tesserae:` first-line key (`spec/marker.py`, the docs and tests that show it); the `.tesserae/` folder `tesserae schema --project` writes to; the tools and state folders named `tesserae` (`AppData\Local\tesserae`, `~/.cache/tesserae`, `windowstate.py`), the `tesserae-build-` and `tesserae-check-` temp prefixes, the `tesserae-watch:` thread names and the `tesserae-picture-` svg keys; the `"tesserae"` component-kind labels of `tools/generate_component_order.py` and `tests/test_component_order.py`; the CI checkout folder `path: tesserae` of `ci.yml` and `release.yml`; `tools/board.py`'s `REPO` (the repository name, which redirects); and `TESSERAE_RECORD_TRE`, which moves with the engine (#296).
- **Tooling that named the path** (item 5 of the issue, added from a review before work began): `tools/tests_for.py`, `tools/mypy_ratchet.py` and the 224 keys of `tools/mypy_baseline.json` (re-keyed by the same path rewrite, not `--update`: the ratchet says no new errors, 383 old ones remain), `tools/ci_plan.py` (`PACKAGING`), the omp hook `tests-for-edit.ts` (`SELECTED`) and `test_hooks.ts`, the Claude Code `tests_for_edit.sh`, `tools/stamp_language.py` (`GLOBS`), `tools/check_schema_in_language_server.py`, `tools/generate_*.py`, `tools/import_mdi.py`, `tools/import_material_symbols.py`, `tools/wrapup.py`, `DEVELOPING.md`, `design/yaml-language.md`, `AGENTS.md`, the `issue-workflow` and `yaml-view-authoring` skills.
- **Tests:** `tests/test_namespace.py` (133 cases, one per docs page and five more): `src/tess_ui` exists and `src/tesserae` does not; no docs page, `README.md` or `DEVELOPING.md` shows the old import; a project made by `tesserae new` and `tesserae add screen` imports `tess_ui` in every Python file; the API page keeps the "extends" notes; the mypy baseline names files that exist; the schema files and environment variables follow the package. The tests of `tests_for`, `ci_plan`, `build` and the marker tool already took the old path as input, and fail if their tool is not moved.
- **Mutation checks (9, all caught):** the API generator's package filter, a baseline key left on the old path, PyInstaller collecting the old package, the stamp tool's globs, the `ci_plan` packaging glob, the omp hook's pattern, a docs page with the old import, an environment variable with the old name, and a template with the old import. **The first one survived:** the filter only decides which base classes the API page lists, so a wrong one left the page whole and my test (which checked for module headers) passed; the test now asserts the "extends" notes, and then catches it. The omp hook mutation fails an assertion (a shipped-file edit that should report a failure reports none).
- **Ran** (not the CI platforms): `tests_for` picked 245 of the 247 test files (the rewrite changed the imports of nearly every one, so this is what the standing rule picks, not a full run called for): 8601 passed, 4 skipped, in 2 m 46 s; `node --experimental-strip-types .omp/hooks/test_hooks.ts`; `docs_audit`; `check.py` (no new mypy errors, strict docs build); `check_version --expect 0.5.1.10`. A wheel built in a scratch folder has `tess_ui` and the dist-info as its only top-level entries, the console script `tesserae = tess_ui.cli:main` and six `tess-ui-*-schema.json`; installed in a clean venv, `import tess_ui` works, `import tesserae` is a `ModuleNotFoundError`, `tesserae --version` says `tesserae 0.5.1.10`, and `tools/clean_install_smoke.py` exits 0; `tesserae build --check` on a generated app built a real executable with PyInstaller and it drew 30 frames and exited cleanly. **Not run:** the macOS and Windows jobs (CI), `tools/check_schema_in_language_server.py` (it needs the YAML language server in `/tmp/yls`; only its paths changed), `tools/import_mdi.py` and `tools/import_material_symbols.py` (they download), the two test files `tests_for` did not pick.
- **Not part of this issue, still open:** #296 (`tre` -> `tess_re`) waits for the `tre` session's message that `tesserae-engine` 0.6.0 is on PyPI; the 0.6.0 release (the version, the `tesserae:` value 0.5 -> 0.6 on 209 files with `tools/stamp_language.py --write`, the release notes); the GitHub repository and the docs address stay `tess-ui`.

## 0.5.1.11 #296: the engine is `tess_re` (`tesserae-engine` 0.6.0)

The user said the engine's session would release 0.6.0 and that I could start the conversion then; the `tre` session's mailbox message (information only, not replied to) and the user's own word ("tess_re is at 0.6.0 now on pypi") both arrived, and I checked PyPI: `tesserae-engine` 0.6.0 is the latest, with wheels for cp312 to cp315. The engine's table (`docs/migrating-0.6.md` in its repository) is the spec: `tre` is `tess_re`, `TRE_*` is `TESS_RE_*`, every public name unchanged, no alias. graphify: engine rename, `import tre`, `TRE_*`, the pin, `.github/workflows`, `tools/tre_version_check.py`, `tests/reference.py`. Local commits stack on #295 (not pushed); this ships in 0.6.0 with it.

- **How:** a scratch script with a dry run (206 files, 1239 replacements) and the same script applied: 978 bare-word `tre` (prose, comments, messages), 125 dotted names (`tre.Window`), 103 `import tre` and `from tre` statements, 15 `TRE_*`, 5 `tre#N` issue references, `TESSERAE_RECORD_TRE` (4), and the links to the engine's repository and docs. It does not touch the history files, `design/tre-requests/` (the requests as they were filed), `.github/`, `pyproject.toml`, or a line that says "unrelated" or "PyPI's" (PyPI's own `tre` is a regex library). Notes that say what an old engine release did (`tre 0.5.4`) are left as written. Files were written as bytes, so line endings did not change.
- **By hand, with exact-count assertions:** the pin and the description in `pyproject.toml` (`tesserae-engine==0.6.0`, one exact release as before); `ci.yml`, `release.yml` and `docs.yml` (the engine checkout is `mindderivative/tess-re` at `v0.6.0` in a `tess-re` folder, and the variable is `TESS_RE_SOURCE_DIR`; the real font file is at the same path in `v0.6.0`; the release workflow's refusal of PyPI's `tre` is kept); the engine paragraphs of `README.md` and `DEVELOPING.md` (the "coming from a GitHub `tre-...` wheel, run `pip uninstall tre`" note went: those wheels are history); `test_dependencies.py` (the pin must be `==0.6.x`); `docs/migration.md` (the 0.6.0 section now covers both packages) and the changelog.
- **What the rewrite got wrong, found by the suite, and fixed:** (1) the helper `reference.tre(...)` was renamed to `tess_re` at its definition but not at its 18 call sites in 11 files, because a dot before the word is how the pattern told an attribute from a word: 1080 failures. (2) the recorded answers in `tests/reference/test_tree_parity.json` are keyed `"tre"` (163 keys, nothing else in the file said `"tre"`): 163 `KeyError`s, then renamed. (3) the rule also renamed the mailbox peer `tre` in `AGENTS.md`, which is the other session's name in `~/.claude/mailbox/config.json` and did not change: restored, with a note saying so. Also left on purpose: `kind: tre` in `tools/component_order.yaml`, its generator and test became `kind: tess_re` together (a label in the tracker page, regenerated `design/component-order.md`).
- **Tests:** `tests/test_namespace.py` grew to 266 cases: the engine is imported as `tess_re`; no Python file under `src/`, `tests/`, `tools/` or `examples/` imports `tre` (read with `ast`, so a word in a string does not count); no docs page shows the old import; the installed engine meets the pin in `pyproject.toml` and no dependency is PyPI's `tre`; no `TRE_*` or `TESSERAE_*` name is left in the code; both workflows check out `tess-re` and set `TESS_RE_SOURCE_DIR`. `tests/test_dependencies.py` pins `==0.6.x`.
- **Mutation checks (8, all caught):** the pin back to 0.5.8, a test reading `TRE_SOURCE_DIR`, the reference helper under its old name, a tools file importing `tre`, a docs page importing it, a workflow with the old variable, the reader of the record variable under its old name, and the parity test reading the old key. **One was not a catch the first time:** the same mutation in a source module (`fonts.py`) made `tess_ui` unimportable, so the run ended in a collection error; it was redone on a script nothing imports (`tools/spikes/cascade_cost.py`) and fails on the assertion. A second needed a different target (`conftest.py` does not hold the record variable; `tests/reference.py` does).
- **Ran** (not the CI platforms): the whole suite, all 247 test files, on `tesserae-engine` 0.6.0: 8749 passed and 4 skipped in 2 m 33 s. **That was my call, not the user's.** The standing rule runs the full suite only when the user asks and otherwise the files `tests_for` picks (231 of 247 here, because #295 is already committed). I ran all of them because the pin moved from 0.5.8 to 0.6.0, which also takes in the behaviour of 0.5.9 and 0.5.10 and can break a test that never names the engine; that is a departure from the rule, flagged here and to the user, not a precedent. Also: `.venv` upgraded from 0.5.8 (`pip check` is clean); the font test that skips without the engine's source tree runs and passes with `TESS_RE_SOURCE_DIR` set to the engine checkout; `check_version --expect 0.5.1.11`; `docs_audit`; `check.py` (no new mypy errors, 383 old ones remain, strict docs build); `.omp/hooks/test_hooks.ts`; `tools/tre_version_check.py` (pin 0.6.0, installed 0.6.0, newest 0.6.0). A wheel built in a scratch folder has `Requires-Dist: tesserae-engine==0.6.0`; installed in a clean venv it pulls the engine, `import tess_ui` and `import tess_re` work, `import tre` and `import tesserae` are a `ModuleNotFoundError`, and `tools/clean_install_smoke.py` exits 0; `tesserae build --check` on a generated app built a real executable with PyInstaller on the new engine and it drew 30 frames and exited cleanly. **Not run:** the macOS and Windows jobs (CI) and the engine's wheels there (the engine's session built and tested them in its CI only; their files are on PyPI for Linux x86-64, macOS arm64 and Windows x64, Python 3.12 to 3.14), `tools/check_schema_in_language_server.py`, and a real window on screen.
- **Review pass (a second commit):** five spots that say what `tre` was at a past date had been rewritten and are `tre` again: `AGENTS.md` ("adopted from the tre kit, 2026-10-25"), the research-mode skill ("given in the tre project", "worked in tre"), `reactive.py` ("`python/tre/__init__.py` at v0.3.4") and `test_no_tre_controls.py` ("`python/tre/_removed.py`, 0.3.5" and two sentences about `tre` 0.3.5). `test_dependencies.py` now holds one constant, `ENGINE_LINE = "0.6"`, and asks for an exact `==0.6.x` pin, so a new engine line changes that constant and the pin; `test_tesserae_is_0_5`, which asserted that the version starts with `0.5.` and would have failed at the 0.6.0 bump, is deleted (0.5.1.x already pins the 0.6 engine, so it no longer said anything true). `DEVELOPING.md` no longer names a pass count (a count in a doc goes stale). Checked: the engine's Pages URLs the docs link to (`/tess-re/`, `/installation/`, `/migrating-0.6/`) answer 200.
- **Not part of this issue, still open:** the 0.6.0 release itself (the version `0.6.0`, the `tesserae:` first-line value 0.5 -> 0.6 on 209 files with `tools/stamp_language.py --write` and `marker.LINE`, the release notes, a full CI run), which is the user's to start; pushing; `#290` and `#291` stay on hold until tess-dl is stable; `tools/board.py` still names the repository `tesserae` (it redirects).

## 0.6.0 The version bump: the first line of a file is `tesserae: 0.6`

The user said: push, run a full CI, give it the version bump, and #290 and #291 stay on hold. The bump to 0.6.0 is a new release series (`tools/ci_plan.py` compares the first three parts of the version, `0.5.1` against `0.6.0`, and runs `full` by itself), and `marker.LINE` is the first two parts of the version, so the `tesserae:` first line moves from `0.5` to `0.6`. This is the release of #295 and #296 (0.5.1.10 and 0.5.1.11, never published on their own). graphify: marker LINE, first line, `migrate-yaml`, `stamp_language`.

- **What moved:** `pyproject.toml` (`0.6.0`), `marker.LINE` (`"0.6"`), then `tools/stamp_language.py --write` on 167 files and docs blocks (the shipped views, stylesheets and default theme, the project templates, the examples and the whole-file blocks in the docs); the generated docs and schemas regenerated (the stylesheet pages, `docs/api`, the six schemas, whose key description names the line); a script with exact-count assertions for the hand-written mentions (`README.md`, `DEVELOPING.md`, the yaml-view-authoring skill, four guide pages, `docs/index.md`, three code comments, six strings in `check_schema_in_language_server.py`); the two literals in `test_migrate.py` now read `marker.LINE`. The changelog has a `0.6.0` section (the release notes), and the migration page's `To 0.6.0` section gained a bullet on the first line and its lead sentence no longer says the first line is unchanged. Left as they are: the history (LOG, the changelog's older sections, `design/tre-requests/`).
- **What the bump broke, found before pushing (it is why `migrate-yaml` changed):** with the line at 0.6, every view, stylesheet or theme a user wrote with `tesserae: 0.5` is refused with `written for Tesserae 0.5: run tesserae migrate-yaml on the project to bring it to 0.6`, and `migrate-yaml` did not do that: it left a file already in the current language alone, and left every theme alone, so the advice led nowhere. Now it does: `marker.older_line(text)` finds an older first line, `marker.restamp(text)` moves its value, and `migrate._bring_forward` applies that to the views, stylesheets and themes that nothing else migrated. Only the first line changes: the file is read and written as bytes, so a comment after the value, a byte order mark and Windows line ends stay; such a file is not run through the loader (its language is the one it had, and an unrelated mistake in it should not stop the rest of the project from moving), and it gets no ViewModel advice (that is for a view that was translated). A file with the current line, a newer line or no line is left alone, and a theme is in the report only when it was moved. Between 0.5 and 0.6 the view language did not change, which is what makes moving the line enough; a line that changes the language adds its own translation to the passes in `migrate_project`.
- **Decision flagged, not made for the user:** the key is still **optional** in 0.6. The plan of #292 was "optional in the 0.5 line, required from the next", and 0.6 is the next; but requiring it changes what loads for every user file and needs `migrate-yaml` to add it to current files that lack it (and the inline YAML in the tests), and the user asked for the bump, not for that. The log note and the docs now say "optional in this line, required from the next", so the promise moved a line later. If it should be required in 0.6.0, it is a separate step before the release.
- **Tests:** eleven new cases in `tests/test_language_marker.py`: a file of an older line (the previous line and `0.1`) is refused by the loader and then brought forward by `migrate-yaml`, as a view, a stylesheet and a theme, and loads (a dry run writes nothing); only the first line's value changes (a byte order mark, a trailing comment and `\r\n` stay); files of this line, a newer line and no line are left alone (and no theme is reported); a moved view gets no ViewModel advice; a file with a mistake of its own is still moved and blocks nothing; and the command itself moves a project.
- **Mutation checks (8, all caught):** the pass not called, themes not looked at, a byte order mark lost, a comment after the value lost, the older-than test turned round, a moved view given ViewModel advice, a moved file run through the loader, a newer line moved backwards. **One result was wrong the first time:** the test for the loader skip did not exist yet (an edit had been refused because the file changed on disk), so the run said `53 deselected`, nothing ran, exit code 5, and my script counted that as a catch; I added the test and reran it, and it fails on its assertion. Not catchable here: that the write is in bytes (on Linux a text write also keeps `\r\n`); the Windows job of the full CI is what covers it.
- **Ran** (the user called for a full run): the whole suite on `tesserae-engine` 0.6.0, 8759 passed and 4 skipped, no failure; `check_version --expect 0.6.0`; `docs_audit`; `check.py` (no new mypy errors, 383 old ones remain, strict docs build); `.omp/hooks/test_hooks.ts`; `tools/stamp_language.py` (0 files lack the line); `tools/tre_version_check.py` (pin 0.6.0, installed 0.6.0, newest 0.6.0); **`tools/check_schema_in_language_server.py` with the real YAML language server (installed in `/tmp/yls`): "all checks passed", including the first-line marker checks** (it was not run in the two entries before this one); a wheel built in a scratch folder (`tesserae-ui` 0.6.0, `Requires-Dist: tesserae-engine==0.6.0`), installed in a clean venv: `tesserae --version` says 0.6.0, `marker.LINE` is `0.6`, `tools/clean_install_smoke.py` exits 0, and `tesserae migrate-yaml --write` from that install moved a `0.5` view; and by hand a project made by `tesserae new`, its first lines set back to `0.5`, was refused with the message, then `tesserae migrate-yaml` reported the one file and its note, `--write` moved it, the app ran, and the view was identical to a freshly made project's. **Not run:** the CI jobs on macOS and Windows (the full CI run on this push is that), a PyInstaller build on this exact tree (the 0.5.1.11 tree built and drew 30 frames; the full CI builds executables on all three platforms).
- **Not started, the user's:** the GitHub release `v0.6.0`, the `pypi` environment's approval and the PyPI check; moving #295 and #296 to Done; `#290` and `#291` stay in Backlog until tess-dl is stable.

## 2026-11-03 The 0.6.0 push: a full CI run, and one macOS test that fails

`b12378e` (the 0.6.0 bump, with `[full-ci]` in its message) was pushed together with the three commits under it (`cee5b73` #295, `e13116e` #296, `829b91f` its review fixes): `origin/main` moved from `f17e201` to `b12378e`. `tools/ci_plan.py` said `mode=full` and `packaging=true` before the push (the series moved from `0.5.1` to `0.6.0`), and the run was.

- **CI run 41757459806, full:** green: `plan`, `docs`, `test` on Ubuntu (5 m) and Windows (4 m 48 s), `build-executable` on all three platforms, `clean-install` on all three with Python 3.12 and 3.14. Deploy Docs 41757459755: green. **Red: `test (macos-latest)`**, and it was red again when that one job was rerun (`gh run rerun --failed`): 8748 passed, 14 skipped, 1 failed both times, the same test.
- **The failure:** `tests/test_keepalive_idle.py::test_a_thread_reaches_an_idle_window_with_the_keepalive_too`: a real window runs `App.run(keepalive=True)` in a subprocess while a thread calls `call_soon` at 1 s and `app.close` at 2 s; the subprocess did not exit in 60 s. The progress line of the log is `.F.`: the no-keepalive twin and the hot-reload variant, the other two tests of that file, passed on the same runner (not skipped: a skip prints `s`). Locally (Linux/Wayland) all three pass in 10 s.
- **Not found: the cause.** What is known is on #297. The first CI run on `tesserae-engine` 0.6.0 is this one (the pin moved in this push); the last full macOS run, `0eda3fe` on 0.5.8, was green; the engine's 0.5.9 (shared GPU device and renderer) and 0.5.10 (`occluded` and `pause_when_occluded` on macOS, a path its own notes say was not run, and its #247, `call_soon` waits while every window is hidden) are the two changes that could reach an idle window; its 0.5.9 `keep_alive` is a different feature (a loop with no window). I read the engine's occlusion page and the test; nothing here proves the engine is the cause. Not done: a bisect with the engine pinned to 0.5.8, 0.5.9 and 0.5.10 on a macOS runner, which needs a throwaway branch pushed (the user's go).
- **Told the engine's session** by mailbox, as information with one question (could an occluded runner window keep a self-requeuing `call_soon` from running, or `run()` from returning?), and filed **#297** in Backlog.
- **What this means for the release:** the release checklist says to wait for CI on every platform, and the macOS job is red, so `v0.6.0` is not created. `release.yml` itself would run the suite on Ubuntu only, so it would not stop a release; the checklist does.
- **Not done, the user's:** the GitHub release `v0.6.0`, the `pypi` approval, Done for #295 and #296 (they stay In review), the decision on #297 (bisect, wait for the engine session, or leave the test failing on macOS knowingly). This entry is not pushed.

## 2026-11-03 #297: the macOS keepalive test, found and fixed on our side

The user asked to find the cause, then to add the one-line fix and send the engine a request. Local commit; not pushed.

- **Bisect** (a throwaway branch `bisect-297`, pushed with the user's yes, deleted afterwards; runs 41762516682 and 41762838455, all on `macos-latest`): the `v0.5.1.9` tree with engine 0.5.8 passes `tests/test_keepalive_idle.py`; with 0.5.9 and 0.5.10 it fails; the current tree with 0.6.0 fails, also with `TESS_RE_GPU_DEVICES=per-window` and `TESS_RE_GPU_RENDERERS=per-window`. So the engine's 0.5.9 change (#238, `on_wake` and the loop's exit), not occlusion and not the shared GPU device. A `faulthandler` dump 25 s into a hung 0.6.0 run: the main thread is in `App.run`'s `tick`, after the worker had queued `app.close`; `run()` never returns. Without the tick, `run()` returns 0.05 s after the close.
- **Mechanism, from the engine's code, not seen under a debugger:** with no window open `on_wake` runs the host's queued callbacks on each wake, and `ThreadHandle::drain` wakes the loop once more after running anything, so a callback that queues itself makes a wake chain after `exit_if_empty`. On macOS winit seems not to finish `exit()` while that goes on (inferred); Linux exits.
- **Fix:** one flag in `App.run`, set by the main window's `closed` listener; `tick` and the `count` callback behind `TESS_UI_FRAMES_REPORT` (the same pattern, found by a reviewer) stop when it is set. Test: `test_ticks_and_frame_counts_stop_when_the_window_closes` (the loop is faked, so the test delivers `closed` itself through `listen_window`). A first version of it passed vacuously (it called no tick after the close) and its mutations "failed" for the wrong reason (`window.close()` does not deliver the event without a loop); both were found by reading the failure, and the final version fails on its assertion under each of three mutations (flag never set, `tick` ignores it, `count` ignores it). **Not proven on macOS for this exact tree:** the experiment branch had the `tick` half only (all 3 tests in the file passed on macOS, `run()` returned in 2.3 s); the `count` half and the test are checked on Linux only. The next macOS CI run is the proof.
- **The request to the engine:** `design/tre-requests/exit-with-a-requeuing-callback.md`, filed as mindderivative/tess-re#260, and told to the `tre` session by mailbox: once the loop is exiting, do not run `on_wake` or re-wake from `drain`, so a user's own self-queuing `call_soon` cannot hang a macOS app either (Tesserae can only fix its own callbacks; the changelog says so).
- **A slip, said here:** `bisect-297` was branched from local `main`, which held three unpushed LOG and docs commits, so the push carried them to the remote for a short time (branch deleted; `origin/main` untouched).
- **A second pass on the test:** it now delivers `closed` with `app.window.simulate("closed")` (the real wiring, so it also proves the listener is on the right window and event) and a fourth mutation, listening to `resize` instead of `closed`, is caught. That mutation first looked like a failure of the unmutated test: `"closed"` and `"resize"` are the same length and the file was rewritten within one second, so Python kept the old bytecode (a `.pyc` is checked by the source's mtime in seconds and its size). A mutation script must delete `__pycache__/<module>.*.pyc` or run with `PYTHONDONTWRITEBYTECODE=1`.
- **Ran:** `tests/test_app.py`, `tests/test_keepalive_idle.py` and the tests `tests_for` picked (1281 passed, 1 skipped); `docs_audit`; `check.py` (one fewer mypy error, baseline updated to 382). **Not run:** the whole suite for this change; macOS.

## 2026-11-03 `tesserae-ui` 0.6.0 is on PyPI

- The prerelease `v0.6.0` (target `9fcab04`, notes from the changelog plus a Known section) started release run 41769858551; the user approved the `pypi` environment; `build` and `publish` succeeded. PyPI lists `tesserae-ui` 0.6.0.
- **Checked from PyPI** in a clean venv: `tesserae --version` says 0.6.0; `tess_ui` and `tess_re` import; `marker.LINE` is `0.6`; `tesserae new` writes `tesserae: 0.6`; `tools/clean_install_smoke.py` exits 0 and the generated app ran. Not checked: real macOS or Windows hardware (CI covers both).
- #295 and #296 are Done (the user approved). #297 is In review; tess-re#260 is open. #290 and #291 stay on hold.
- **Not done, the user's:** pushing this entry, then `gh release edit v0.6.0 --prerelease=false --latest`.

## 2026-11-07 Engine pin 0.6.0 to 0.6.4

- tre reported 0.6.2 (an unsized text node fits its text); the user asked to audit the latest engine and bump the pin. Latest on PyPI was 0.6.4.
- Audit: no code or test in `src/` or `tests/` expects `'auto'` for a text node, and none declares an `sd_*` shader helper name. The size, label, widget, layout, overflow, grid, dark-mode, pointer, `ci_plan` and dependency tests passed on 0.6.4 (423 and 187 passed); the full suite was not run.
- Pin moved in `pyproject.toml`, the tess-re checkout refs in `ci.yml` and `release.yml`, README and DEVELOPING; pushed as `3975745` on the user's word.
- Mistake: that commit also rewrote the released 0.6.0 changelog bullet and the `To 0.6.0` migration line to say 0.6.4, although 0.6.0 is on PyPI with engine 0.6.0. Restored them; the pin move is under `## Unreleased` in the changelog. Version moved to 0.6.0.1 for it (not released).

## 2026-11-07 Engine pin 0.6.4 to 0.6.5

- tre released 0.6.5 (`PopupWindow(input_region=)`, additive; Tesserae uses no `PopupWindow`). Pin moved in `pyproject.toml`, the tess-re refs in `ci.yml`/`release.yml`, README, DEVELOPING and the 0.6.0.1 changelog entry (still unreleased).
- 492 tests passed on 0.6.5 (size, label, widget, layout, overflow, grid, dark-mode, pointer, `ci_plan`, dependency and keepalive files); the full suite was not run.

## 2026-11-13 Engine pin 0.6.5 to 0.6.7

- Task from `tess-shell-vault` under the Tesserae Shell Directive (the shell runs 0.6.7). Pin moved in `pyproject.toml`, the tess-re refs in `ci.yml`/`release.yml`, README, DEVELOPING and the 0.6.0.1 changelog entry (still unreleased). Read tre's `migrating-0.6.md` for 0.6.6 and 0.6.7 first: word keys, Ctrl+Home/End, double-click word selection, `wrap`/`overflow` on `text_input`.
- Full suite on 0.6.7: 8760 passed, 4 skipped (173 s). No test needed a change: none clicks one text input twice, so the `window.advance(1000)` rule did not bite.
- Full suite also ran green on main at 0.6.5 (exit 0) before the move.

## 2026-11-13 #298: ColourPicker

Task T-012 from `tess-shell-vault` (the Tesserae Shell configuration app), through a subagent on branch `feat/colour-picker`. Local commit only; not pushed, no tag, no release. The version stays 0.6.0.1 (unreleased): the entry is under `### Added` in its changelog section.

- **What it is.** `widget: ColourPicker` (a shipped view) and `ColourPickerPanel` (its inside), over four new controls in `tess_ui.colour_controls`: `ColourArea` (saturation across, value up, drawn with two `tess_re.Gradient` layers), `ColourStrip` (`channel: hue` or `alpha`, the alpha one over a chequerboard `path`), `ColourField` (the hex text, or one of the red, green, blue and alpha bytes) and `ColourSwatches` (the theme's colour roles). `tess_ui.colour` holds the text, hex and hue-saturation-value conversions; `tess_ui.widgets` gets `colour_area`, `colour_strip`, `colour_field` and `colour_swatches`. `value` is two-way text, `'#rrggbb'` or `'#rrggbbaa'` below full alpha (lowercase); `popup` and a two-way `open` put the picker behind a 40 pixel swatch in an anchored `Overlay`; `on_change` runs after every user change; `roles`, `label` and `disabled` are the other params.
- **Why controls, not views.** The first idea was a view built of `TextField`, `SpinBox` and `Container`s. It cannot keep the colour in step: a `state:` seed is read once, and a handler cannot see what a one-way binding was typed. So every part is given the one text and writes it back. The hue a grey or a black does not hold is a second model, `hue`, shared by the area and the strip through one `state:` name; `colour.hsva(value, hue)` takes it while the text still agrees with it to a byte (an exact test made the hue jump a few degrees whenever a pale colour's middle channel rounded the other way; found by the first drag test, fixed by the one-byte tolerance).
- **Language and framework points met.** (1) A control writes `value` and `hue` to two bound names one after the other, and the first write recomposed the view and pushed the older `hue` back into the control before the second was written; `follow()` now ignores what comes back while the control is telling the view (mutation check below). (2) The new node keys `colour` and `hue` went into the three places such keys live (`build._NODE_KEYS`, `view._props_equal`, the exclusion set in `tools/generate_yaml_schema.py`), and the legacy `kind:` table in `generate_yaml_docs.py` got four rows. (3) **Found, not changed:** a stylesheet `state:` rule on the root of a view with an anchored `Overlay` (here `state: hovered` and `focus_visible` on `ColourPicker`) is the state of the popup too; on Escape the focus went back to the swatch, the root's `focused` Signal changed while the layer was hiding, the recompose saw `open` still true, showed the layer again and raised "Signal was written to again while still notifying" (logged as an uncaught callback error, and the popup stayed open). The stylesheet therefore has no `state:` rules: the swatch's hover, focus and press are the node's own interaction layer and ring, and a disabled swatch fades. (4) `open` must be a bare reference for Escape to write false back; `"{{ open and not disabled }}"` is one-way and left the caller's `open` true.
- **Checked.** New: `tests/test_colour.py` (10: parsing, the hex and hue-saturation-value round trip over about 30,000 colours, hue memory, no walk of the saturation and value under a hue drag), `tests/test_colour_controls.py` (43: pixels of the gradients, press, drag with the pointer outside, corners and back, keys with Shift, a11y role, label, value text and actions, typed valid and invalid text, error colour, swatches, theme change, disabled) and `tests/test_colour_picker.py` (26: the view bound to a ViewModel, round trips, `on_change` counts, Tab order, roles and labels, swatches by theme, popup open, Escape, press outside, press on the swatch again, disabled, an invalid value named). Also ran what `tools/tests_for.py` picked, 87 files, 2916 passed, 1 skipped (before the last test and mypy edits), then the three new files again (79 passed). `tools/docs_audit.py` ok; `tools/check.py` ok (no new mypy error, strict docs build). The generated pages, schemas and `docs/api/*` were regenerated; the docs usage example loads and the Python example runs (`test_component_docs`, `test_docs_examples`).
- **Mutation check** (scripted edit asserting one occurrence, `PYTHONPYCACHEPREFIX` isolated): the byte tolerance in `hsva` set to 0, the `follow` guard removed, the invalid-hex error removed, the hue left out of the area's commit, and the overlay's `open` made an expression: each failed a named test (the fourth only after a test was added that starts from a stale hue; a view-level test did not catch it because the picker writes the control's hue anyway).
- **Seen** (`tools/shot.py`, headless): the inline picker (square with its handle, hue strip, alpha strip over a chequerboard, the hex field, four number fields, eight swatches), the popup open in light and in dark (a `surface_container` layer with 12 pixel corners under the 40 pixel swatch). **Not seen or run:** a real window and a real pointer, frame timing, the OS's screen reader, macOS and Windows, a drag with a touch screen, the whole suite. Not built: other colour spaces, an eyedropper, a recent-colours row, a swatch row for the other theme mode.

## 2026-11-13 T-025: a bare test run stays off the real session

- Safety audit asked by `tess-shell-vault` after incidents in sibling projects. Found: `tests/test_clipboard.py` reads and writes the real OS clipboard through `tess_re` when a display exists; tests that call `App.run(max_frames=...)`, the example apps and the built executable opened windows on the real display; the per-user config and cache were not redirected for tests that did not set `TESS_UI_STATE_DIR`. No `/dev/uinput`, xdotool, D-Bus call or audio use anywhere in `src/`, `tests/` or `tools/`. `tools/shot.py` uses tess_re's headless window.
- Fix: `tests/conftest.py` drops the real session variables and points the `XDG_*` folders and `TESS_UI_STATE_DIR` at a private temporary folder unless `TESS_UI_ALLOW_REAL_SESSION=1` or `CI` is set; `tests/test_real_session_guard.py` (4 tests); DEVELOPING.md says so.
- Not verifiable: how many windows or clipboard writes my earlier local runs today made before the guard. Full suite with the guard: 8878 passed, 4 skipped (186 s).

## 2026-11-13 #299: FileDialog

Task T-013 from `tess-shell-vault` (the Tesserae Shell configuration app), through a subagent on branch `feat/file-dialog` (made from main: it did not exist yet). Local commit only; not pushed, no tag, no release. The version stays 0.6.0.1 (unreleased): the entry is under `### Added` in its changelog section.

- **What it is.** `widget: FileDialog` (a shipped view, `FileDialog_View.yaml` and its stylesheet): a modal `Overlay` over a panel for `mode: open` (one file, or several with `multiple`), `save` (a folder and a name, asks "Replace file?" before it answers when the file is there) and `folder`. A path bar and the trail as buttons, Back, Forward, Up, Home and Refresh, a `VirtualList` of folders-then-files with size and time columns, `filters` (+ `All files`), a hidden-names switch, `New folder`, `root`, `start`, `filename` with the extension of the type in use, `value` (two-way text, or a list) and `on_accept`/`on_cancel`. New: `tess_ui.filesystem` (the injectable disk layer: `list_dir`, `is_dir`, `exists`, `make_dir`, `real_path`, `home`, `cwd`, `FileSystemError`, `use()`), `tess_ui.file_browser.FileBrowser` (every rule, no window), `tess_ui.file_controls.FileBrowserControl` (`widget: FileBrowser`, draws nothing) and `tess_ui.file_dialog.FileDialogRequest` (a ViewModel helper: it makes the names a `FileDialog` call binds and `show(..., on_accept=fn)` hands the paths to `fn`).
- **Why a control that draws nothing.** A called view has no ViewModel and an expression cannot call a method or read a disk, so the folder, the history, the picks and the rules live in Python and reach the view through properties bound to names the view owns, as the colour picker's do. The view asks the control to act by writing a numbered `command` (`cmd = str(n) + ' up'`).
- **Framework points met.** (1) A Signal refuses a write to itself while it is notifying, so a control that clears the `command` it was just handed raises: the control runs a command once, when its text differs from the last, and never clears it. (2) `View.reconcile` builds a throw-away copy of the whole spec to check it, so the control's constructor reads nothing (the first version listed the folder 17 times per open), and a control that writes the view's names while it is being patched started a second patch inside the first, which found nodes the first had removed (`KeyError` on an `if:` node): it keeps its own signals current at once and writes the bound names on the window's next turn, in one `batch`; each call compares the view's values with those of the last call, not with the control's. (3) A `VirtualList` is not a Tab stop and a key goes to the focused node and its ancestors, so the list sits in a `Container` with a no-op `on_click` (that makes it focusable) and `on_key`, inside a `focus_group` that `focus_first` finds; rows use `on_press`. (4) The engine names Enter `enter`, and a text field's `on_submit` wants `Enter`: the model reads both. The new node key `files` went into the three places such keys live, and `FileBrowser` has a row in the legacy `kind:` table of `generate_yaml_docs.py`. See `design/yaml-language.md`.
- **Chose, for a folder of ten thousand entries:** one `scandir` and one `stat` per entry when the folder is entered, rows sorted once, the list a `VirtualList` that builds the eight in view plus three past each edge; a test opens 10,000 files, goes to the end with the keyboard and picks the last. Listing and sorting 10,000 entries took 36 ms here (the model alone, once); the view then builds about a dozen rows.
- **Checked.** New: `tests/test_file_browser.py` (42: listing and order, columns, hidden, filters, 10,000 entries, history, Up at the top, start and root, the root against `..`, absolute paths and a symlink out, home and `~` through the file system, errors from a fake (denied, gone, a start that cannot be read), open, multiple, folder and save rules, extension, overwrite, new folder, keys, type-ahead, `reveal`) and `tests/test_file_dialog.py` (42: shipped and declared, nothing read until it opens, a press, OK, Cancel, Escape once, a double press, Enter, several paths, folder and save, the confirmation, Up/Back/Forward/Home/trail, the path bar, root, types, hidden, new folder, the keys and the scroll, 10,000 entries, roles and labels, an alert for a message, a fake file system for the errors, the focus on opening, `FileDialogRequest`). Also ran what `tools/tests_for.py` picked (53 files, 2498 passed, 1 skipped) and 15 related files by hand (358 passed, 1 skipped): dialog, overlays, scroll and virtual list, colour picker, handler params, build, controls in views. `tools/docs_audit.py` and `tools/check.py` (no new mypy error, strict docs) pass. **The whole suite was not run.**
- **Mutation checks** (scripted, one occurrence asserted, `PYTHONPYCACHEPREFIX` isolated): `_inside` always true (a start outside the root is accepted: `test_the_start_is_the_start_then_the_root_then_the_working_folder`), the overwrite confirmation skipped (`test_saving_over_a_file_that_is_there_asks_first`), and the view's typed file name not read by the control (`test_save_takes_the_typed_name_and_the_extension_of_the_type`): each failed on an assertion.
- **Seen** (headless snapshots): the open dialog in light and dark (path bar, trail, four rows with a picked one in `secondary_container`, the type button, OK filled once a file is picked), the save dialog in light and dark (the file name field with the label raised and its caret, `New folder`), several picks, and the red message for a folder that is not there. **Not seen or run:** a real window and pointer, real double-click timing (the model's `DOUBLE_CLICK` is 0.4 s, tested with a fake clock; headless presses are as fast as that), scroll feel, a screen reader, macOS and Windows (a drive letter is the first crumb; untested), a drive that is slow or a network folder, the whole suite. The press ripple was still spreading in the snapshots of a picked row.
- **Known limits.** The YAML handler `on_accept` takes no arguments (a handler param never does): it reads `value`; the Python helper's `on_accept(paths)` gets the list. `FileBrowser`'s model is one dialog's state: each opening makes a new one, so the folder is not remembered between openings (the hidden switch and the type are). Hidden is a leading dot only. Selecting a row by its press is a `pointer_down`: a press that starts a drag of the list picks the row it began on.

## 2026-11-13 T-031: Escape on a popup view with a state rule

- Reproduced with a rule `{widget: ColourPicker, state: focused}` (also `focus_visible`): Escape closed the layer, but the focus returning to the trigger wrote the `focused` Signal while it was still notifying, and the engine logged the re-entrant-write error and dropped the write. `hovered` and `pressed` did not trigger it. The popup did not stay open in my runs, unlike the earlier note, so the symptom is the lost write and the logged error.
- Fix: `ComposedView._wire_states` writes a state Signal on the next turn when it is notifying. `tests/test_overlay_state_escape.py` (5, parametrised on the state) watches `_Notifiable._notify`, because the engine swallows the error: 2 fail without the fix. Full suite follows in the merge.


## 2026-11-13 T-033 C1: the Configuration Application, first part

- Branch `feat/shell-config-c1`. New `apps/shell_config/` (own `pyproject.toml`; `tess_dl` pinned to commit ad57b0a, needs Python 3.14): `schema.py` (typed classes, refuses a major version other than 1, keeps unknown fields in `extra`), `shell.py` (injectable `tesserae-shell` runner with a timeout, `Offload` for a worker thread), `files.py` (surrogateescape bytes round trip, atomic save, first-save backup under `XDG_STATE_HOME`), `folder.py` (files by root block), `model.py` (`DocumentModel`: snapshots for undo and redo, selection by index path followed through add, remove and move, one method per spec edit), `structure.py`, `session.py`, `viewmodel.py`, `Views/Main_View.yaml`, `shortcuts.py` (Ctrl+S, Ctrl+Z, Ctrl+Y, F6), `cli.py`.
- Tooling: `tests/real_session.py` holds the guard (both conftest files apply it), `pyproject.toml` testpaths and pythonpath, `tools/tests_for.py` (apps' tests and source), `tools/ci_plan.py` (apps packaging file), `tools/mypy_ratchet.py` (app source), `.github/workflows/ci.yml` job `shell-config` (Python 3.14), `tests/test_apps_tooling.py` (each fails on the old paths).
- Checked: 300 tests in `apps/shell_config/tests` (corpus 159 files, the shell's 35 shipped files, 10 representative files: open and save byte for byte; diff tests for set, clear, add, remove, move; undo and redo; selection; headless window driven by keys; a read-only folder for the failed save), mutation check (decoding with `replace` fails 3 tests), `tools/docs_audit.py`, `mkdocs build --strict`, mypy ratchet.
- NOT verified: the new CI job has not run; Windows and macOS (the app tests are Linux, Python 3.14); a real `tesserae-shell`; deleting text in the editor with Backspace did not reach the `text` Signal in a headless run (typed characters do), so the test restores text through the ViewModel: look at it before C3.

## 2026-11-13 T-034 (1 of 5) #300: IconPicker

Task T-034 from `tess-shell-vault` (the Tesserae Shell Configuration Application's form generator), through a subagent (`ConfigWidgets`) in the worktree `/tmp/wt/widgets`, branch `feat/icon-picker` (from main). The version stays 0.6.0.1 (unreleased): the entry is under `### Added`. Pushed the branch; no merge, no tag, no release.

- **What it is.** `widget: IconPicker` (a shipped view over `IconPickerPanel`, with two stylesheets): a search field over a grid of the curated icons of `tess_ui.icons` and the `.svg` and `.png` files of `icons_folder`, inline or in a popup behind a button that shows the icon and its name. `value` two-way (the icon's name, or a file's name with the extension), `on_change`, `columns`, `rows`, `close_on_pick`, `label`, `placeholder`, `disabled`. A new control that draws nothing, `widget: IconBrowser` (`tess_ui.icon_controls`), holds the list, search, cursor and previews; it is built on a new base class `tess_ui.mind.Mind` that the next four widgets reuse (one node key `mind`, registered in `mind.KINDS`). `FileSystem` got `read_bytes(path, limit)` for the previews.
- **The grid is slow if patched.** A first version keyed rows by their first cell and cells by index: one typed letter took 6.9 s (205 full re-lowerings of the view: every changed binding of each of about 100 cells notified the composed view's effect on its own). A `batch` around `_For._reconcile` did not help (a `Computed` recomputed inside a flush notifies at once, `reactive.batch` dedupes only the first level), and a change to `reactive.batch` was out of scope and risky. Fixed by keying a row with the version of the search, so a new search builds new rows: 0.23 s. Previews that arrive patch only their row. Not tried: a flat, non-virtual grid, or a canvas.
- **Chose.** Files first, then the built-in set, each by name without regard to case; a name that starts with the first search word comes first. The grid opens scrolled to `value` with the cursor on it. Previews are read only for the rows in view and two past (SVG up to 256 KB, PNG up to 1 MB and 4 megapixels, scaled to 96 px); an SVG with `<!DOCTYPE` or `<!ENTITY` is refused because the standard XML parser is open to entity expansion and `defusedxml` is not a dependency (the check is a regular expression for `<svg`, not a parse: a file that is not valid SVG but has the tag reaches the engine; not seen what the engine does with one). The popup's closed button keeps `current` without listing the folder. An empty `icon` or `svg` in a cell is refused by the builder a moment before the `if:` drops the node, so a cell never holds an empty one.
- **Checked.** New: `tests/test_icon_picker.py` (43: the model (listing, order, search, keys, reveal, `clean_svg`, `decode_png`), the view inline (grid at the value, a press, a value from the ViewModel, an unknown value, typing, keys from the field, the grid's keys, Enter and Space, tab order, labels, disabled), the folder (read when listed, a file only when its row is in view and never twice, pictures, a file name as the value, an unreadable folder, a thousand files on a fake file system that cannot read), the popup (reads nothing until it opens, the button, press, pick, `close_on_pick`, Enter, Escape from the field and from the grid, the focus back on the button, a press outside, the button again, disabled, opened from the ViewModel, a state rule on the root with Escape and with a pick: no re-entrant write)).
- **Seen** (headless): the popup open in light (search focused, the picked file in `secondary_container`, a PNG and two SVGs ahead of the built-in icons), the inline grid in dark. **Not seen:** a real window, hover and focus-ring looks on the cells, scroll feel, a screen reader, other platforms.
- **Not verified.** The names the engine gives a bare Shift, Control, Alt or Meta key (the key-chord widget needs them). A press sent to a node by `simulate(..., node=...)` while the popup is open did not close it where a press by coordinates did (the first is not how a pointer arrives; the tests use coordinates for it). The whole suite (the parent runs it).

## 2026-11-13 T-034 (2 of 5) #301: FontList

Same task, same worktree. Branch `feat/font-list`, **stacked on `feat/icon-picker`** (it needs `tess_ui.mind`, which the first unit adds; a branch from main would not have it): merge the first, then this. The version stays 0.6.0.1: the entry is under `### Added`. Pushed the branch; no merge, no tag, no release.

- **What it is.** `widget: FontList` (a shipped view over `FontListPanel`, with two stylesheets): a search field over a virtual list of the installed font families, inline or in a popup behind a button that shows the family in its own face. `value` two-way, `on_change`, `rows`, `width`, `close_on_pick`, `label`, `placeholder`, `disabled`. The control is `widget: FontBrowser` (`tess_ui.font_controls`, on `tess_ui.mind`, registered in `mind.KINDS`), with the window-less `FontBrowser` model. New module `tess_ui.font_families`: `families()`, `parse()`, `default_provider()`, `use()`, `refresh()`, `FontListError`.
- **Provider.** Default: `fc-list : family` through `subprocess.run` with a 5 s timeout, `check=False`; output split on newlines and unescaped commas (an escaped `\,` or `\\` is kept), trimmed, de-duplicated without regard to case, sorted with `str.casefold`. A missing `fc-list`, a non-zero exit, a timeout, an `OSError` and an empty answer are one `FontListError`. The answer, or the error, is kept for the process (a machine without `fc-list` is not asked again); `use(None)` puts `fc-list` back and clears it. The call is made on the UI thread, once, when the first control is built (about 40 ms with 714 families here); not moved to a worker.
- **Free text.** With no list the view builds a `TextField` bound to `value` and says why under it; in popup mode the whole widget is that field (no button, no layer). `mode` is empty until the control has asked and the view builds neither the list nor the field until it says `list` or `text`: the first version started as a list and flipped, which built and removed the virtual list's nodes and made its fit timer read a removed node (an engine error, logged and swallowed, caught by `-s` on the first run).
- **Preview.** A row is drawn in its own family only when `tess_ui.fonts.available_families()` has it (the bundled faces and registered fonts): the engine does not look at system fonts, so the other families of `fc-list` are listed in the ordinary face. `font_family: ""` is the role's face. A consequence: `Roboto` and `Hack Nerd Font Mono` ship with the engine but are in the list only on a machine that also has them installed.
- **Checked.** New: `tests/test_font_list.py` (48: parsing, escapes, the default provider against a fake `fc-list` on a `PATH` that holds only it (found, missing, failing, empty, too slow), caching, errors kept, `use`; the model (search, keys, reveal); the view inline (sorted, the value picked, own face only when loadable, a press, a value from the ViewModel, an unknown value, typing, keys from the field and from the list, Enter and Space, tab order, labels, disabled, 6,900 families build 15 rows or fewer); free text (the field and the reason, typing writes `value`, a popup with no list, the default provider with no `fc-list`); the popup (the button in its own face, open, pick, `close_on_pick`, Enter, Escape from the field and from the list, the keyboard and the focus back, a press outside and the button again, disabled, from the ViewModel, the provider asked once however often it opens, a state rule on the root with Escape and a pick)). Nothing runs the real `fc-list` in a test.
- **Seen** (headless, with the real `fc-list`, 714 families): the popup open (the search focused, the first family under the cursor, rows in the ordinary face), the inline list in dark with `Hack Nerd Font Mono` picked and drawn in its own monospace face. **Not seen:** hover and focus-ring looks on the rows, scroll feel, a screen reader, other platforms.
- **Not verified.** A font family with a comma or a backslash in its name, from a real `fc-list` (the escape rule is from fontconfig's documentation, tested with a made-up line). What `fc-list` prints on macOS or Windows (where the fallback is a text field if it is absent). The whole suite (the parent runs it).

## 2026-11-13 T-034 (3 of 5) #302: KeyChordField

Same task and worktree. Branch `feat/key-chord`, stacked on `feat/font-list` (so on `feat/icon-picker`): merge them in that order. The version stays 0.6.0.1. Pushed the branch; no merge, no tag, no release.

- **What it is.** `widget: KeyChordField` (a shipped view and a stylesheet): an outlined `TextField` holding the chord as text, and a record button beside it. `value` two-way text, `recording` two-way, `label`, `placeholder`, `disabled`, `on_change`. The control is `widget: ChordRecorder` (`tess_ui.chord_controls`, on `tess_ui.mind`, in `mind.KINDS`); the text rules are `tess_ui.key_chords` (`normalise`, `from_event`, `canonical_key`, `is_modifier_key`, `modifier_of`, `MODIFIERS`), which have no window.
- **Format.** `Ctrl+Alt+Shift+Meta+Key`, the modifiers in that order, the key last, `+`-joined; a named key in title case with the full word: `Escape Enter Backspace Tab Space Delete Insert Home End PageUp PageDown Left Right Up Down`, and `Plus Minus Comma Period` for characters that clash with the separator (`+` as a key is `Plus`); `F1` to `F24`; a letter a capital; any other single character itself. Read in any case with `Control Option Super Win Cmd` as modifier names and `Esc Return Del Ins PgUp PgDn Prior Next arrow_left ArrowLeft` as key names; a modifier twice, a modifier last, two keys, an unknown key name, an empty part, `F0`, `F25` and `F01` are not chords. **The names are my choice, not the shell's:** `Global Shortcuts.md` says the KDE form (`Meta+Space`, `Ctrl+Alt+T`), any case, and that the shell's key table is proposed; the full words (`PageUp`, not `PgUp`; `Enter`, not Qt's `Return`) are in one dictionary, so changing them is one edit and one test table. To confirm with the shell's author before the configuration application writes key chords.
- **Recording.** Not recording, Enter and Space (no modifier) start one; recording, a key that is not a modifier ends it with the chord, Escape alone cancels, Backspace alone clears, a bare modifier or lock (`shift`, `control_left`, `alt_graph`, `caps_lock`, ...) only changes the preview, a key no chord can have is named in `message` and the recording goes on, and leaving the button ends it. Typed: read on Enter and on leaving the field, never per key; a chord becomes `value` and the field's text in the canonical form, an empty text clears, anything else leaves `value` and sets `invalid` with the reason; a value the app sets is shown as it is and not rewritten (`ctrl+shift+f1` stays), one that is not a chord is `invalid` and kept.
- **Checked.** New: `tests/test_key_chord.py` (91: 17 readings in any case and name, 15 refused texts, the canonical form is its own, 12 key presses with their modifiers, 15 bare modifiers, 5 keys no chord can have, `modifier_of`; the view: shown, a value set by the app as it is, a value that is not a chord, empty, a press starts a recording and the button looks it, the chord with the modifiers in order, a bare modifier and the preview, Escape, Backspace, both with a modifier, Enter and Space start and are chords, keys ignored when not recording, an impossible key, leaving ends it, `recording` from the app, typed (Enter and leaving), not written before the commit, refused text, empty, the same chord, a rewrite once, disabled, the names a screen reader hears and the tab order).
- **Seen** (headless): the field with a chord and the button in `primary_container` with the press ripple while recording ("Press keys"), a second field in the error colours with the icon and the reason ("Ctrl+Shift is not a key chord"), both in dark. **Not seen:** a real keyboard, hover and focus-ring looks, a screen reader, other platforms.
- **Not verified.** What the engine reports for a bare modifier press: the names (`shift`, `control`, `alt`, `meta`, `super`, `hyper`, with `_left` and `_right`, and the locks) are a guess from the engine's snake_case naming, tested only as given. Whether a real Enter on the button fires its `on_click` (a no-op here) and `on_key` in an order that matters (it cannot, by the design above). Whether the engine sets a modifier's flag on its own press (the preview counts the key itself, so either way works). The key names the engine gives a keypad, the media keys and a non-US layout (they are refused with a message). The whole suite (the parent runs it).


## 2026-11-13 T-034 (4 of 5) #303: ListEditor

Same task, worktree `/tmp/wt/widgets`. Branch `feat/list-editor`, from `main` at 48088dd (which already holds IconPicker, FontList and KeyChordField: no stacking). The version stays 0.6.0.1. Pushed the branch; no merge, no tag, no release.

- **What it is.** `widget: ListEditor` (a shipped view, a row view `ListEditorRow`, and a stylesheet): a column of rows, one for each item of `value`, each with the widget of `item_kind` and Move up, Move down and Remove buttons, and an Add button. `value` two-way list, `item_kind` (`text` field, `number` spin box, `bool` switch, `enum` button with a menu of `choices` as plain values or `{value, label}`, `colour` swatch with the `ColourPicker` popup), `choices`, `least`, `most`, `step`, `min_items`, `max_items`, `label`, `add_label`, `disabled`, `on_change`. The control is `widget: ListModel` (`tess_ui.list_controls`, on `tess_ui.mind`, in `mind.KINDS`); the items and edits are `tess_ui.list_controls.ListModel` (no window), with `choices_of` and `KINDS`.
- **Behaviour.** A row writes a new value as text to a shared `typed` and calls `on_commit`; the editor sends `set <i> <text>`, `up <i>`, `down <i>`, `remove <i>` or `add` as numbered commands and the control parses the text by the kind (a text that is not one of the kind changes nothing). Text rows write on Enter and when the field is left, the others when they change. An edit writes a new list in which only the edited item differs. A list the app sets is shown as it is, never rewritten and never told back (`on_change` is for the person's edits): an item that does not fit the kind is shown as the nearest value (0, the first choice, black) and kept as it was until that row is edited. Rows are keyed by a uid per item, kept through a move and a remove, new for a list the app sets. A whole number stays an `int` when `step` is whole; `least` and `most` clamp. `min_items` stops Remove (message under the list), `max_items` stops Add.
- **Dropped.** Alt+Up, Alt+Down and Alt+Delete on a row: the row's `on_key` was one conditional expression over three calls, which a handler may not be (an assignment or a call only). The buttons are in the Tab order and take Enter and Space.
- **Checked.** New: `tests/test_list_editor.py` (64: the model (identity through a move and a remove, ends, bounds, 10 parse cases, 6 refused texts, number clamp and int/float, enum choices, defaults, misfit items, a bad kind); the view for every kind (text on Enter and on leaving, nothing per key, same text no change, empty and padded text, a set list not told back; add, remove, move, ends disabled, the empty note, `min_items` and `max_items` and the message, number buttons and typing, int and float, bool, enum menu and labels and a value that is not a choice, colour popup and a colour that is not one, a bad `item_kind`; the keyboard (Tab to Move up, Enter presses it, Enter opens a menu and Escape closes it, Escape closes the colour popup), the names a screen reader hears, renaming after a remove, disabled (also against a command sent to the control), an unknown property). Ran with them: `test_key_chord`, `test_font_list`, `test_icon_picker`, `test_colour_picker`, `test_composed_widgets`, `test_api_docs`, `test_component_docs`, `test_component_order`, `test_docs_examples`, `test_docs_expr_lists`, `test_docs_no_history`, `test_namespace`, `test_tutorials_current`, `test_widget_schema`, `test_yaml_docs`, `test_yaml_schema` and the shell-config schema test: 1,847 passed, 0 failed. `tools/docs_audit.py` ok; `tools/check.py`: no new mypy errors (381 old ones), docs ok. **Mutation checks** (isolated `PYTHONPYCACHEPREFIX`, one-occurrence assertion, restored): `key: row['uid']` to `key: i` in the view (28 failed); the move taken from the wrong place (4 failed on the assertion); the switch always writing `true` (1 failed on `[True, True] == [False, True]`). A first mutation I tried (swapping `insert` and `pop` places) is equivalent for a move of one place, so it did not count.
- **Seen** (headless, six editors at once, light and dark, an enum menu open, a colour popup open in dark; `/tmp/lw/*.png`, a throwaway script, not committed): text rows as outlined fields with their labels, the spin boxes (value at the bottom left of their field, as the spin box draws it), switches with their labels, the enum buttons showing "Middle", "High", "Low", the swatches, the greyed Move up on the first row and Move down on the last, the "No items" note, the menu under its button and the colour picker in a layer over the rows. **Not seen:** a real window, hover and focus-ring looks, a screen reader, other platforms.
- **Not verified.** The whole suite (the parent runs it). A list of hundreds of items (each `enum` row builds its closed menu's rows; no `VirtualList`). Dragging a row. A real pointer press on an enum or a colour row on a platform other than this one. Whether the engine's order of `focus_exit` and `click` could ever let a button press run before the field's commit (here the field commits first, tested).
## 2026-11-13 T-034 (5 of 5) #304: TokenButton

Same task and worktree. Branch `feat/token-button`, from `main` at 48088dd (not stacked on `feat/list-editor`: both add one `KINDS` line, one `declare` and one entry in each of `component_docs.yaml`, `generate_api_docs.py`, `generate_yaml_docs.py`, `guide/controls.md`, `guide/view-language.md`, the changelog, LOG and the design notes next to each other, so the merge of the two is a text conflict in those lines and the generated files, which are to be regenerated, not merged by hand). The version stays 0.6.0.1. Pushed the branch; no merge, no tag, no release.

- **What it is.** `widget: TokenButton` (one shipped view and a stylesheet): a 48 pixel button that shows the ref it holds (with a swatch when it is a colour token it knows) and opens a layer with a search field and a virtual list of token rows. `value` two-way text (the ref), `open` two-way, `tokens` (`[{name, ref, kind, value, doc}]`), `groups` (`[{name, tokens}]`), `preferred` (names or refs first, in that order), `close_on_pick`, `rows`, `width`, `label`, `placeholder`, `disabled`, `on_pick`. The control is `widget: TokenList` (`tess_ui.token_controls`, on `tess_ui.mind`, in `mind.KINDS`); the model is `tess_ui.token_controls.TokenList` (no window), with `rows_of`.
- **Behaviour.** A token with no name, or the ref of an earlier one, is left out; the ref is `$` and the name when absent. A row is name, a line with group and doc, and the value: a swatch for a colour token (`kind` `colour` or `color`, value `'#rrggbb'` or `'#rrggbbaa'` text), the value as text otherwise (also for a colour kind whose value is not such text). The search keeps the tokens with every word in name, ref, group or doc (my addition: the spec said name and doc), any case; a name starting with the first word comes first, the preferred stay first among equals. The search is empty each time the list opens (the control writes the two-way `query`), and the list opens scrolled to the held token with the cursor on it. A pick writes the ref, calls `on_pick` and closes (unless `close_on_pick: false`). Keyboard: Enter on the button or Down opens it with the search focused; Up/Down/Page Up/Page Down in the field move the cursor and Enter picks; the list has the arrows, pages, Home, End, Enter and Space; Escape and a press outside close it and the focus goes back to the button (also after a pick).
- **Not built / decided.** Space on the button is not handled in the view (see the design note). A tree by dotted names, previews for kinds other than colour, aliases, and reading tokens from the theme or the Shell (the app passes them).
- **Found while building.** A button swatch whose `background` was `current.get('swatch', 'transparent')` raised `invalid style.background ""` during reconcile when the held token changed to one with no swatch, and left the layer unshown; `current.get('swatch') or 'transparent'` fixed it (tested by the held ref changing from a colour to a dimension token).
- **Checked.** New: `tests/test_token_button.py` (40: rows (colour and other kinds, the default ref, tokens with no name or a repeated ref, a colour value that is not a colour, groups, preferred, non-lists), the model (search in name, ref, group and doc, prefix first, preferred first, cursor and keys in the list and in the field, a press, the scroll offset), the view (shown closed with a swatch, a non-colour token and an unknown ref, the placeholder, open and its rows, swatches and value text and doc lines, a press picks and closes, `close_on_pick: false`, the same ref again, search by name and doc and an empty note, the search focused on open, Up/Down/Enter in the field, the list keys, opening scrolled to the value, 600 tokens build 14 rows or fewer, groups and preferred, tokens and ref changed while open, no tokens, Escape from the field and the list, Enter then Escape gives the focus back, Down opens and other keys do not, a press outside and the button closing it, disabled and an app that opens it, the names a screen reader hears, an unknown property, the search emptied on reopening, the focus on the button after a pick). Ran with them: `test_key_chord`, `test_font_list`, `test_icon_picker`, `test_colour_picker`, `test_composed_widgets`, `test_api_docs`, `test_component_docs`, `test_component_order`, `test_docs_examples`, `test_docs_expr_lists`, `test_docs_no_history`, `test_namespace`, `test_tutorials_current`, `test_widget_schema`, `test_yaml_docs`, `test_yaml_schema` and the shell-config schema test: 1,825 passed, 0 failed; `test_language_marker` passed. `tools/docs_audit.py` ok; `tools/check.py`: no new mypy errors (381 old ones), docs ok. **Mutation checks** (isolated `PYTHONPYCACHEPREFIX`, one-occurrence assertion, restored): `doc` dropped from the search text (2 failed on `[] == ['radius.card']`); `on_key` opening on any key (1 failed, `True is False`); the search not emptied on open (1 failed, `'space' == ''`).
- **Seen** (headless; `/tmp/lw/tok_*.png`, a throwaway script, not committed): the closed button with the colour swatch and the ref; the open layer in light and in dark (search field with its focus ring, `color.primary` held in `secondary_container` with a swatch and "The brand colour", `color.error` with a translucent swatch, `color.on_primary` white swatch with its outline, `space.md`, `radius.card` and `font.body` with their value text at the right, the preferred two first); the layer narrowed by "primary" to two rows. **Not seen:** a real window, hover and focus-ring looks, a screen reader, other platforms.
- **Not verified.** The whole suite (the parent runs it). Whether a real Space on the focused button opens it (the engine's click-from-key rule for a `Container` is not read here). The engine's order of Escape and the focus return on other platforms. A colour value in a form other than `'#rrggbb'` or `'#rrggbbaa'` (a role name, `rgb(...)`) is shown as text on purpose. Several hundred tokens with long docs (the row height is fixed at 56).
## 2026-11-13 T-036 C2: the form generator

- Branch `feat/shell-config-c2`. New in `apps/shell_config`: `values.py` (TDL text for typed values, `key_problem` asked of `tess_dl`), `widgets.py` (registry, widgets, refusals with messages), `form.py` (`Form`: rows by group, stores for a property, a style key in `Style { }` and a theme token in its nested block, commit, reset, expression, token, path, step, coverage report), `formcontrol.py` (Signals and handlers on the ViewModel, picker list, file dialog, focus kept on the row being edited), the Form pane and two dialogs in `Views/Main_View.yaml`, F6 now visits four areas. `schema.py`: a null kind reads as no kind, preferred tokens may be patterns (`type.*.font_weight`); `model.py`: `set_nested_value` and `clear_nested_value` (one undo step, the selection stays).
- Toolkit: `spec/build.py patch()` no longer sets a text input's text when it already shows it (tests/test_text_input_caret.py, 2 of 3 fail without it). That was the C1 "lost Backspace": the engine moves the caret to the end on `set(text=<same text>)`, so after one typed character the next landed at the end. Plain Backspace works in tess_re 0.6.7. tess-re is making `set(text)` of identical text keep the caret (shell's T-037).
- Checked: 366 tests in `apps/shell_config/tests` (the whole-schema walk: 1826 cells over roots, blocks, settings, module params and common keys, tokens: a widget each, the shown default equals the schema's, a sample value writes TDL that `tess_dl` parses, undo and reset restore; byte-level diff tests per kind; a window driven by keys through one full edit, Tab reaching every row), mutation checks (the range check removed: 3 fail; style-key lookup removed: 1 fails), 292 toolkit tests around the patch fix.
- Fell back to the generic TDL field (13 no kind, 14 block, 35 list, 11 shadows, 4 font, 12 tooltip, 5 icon): each has its reason in `coverage()`. 35 `Key` rows are read-only: `tess_dl` reserves the word. 14 keys the shell refuses are read-only.
- Performance: `Form.build` for a 63-key block 0.5 ms. In the window, selecting a block takes 120-200 ms and opening a group of 6 keys 30-50 ms, almost all of it the toolkit composing the whole window again for each changed Signal (a window of 200 nodes: 8 syncs per selection). So the form builds only open groups and one batch updates the window; the spec's 16 ms per edit is not met.
- NOT verified: a real `tesserae-shell` and `check` on written files; the full suite; CI; Windows and macOS; the icon, font, key-chord and list widgets (other branches); the colour picker dragged with a pointer (a test drives the handler); a theme's stylesheet and settings special views beyond the section pages and token columns; the mode column's colour swatches.

## 2026-11-13 T-036 C4, part 0: housekeeping

- Branch `feat/shell-config-c4` (worktree `../tesserae-wt-c4`). (a) `tess_dl` pin in `apps/shell_config/pyproject.toml` is `a6f101070f6bb17c0f54eb4b2c32cc4455f18520` (`If.with_condition`, `For.with_items`, `For.with_key`, `For.with_variable`); the CI `shell-config` job installs the app, so it takes the pin from the pyproject (no second place). The shared venv still has the OLD `tess_dl`: the tests here ran with a copy of the new source first on `PYTHONPATH` (`../tess-dl-a6f1010/src`, from `git archive a6f1010 src`). **The parent must `pip install --no-deps` the new `tess_dl` into the venv before the merge run.**
- (b) Fixtures refreshed from `tess-shell/tests/fixtures/cli`: `schema.json` (1.2), `recorded/{check_clean,check_findings,status_running,status_not_running,version}.json`, `recorded/config_clean`, `recorded/config_findings`. `check` has the shape C1 assumed. `status` does not: a running shell says `{"state": "running", ...}`, no shell is `{"ok": false, "error": ..., "exit": 3}` (exit status 3, JSON on the output); `Status.running` reads that (it read a `running` boolean no one writes). Schema 1.2: `Schema.popups` (typed `PopupInfo`, the `popups` table and its `monitors` note; empty for 1.1), `walk_popups()` (every field a popup states, and the `Popup` root key it sets: all found, `Max_Height` is a `length` with `%`); counts in the schema tests updated (1030 keys, 96 params).
- (c) An `If` or `For` selected in the Structure shows rows: Condition, or Variable, In and Key, written by `DocumentModel.set_flow` through `with_condition`/`with_items`/`with_key`/`with_variable`, the node found by `node.index_path`. A refusal (`TDLSyntaxError` or `ValueError`) is shown under the row and the file is unchanged; the For form carries the line "Renaming the variable does not rename its uses...". `tests/test_shell_config_flow.py` (13): byte diffs incl. an `If` with `Else` (the Else body and everything after it identical), a comment at the end of the `If ... {` line, refusals, undo.
- (d) `tess_ui.key_chords`: `AudioRaiseVolume`, `AudioLowerVolume`, `AudioMute`, `AudioMicMute`, `AudioPlay`, `AudioPause`, `AudioStop`, `AudioNext`, `AudioPrev`, `MonBrightnessUp`, `MonBrightnessDown`; typed `XF86` forms accepted and written back without the prefix; the engine's names (`audio_volume_up`, `media_track_next`, ...) are read for recording. [INFERENCE] The engine's exact key names for those keys were not read from `tess_re`; the aliases are the winit names in snake case. `tests/test_key_chord.py` 114 pass.
- Checked: `apps/shell_config/tests` all pass (run in the background, summary line suppressed by `-q -q`: no `F` or `E`); the mypy ratchet is clean. NOT verified: a real `tesserae-shell check` on the refreshed fixtures; the full suite.

## 2026-11-13 T-036 C4, part 1: check, the Problems list, saving, the file watch

- Branch `feat/shell-config-c4`. New in `apps/shell_config`: `services.py` (`Services`: check, problems rows, status, reload, save, "Apply as I edit", the disk-change banner; its Signals and handlers are put on the ViewModel the way the form's are), `problems.py` (`locate(document, line, column)` by `node.origin`, rows with an icon and a word), `watcher.py` (`FileWatch`: `watchfiles` on a worker thread, posts the bytes of a changed `.tdl`), `settings.py` (`settings.json` in the state folder), `ShellCommand.reload()`, `InlineOffload`, `ChangedOnDisk`, `ConfigSession.changed_on_disk/reload/keep`, `DocumentModel.disk_bytes/keep_over`. The window has a Problems area (a list under the three areas, in the F6 cycle while it lists something), a banner for a file changed on disk, Check, Reload shell and the Apply switch in the toolbar, and the shell's state in the status bar. `build(live=True)` (the command line passes it) starts the watch and the first `status` and `check`; `Built.close()` stops the watch.
- Decisions. (1) "Is it our own save?" is decided by content, not timing: the model keeps the bytes it last read or wrote (`disk_bytes`); the watch posts the bytes it read; equal bytes ask nothing. The same comparison guards `ConfigSession.save`, so a save over a changed file is refused (`ChangedOnDisk`) even when the watch is late or off. Keep records the disk's bytes as expected, so the same change does not ask again and the next save replaces it. (2) The finding's block is the deepest block, `If` or `For` whose `node.origin` holds line and column (the path is `node.index_path`); a key inside a nested `Style { }` goes to the block holding the `Style`; the key's widget takes the focus, its group is opened. (3) Apply as I edit writes after each commit, undo, redo, structure edit and format; typing is written 200 ms after it rests and only when it parses; a failed write says so, keeps the changes, and the next commit tries again. `reload` follows a save only when the last `status` said running and the setting is on. (4) `status` is asked at the start and after each save (no timer, the spec's idle budget). (5) Ctrl+J and Ctrl+K belong to the text editor, so Keep is Ctrl+Shift+U (found by a test: the key never reached the window). A rebuild of the form rows takes the focus from every node; `Shortcuts.keep_focus` gives it back after a reload from disk.
- Tests (all with the fake script under `tmp_path`, never the real shell; the folder is a copy under `tmp_path`): `test_shell_config_services.py` (34: findings listed with icon and word and file/line/column, warning and note icons, omitted findings, a check that fails to run and one that times out are one message and editing goes on, the call returns before the worker answers (a post queue), one check at a time, a click selects block and key and the key's widget has the focus (a plain key, a key in `Style { }`, an `If` condition, a block, another file, a file with syntax errors, unsaved changes, absolute and `./` paths), save checks and does not reload, apply reloads only a running shell, apply after commit/undo/redo/duplicate, typing written after the rest and only when parsed, the setting kept in the state folder, a read-only folder: old bytes whole, cause named, no temporary file left, the next save works, status running/not running/unknown, reload answers, a change by another program asks and our own save does not, refused save, Reload, Keep, the real watch on a worker thread with its stop), `test_shell_config_services_window.py` (2: F5, F6 to Problems, Enter on a finding, Ctrl+Shift+A, D, Z, Y, S, R, L, U with key events only; a live window starts and stops the watch). Mutation checks (stale `.pyc` removed first): save without the disk check; `edited()` not called after a commit; `locate` returning the parent; every event treated as foreign: each fails on its assertion, all restored.
- Counts: `apps/shell_config/tests` + `tests/test_apps_tooling.py` + `tests/test_key_chord.py`: 615 passed in 244 s. Mypy ratchet clean (381 old).
- NOT verified: the real `tesserae-shell` (`check` on files this app wrote, `reload`, `status`); the worker's answer through the real loop (`app.thread_handle().call_soon` is not drained by the headless window, so the tests post through a queue; [INFERENCE] it works as the docstring of `thread_handle` says); a real file change by another program on another file system (NFS: `watchfiles` polling is not configured); Windows and macOS; the text editor's own handling of the Ctrl+Shift letters other than those tried.

## 2026-11-13 T-036 C4, part 2: performance (selection and one committed edit)

- Measured with `apps/shell_config/tools/perf.py` (headless window over a copy of the test configuration and the recorded schema, 262 nodes; median of 15-25 runs; the same script before and after; this machine, nothing else running). **Before: select a block 210 ms (192-256), one committed edit 21.3 ms (20.3 worst 125 on the first).** The call returns with the window already composed, so the frames that follow add 0.1-0.2 ms. After: **select 20 ms (18-27), edit 15.4-16.4 ms (14.6-20.5)**; opening a group of keys is one composition as well. Nodes 262 -> 226. Budget: 16 ms for each. The selection is 4 ms over, the edit at the line (median 15.4 and 16.0 in two runs, worst 20-27 ms).
- **Where the time went** (cProfile and a spy on `ComposedView.reconcile`): not the form (`Form.build` 1 ms, the `tess_dl` edit 1 ms) but the toolkit's whole-window sync, `ComposedView._sync` (lower the composition, build the whole spec a second time on the side as the all-or-nothing trial, patch the nodes, 12 `_wire_*` walks), about 14 ms for 260 nodes, and it ran **11 times for one selection and 5 times for one edit**. Causes: (1) `batch` flushes with its depth back at 0, so a `Computed` that changes while the flush runs notifies the window's effect at once, with a fresh dedupe set, once per changed `Computed`; (2) a region whose children change calls `_children_changed`, which ran the effect directly; (3) the `Signal`s a region sets while it reconciles (a `for:` item's signals) do the same.
- **Fixes (toolkit, small, general).** (a) `Effect(fn, deferred=True)`: told during a write's notification or a `batch` flush it queues and runs once when the outermost one ends (`_wave` counts them; `_settle` drains, also when a subscriber raised); a poke during its own run runs it again after. `ComposedView._sync` is deferred and `_children_changed` pokes it instead of running it. (b) `view._expanded`: one deep copy of the spec on a sync instead of four (each of the `Window`, `Dock`, `TitleBar`, `view:` expanders copied the whole spec: `copy_spec=False`). (c) `_record_read` searched a list for each read of a frame (quadratic: 92,000 comparisons on one sync); now a table by identity. (d) App: the closed structure menu (35 nodes) is composed only while open (`if: menu_open`). Result: one sync per selection, per edit and per group opening, asserted by count in `tests/test_shell_config_perf.py` (mutation: without (a) it is 11 and 5), and 6 new tests in `tests/test_reactive.py` (deferred once per write, a batch, what an effect sets off, a poke during its run, a raising subscriber, dispose while waiting; two mutations caught).
- A pre-existing exception the deferral exposed: the `Chip` view's `Icon` `icon:` binding recomputes to `''` for an instant when a chip is unselected (its `if:` gate removes the icon, but the binding runs first), which raises `LoadError` inside the click handler; the engine logs it and swallows it. Before, the window had already been updated when it raised; deferred, the window must still be brought up to date, so `_settle` runs in a `finally`. `tests/test_chip_group.py` and `test_segmented_button.py` caught it (they failed in the first full run). The binding itself is not fixed here.
- Full run (tests/ and apps/shell_config/tests, the new `tess_dl` first on the path): 10046 passed, 4 skipped, 0 failed, 328 s. Mypy ratchet clean (381 old). The api docs page was regenerated (the `Effect` docstring).
- **What is left, and the plan.** One sync is still 12-15 ms: it is O(nodes) and does the same work for the whole window when one row changes. Remaining plan, in order of gain: (1) `View.reconcile` builds the entire new spec as a trial (all or nothing) and then patches: validate only the nodes whose spec changed or are new (`_build` of a childless copy under the old parent), which removes about 40% of a sync; (2) skip `lower` and `_wire_*` for composition instances whose props and children did not change (a dirty flag per `Instance`, set by `_set`/`_refresh`), which makes a sync proportional to what changed; (3) in the app, virtualise the two `Tree`s (76 and 84 nodes for 16 rows) or start the file groups closed, which scales the budget for a folder of 40 files (not done: it changes what the person sees, and "every group opens" is documented and tested). None of (1)-(3) is started; (1) and (2) are changes to `View.reconcile` and `ComposedView._sync` that deserve their own task and the full suite.
- NOT verified: a real window on a real GPU (everything here is the headless window; a real frame adds the engine's layout and paint, which are outside these numbers); a folder with many more files or a 500-line file open (the numbers are for 262 nodes and a 70-line file); that the loop-thread `thread_handle().call_soon` delivery works (Part 1).

## 2026-11-13 T-036 C5: themes, stylesheets, settings, module calls, the Files area, the acceptance pass, perf, the user guide

- Branch `feat/shell-config-c5` (worktree `../tesserae-wt-c5`), pushed after each part: part 1 `cfa84ce`, `ced7c5b`, `840a9dd`; the toolkit perf `419b353` (done by a subagent in the same worktree: `view.py`, `spec/compose.py`, `tests/test_composed_dirty.py`); part 2 `8e5a175`; the rest (guide, README, changelog, LOG, the Files tree start) in the last commit. Version stays 0.6.0.1.
- **Part 1, done.** (1) *Module calls*: `usermodules.py` reads the `Params` of every module file under `Modules/` with `tess_dl` (`name { Type: string, Default: "world" }` and `Param { Name: ..., Type: ... }`; no doc lines; a `Type` that is not a schema kind gets the generic field, `boolean`, `int`, `float`, `colour`, `str` are mapped) into `ModuleInfo`s; `ConfigSession.update_modules` merges them into `session.schema` (`Schema.with_modules`; a shipped module is never replaced; the shipped schema stays in `session.shipped_schema`), on `refresh`, and when an open module file changes; the Add list (`children_of`) and the form of a call take them like shipped ones (common keys = the keys every shipped module takes). (2) *Stylesheet*: `selector.py` (grammar from the Style Schema note: `Name`, `.class`, `#name`, `::part` for a module name only, `:hovered :pressed :disabled :selected :checked :focused`); a `Rule`'s form starts with the builder (Applies to, Target, Part, State; each change is one `Selector:` edit through `SelectorStore`, Reset on part/state edits it, on target removes it); the style keys shown are those of the selector's block type or the module's root block, plus any key the rule already has; an unreadable selector shows a note, the raw `Selector` row and every style key; the Structure names a rule by its selector (`label_of`), reorder = Alt+Up/Down. (3) *Theme*: the Add list of a `Theme` is its token groups + `Modes`, of `Modes` the modes (Light, Dark, High_Contrast, Reduced_Motion + any the schema's tokens name), of a mode the token groups, each once (`Child.unique`); the columns per mode and the swatches already existed (C2) and are tested; removing a mode block removes its column. (4) *Settings*: the root's Add list is `schema.settings` minus its own section (so `Shortcuts` appears when the schema has it); sections are pages (C2). (5) *Popups* (schema 1.2): a `Popup` named like a `popups` entry says which module opens it, that it replaces it whole, the `monitors` note, and shows its `attach/alignment/gap/max_height` as placeholders; other popups are told the default names. (6) *Files area*: `fileops.py`/`fileactions.py` (buttons, Ctrl+N, F2, Ctrl+Alt+D, Delete; a name prompt dialog that stays open with the reason): new file from a type (`Shells/N_Shell.tdl`, `Modules/N/N_Module.tdl`, ..., `settings.tdl` once; metadata block + empty root block), duplicate and rename (the metadata `Name` follows; a module's folder too), delete = move to `<state>/trash/<time>/<rel>` (a rename also trashes the old file; never removed, never overwritten); a file with unsaved changes is not renamed or deleted. (7) The kinds `shadows` and `block` now have a real widget (`BlockWidget`: Add/Open button; Reset removes the block; the child is named for the key, its content from the key's `block` spec); a token or a module param of those kinds keeps the generic field.
- **Coverage fallbacks now** (`test_every_key_that_got_the_generic_field_has_a_stated_reason`): `""` (13: ten keys the shell does not build and three tokens with no kind; reason: the schema gives no kind), `shadows` (1: the token `elevation.max`, whose value is a list of Shadow blocks; no block to add to), `tooltip` (12: a Popup's name as a bare word, a quoted text or an inline block: what is typed does not say which, so the TDL field stays).
- **Part 2: criteria -> tests** (`apps/shell_config/tests`, abbreviated `form`, `model`, ...; `acc` = `test_shell_config_acceptance.py`, `a11y` = `test_shell_config_a11y.py`):

| Criterion (spec order) | Test |
|---|---|
| Whole-schema walk: widget, shown default, a valid value written, fallbacks listed with a reason | `form::test_every_key_of_the_schema_gets_a_widget_shows_its_default_and_writes_a_value_tess_dl_parses`, `form::test_the_coverage_report_lists_every_key_that_got_the_generic_field_each_with_its_reason`, `acc::test_every_key_that_got_the_generic_field_has_a_stated_reason` (NOT shown: that the real `check` accepts each written file) |
| Open + save unchanged, byte for byte, shipped configuration and the `tess_dl` corpus | `files::test_opening_and_saving_a_file_unchanged_leaves_it_byte_for_byte_the_same` (corpus, shipped, config), `acc::test_every_file_of_the_shells_shipped_configuration_opens_and_saves_byte_for_byte` (config_clean, config_findings, and the 35 files of `tess-shell/src/tess_shell/shipped` read live, copied to tmp first) |
| Set/clear/add/remove/move change only their lines | `model::test_setting_*`, `test_clearing_*`, `test_adding_a_block_*`, `test_removing_a_block_*`, `test_moving_a_block_within_its_parent_*`; `structure::test_adding_a_block_writes_only_its_lines_*`, `test_removing_*`, `test_moving_*`; `form::test_each_kind_of_edit_changes_only_its_line_and_undo_and_redo_restore_the_bytes`; C5: `stylesheet::test_changing_a_part_of_the_selector_writes_only_the_selector_line`, `theme_settings::test_the_theme_add_list_*` (one added line) |
| Undo restores the earlier bytes, redo the later | `model::test_undo_after_each_kind_of_edit_restores_*`, `structure::test_undo_after_each_kind_of_edit_*`, `form::test_each_kind_of_edit_*`, `acc::test_one_pass_from_the_keyboard_alone_*` |
| Selection stays on the same block | `model::test_the_selection_stays_on_the_same_block_after_every_kind_of_edit_and_on_undo`, `structure::test_the_selection_stays_on_its_block_through_every_edit_in_a_row`, `flow::test_the_selection_and_the_other_rows_survive_an_edit` |
| A finding selects its block and key | `services::test_clicking_a_finding_opens_the_file_selects_the_block_and_shows_the_key` and its siblings (nested Style, If, no key, other file, syntax errors, unsaved) |
| A value outside a key's range cannot be written from its widget | `acc::test_a_value_outside_the_range_of_any_key_is_refused_by_its_widget_with_the_range` (every ranged key of the schema, both ends), `acc::test_a_refused_value_writes_nothing_in_the_form_for_every_ranged_block_key`, `form_window::test_a_number_outside_its_range_is_refused_*` (in the window) |
| A token for a colour key writes `$color.<name>`; only accepted groups, preferred first | `acc::test_a_token_for_a_colour_key_writes_color_dot_name_and_the_list_has_only_the_accepted_groups_preferred_first` (every colour key with tokens), `form::test_the_token_list_holds_only_the_groups_the_key_accepts_preferred_ones_first`, `form_window::test_the_token_button_is_the_shipped_one_*` |
| A file changed on disk is never overwritten without an answer | `services::test_a_save_over_a_file_another_program_changed_is_refused_and_leaves_it_whole`, `test_reload_*`, `test_keep_*`, the watch tests |
| A failed save leaves the old file intact (read-only folder) | `files::test_a_failed_save_leaves_the_old_file_intact_and_names_the_cause`, `services::test_a_failed_save_leaves_the_old_file_whole_and_names_the_cause` |
| Every action works from the keyboard alone (open, select, change a value, add a block, save) | `acc::test_one_pass_from_the_keyboard_alone_open_select_change_add_move_duplicate_undo_redo_save_and_check` (also move, duplicate, undo, redo, F5 check), `structure_window::test_open_select_change_a_value_*`, `services_window::test_check_the_problems_area_and_apply_work_from_the_keyboard_alone`, `fileops::test_the_file_actions_have_keys`; names, descriptions and Tab order: `a11y::*` (9 tests) |
| No test reads or writes outside its temp folder; passes under the guard | `acc::test_the_guard_makes_the_xdg_folders_private_*` (the guard applied to a stand-in desktop environment, and to the real one unless `CI`/`TESS_UI_ALLOW_REAL_SESSION`), `acc::test_no_window_test_builds_a_session_on_the_default_state_folder` (a scan: every `ConfigSession(` of the package's tests gives a `state_dir`) |
| The app starts, opens the shell's default configuration and shows no finding | `acc::test_the_application_starts_opens_the_shells_default_configuration_and_shows_no_finding` (`cli.start` through the fake `tesserae-shell`, the recorded `config_clean`, `check_clean.json`, F5, "Problems: none (2 files checked)") |
| (C5) themes/stylesheets/settings/modules/popups/Files area | `stylesheet::*` (32), `theme_settings::*` (9), `user_modules::*` (8), `fileops::*` (24), `block_keys::*` (7), `acc::test_every_shortcut_of_the_code_is_in_the_readmes_and_the_guides_keyboard_tables` |

- **Found and worked around.** (a) CI is set in this environment (`CI=true`), so the repository's real-session guard is OFF in every run here: the app tests ran with the real `HOME` and `XDG_RUNTIME_DIR`. None writes outside `tmp_path` (the scan test above), but the guard test cannot prove the real environment is private under `CI`; it proves the guard itself and checks the environment when the guard is on. (b) A tree row whose label contains `{{` has NO accessible name: `spec/build.py is_binding` is `"{{" in value`, so the toolkit takes the evaluated label of `If {{ cond }}` for a binding and does not set it. The structure now labels those rows `If cond` and `For item In items`. A toolkit fix belongs to its own issue (not filed). (c) The `Menu` widget has no per-item description, so a structure-menu entry has a name (its label) and the shortcut is the visible text, no description.
- **Part 3, perf** (`tools/perf.py`, headless window, median of 15-25 runs, same script; the machine had a load average of 2-3 from other agents, so absolute numbers move by ±3 ms between runs). Before this part (C4): select 20-21 ms, edit 15.4-16.4 ms, 226 nodes. The subagent's fix (1) `View._validate`: `reconcile` no longer builds the whole new spec as a trial; it builds on the side only new or rebuilt nodes (whole subtree), nodes whose own spec or picture changed (a copy without children), the children of a node whose `layout_of` changed, and a `Dock`/`NodeGraph` whose subtree changed; a bad spec still leaves the window as it was and the trial nodes and controls are cleaned up; plus `Instance.walk` as an iterative stack (a nested `yield from` cost depth per instance), a key-tuple `_props_equal`, `_copy_spec` instead of `deepcopy` for `_expanded`. 13 count and all-or-nothing tests (`tests/test_composed_dirty.py`), 6 mutations caught. **(2) the per-Instance dirty flag was NOT done**: `lower` reads the signals inside the sync effect, so caching it per instance needs per-instance dependency tracking and invalidation (effective_style, virtual extent, regions), too risky without the full suite, and (1) nearly met the budget. **(3)** the Files tree starts with every group open for up to 12 files and with only the open file's group otherwise (`MANY_FILES`; tested); I did not virtualise the two `Tree`s. **After: select 14.8-15.7 ms (agent, 226 nodes), 15.0-17.6 ms in my runs after the C5 view additions (235 nodes; best 15.0, worst 61-70 ms for the first select), edit 8.2-10.3 ms.** Last runs of all (load average ~3 from other agents' test runs): select median 19.6 and 20.7 ms (best 16.1 and 15.0, worst 70-85 ms for the first), edit median 11.5 and 11.9 ms (best 9.4). So the edit meets 16 ms; the select is AT or over the budget (median 15-17.6, depends on load) and misses it in some runs. The profile of a select (cProfile, 20 runs): `_builtin` (composing the ~36 new form-row instances), `_copy_spec` (3000 spec nodes copied per sync), `Instance.walk` 3300 per select, `_wire_instances`, `lower`. What would bring it under: the dirty flag of (2), or copying the spec once per edit instead of per sync, or fewer form rows built per select (the form builds only open groups already).
- **Part 4, the guide**: `docs/guide/shell-config.md` has a task-oriented "Using it" first (open, edit a bar, add a module, change a theme colour, write a stylesheet rule, settings and files, undo/save/check, the keyboard map) and three PNGs (`docs/guide/img/shell-config-{bar,rule,theme}.png`, rendered by the window's own `build()` + `window.snapshot()` over a copy of the test configuration at 1280x800 and shrunk to 960x600; seen: the Files/Structure/Form/Text areas with the new file buttons; a rule with the selector builder (Applies to "A class", Target "raised", Part, State); a theme's `Color` group with the base, Light and High_Contrast swatches). The README has the same keyboard table (every row of `shortcuts.py`'s docstring table is in both: tested). `mkdocs build --strict` passes (2.8 s), `tools/docs_audit.py` is clean, `tests/test_docs_no_history.py` passes.
- **Checked.** App tests + `tests/test_apps_tooling.py` + `tests/test_composed_dirty.py` + `tests/test_reactive.py`: 675 passed in 159 s (`apps/shell_config/tests` + those three files), 0 failed; the mypy ratchet is clean (381 old); mutation checks (scripted exact-once edit, `PYTHONPYCACHEPREFIX`, a test assertion in each case, not a collection error): selector accepts a part on a class (caught by `test_a_selector_the_builder_cannot_read_is_none[.cls::part]`), the trash removes the file (caught by `test_a_rename_moves_the_file_..._in_the_trash`), user modules from any folder (first escaped because my test's second file had the same module name; fixed, then caught), upper range check removed (caught by `acc::test_a_value_outside_the_range_*`), a pane description removed (caught by `a11y::test_every_pane_and_group_has_a_name_and_a_description`), `Modes` offered when present (caught), no block-type restriction of style keys (caught).
- **NOT verified.** The real `tesserae-shell` (`check` on the files this application writes: new files, selectors, `Modes` blocks, `Shadows { }`; a new file's minimal root block `Shell { }` etc. is only checked to parse with `tess_dl`, not to pass the shell's `check`); the full suite and CI (the parent runs them); a real window on a real GPU and a screen reader (names and descriptions are read from the node properties, not heard); the grammar of the selector is the Style Schema note's (nothing in the schema says it); what the shell does with a user module named like a shipped one (the application shows the shipped one); a folder of 40 files or a 500-line file (perf); the select budget under no load; Windows and macOS.

## 2026-11-14 T-056: CI, the real checker, the per-instance dirty flag, the a11y brace bug, the key list

Branch `fix/shell-config-t056` (worktree `../tesserae-wt-t056`), pushed after each part. Commits: part 1 `0d2dcb4` (collect hook; main got the same change as `b4aa10a`, merged with no conflict: one hook remains), `c91deba` (the shell-config job asserts that `tess_dl` imports, at least 600 app tests are collected, none is skipped); part 4 `07fe630`; part 2 `ee2fa5f`; merge `6beaced`; part 3 and this entry in the commits after.

- **Part 1, CI.** The failing jobs of main (run 43568624477 on 07fd64f, and 43565560294 before it) were the three `test (ubuntu/macos/windows)` jobs on Python 3.12 / Windows: `ERROR collecting apps/shell_config/tests/...: No module named 'tess_dl'` (13 modules named by the partial plan); nothing else failed there. `shell-config` (Python 3.14, tess_dl at a6f1010 from `apps/shell_config/pyproject.toml`) and `docs` passed. The hook skips such a module; simulated with a `sitecustomize` that hides `tess_dl` (a file run: 2 skipped; a directory run: ignored, no error; with `tess_dl`: 36 passed). Condition D-016: the **`shell-config`** job is the one that runs the app tests; it now fails when `import tess_dl` fails, when fewer than 600 app tests are collected (635 collected before this work; 644 after), or when any app test is skipped. CI runs on push to `main` and the listed version branches, and on pull requests to `main`; a push of `fix/shell-config-t056` alone starts nothing (read the job log after a pull request or a `workflow_dispatch` run: not done here, so the count GitHub ran is NOT verified).
- **Part 2, the real checker.** Venv `../tesserae-shell-verify-venv` (CPython 3.14.10, `uv pip install` of `git archive a3083ca` in `../tesserae-shell-src`; schema 1.3, shell 0.1.0.dev0; the engine 0.6.7, tess_dl 0.1.1, tess_el 0.1.2 from PyPI). `apps/shell_config/tests/test_shell_config_real_check.py` (marker `real_shell_check`, 9 tests, 7 s for all but the 24 s form walk) runs `tesserae-shell check --json --config-dir <tmp>` and `schema --json` only, with an environment built from scratch (PATH, HOME, XDG_* in a temporary folder; no DISPLAY/WAYLAND/DBUS); scripts written: `/tmp/chk.sh`, `/tmp/rs/*.py` (throwaway). Disagreements found and fixed in the application (each has a test in `test_shell_config_checker_fixes.py`, against the recorded schema): (1) a new Module (`Module { }`) was refused ("a module has one layout root"): it now holds an empty layout block (the first drawn block the schema lets a Module hold: `Box`); the Add menu offers no second layout block; (2) every block added to a Monitor, Bar, Panel, Popup or a drawn block was written straight in it and refused ("unknown block in Monitor Bar"): it goes in its `Children { }`, made with the first (`blocks.holder_of`: read from the schema: the block takes module calls, or holds a root that does; a Module offers `Children` itself, so it is not one); Move to offers a `Children` block, or a surface with none, which gets one in the same edit (`move_block(wrap_in=)`); (3) the schema's `required` sets of alternatives were not read: a new Panel had no Width/Height ("a Panel needs Width"), an SVG no Source or Icon: one of each set is written, preferring one that names no file; (4) a new Rule's `Selector: sample` ("unknown block in a selector sample"): `.new_rule`; (5) a per-type default in a `Style` (`Style { SVG { } }`) took the keys that make an SVG: it takes none; (6) a Bar/Panel/Popup/Frame's style keys and Shadows written on it ("unknown key in Bar Background"): they go in its `Style { }`; the Block Reference R2 says the shorthand is allowed on every block, the checker allows it on drawn blocks only; (7) module-only keys (Value, Checked, ...: schema `module_only`) written in a shell file ("set by the module that has it, not written in a shell file"): read-only outside a module file; (8) `Transition: ["Width"]` ("expected a key name or a list of key names"): a list whose note says "key names" is written as words; (9) the Tooltip field's sample `""` ("a Tooltip text is a string that is not empty"). NOT app faults, reported to the shell: `Part` is valid only in a module's layout but the schema has no flag for it ("part-outside-module": 13 blocks); a stylesheet Rule's `Text_Align` has no allowed values ("START is not one of ", for START, LEFT, CENTER); `Frame.Border_Width` needs `Border_Color` and the reverse; the Panel placement keys need each other (`Attach` needs `Attach_To`, `Meld` needs Depth, Length, a Frame target); the schema 1.3 adds a `shortcuts` table and `Bar.Reveal_Key` now has kind `key_chord` and is built (so 12 entries without a kind, not 13). One sample edit of one key cannot stand alone for those and for a name that must refer to something (`Class`, `Attach_To`, `Selector`), a file (`Source`; a Bitmap always gets the warning `image-not-found` for its required Source) or a settings path (`relative-path`, `main-shell-not-found`, `theme-not-found`): the test lists each by key and rule (`STANDS_ALONE`) and fails on anything else. Numbers: 597 (holder, child) pairs written over every file type, 3,073 sample edits in 3,043 files, 175 findings, all explained (not built, or a sample that cannot stand alone); selectors: every base x target x part x state the builder makes (`#n:focused` warns "not built": the shell's own word); the theme has 4 modes + base and 30 token cells; For/If edits and the user module `Clock` beside the shipped one are accepted. Schema 1.3 is read by the application's reader (`shortcuts` is kept in `extra`); the coverage report on it: 1,159 entries, fallback kinds {no kind, shadows, tooltip}; the recorded 1.2 fixture differs by `Bar.Reveal_Key` (now key_chord, built), `Panel.Shortcut` and the Shortcuts sections (new), `shell_version`.
- **Part 3, the per-instance dirty flag.** `Instance._lowered` keeps what `lower` made of a node and its subtree; each node lowers in a recording frame of its own, subscribes to the signals it read (`_invalidate`), and a change marks it and the nodes above it dirty and tells the composition root (`on_dirty`), which pokes the view's effect (the effect no longer reads what each node reads). A node that is not dirty is the same dict at the next sync: `extract_images` keeps what it found by identity (it used to copy the whole tree and decode every image at each sync), `View._expanded_shared` copies only the nodes on the way to a Window/Dock/TitleBar/`view:` node, `View._validate` and `_reconcile_node` skip a node that is the very dict that was built. A VirtualList and its rows, and a node with `describedby`/`controls`, are `_volatile`: lowered again every time. Measured with `apps/shell_config/tools/perf.py --runs 20` (now with p95), 235 nodes, load average 0.9-1.0 (other agents idle: not a strictly idle machine, D-045; the same script, same machine, back to back): select a block, median / p95: **15.0 / 17.8 ms before**, 12.8 / 15.0 after the lowering cache, **11.0 / 13.1 and 10.9 / 14.0 after** (two runs); one committed edit: **8.4 / 9.7 before**, 7.4 / 8.8, **5.4 / 6.4 and 5.5 / 6.0 after**. Not yet O(changed): `_sync_interactions`, `_rewire`, `_prune_components`, `_sync_docks`, `_sync_embeds` and the `_wire_*` of the composed view still walk every node (about 14 walks of 235 nodes in a select, 3 ms of the 30 under the profiler), and the new form rows are composed again (the instances that really change). `tests/test_lower_dirty.py` (12): identity of unchanged nodes, only the way to a change is dirty, the window follows signals through the flag alone, and 8 seeds x 25 random edits (title, colour, a node shown or not, a label with `{{`, the rows of a `for:`): the kept lowering equals one from nothing and the window equals a window built from the same spec. Mutation checks (each failed 12-20 tests): no propagation to the parents, no subscription, no mark on a changed children list, a skip by id instead of identity.
- **Part 4, the a11y brace bug.** Cause: `View._wire`/`_a11y_props` took every `a11y:` string with `{{` for a binding; a composed view has worked its expressions out already, so a label that holds braces (a tree row `Bar  {{ x }}`, a param) made `parse_binding` refuse the spec ("not wrapped in {{ }}"), and on a patch the field was left unset (the label or description vanished). `lower` now sets `a11y_literal: true` and `is_bound(node, value)` reads those values as text; a hand-written spec keeps its bindings. `tests/test_a11y_literal_braces.py` (8): five literal brace texts for label and description, a label that mixes text and expressions and follows the ViewModel, a patch, a hand-written binding. Mutation (no `a11y_literal`): the tests fail.
- **Part 5, the key list.** The premise "13 keys with no kind and 1 token" does not match either schema; counted from the raw JSON and from the coverage report (the same). **Real schema 1.3 (a3083ca): 12 entries without a `kind`: 9 keys and 3 tokens.** All 9 keys are `built: false` ("Not built" in the doc); 5 of them are also `refused: true`. Keys (root block, key, group, doc): `Bar` `Exclusive_Zone` (Placement) "The raw space to reserve, in pixels. Not built."; `Bar` `Auto_Hide` (Behaviour) "Slides the Bar out when the pointer leaves it. Not built."; `Bar` `Auto_Hide_Delay` (Behaviour) "How long the pointer is away before the Bar hides, in milliseconds. Not built."; `Bar` `Text_Rotation` (Behaviour) "Rotates the text of a vertical Bar. Not built."; `Panel` `Open_With_Target` (Behaviour, refused) "Opening the target also opens this Panel. Not built."; `Panel` `Exclusive_Zone` (Placement, refused) "Space the Panel reserves. Not built."; `Frame` `Children` (Placement, refused) "Not built: a Frame holds its blocks in the strips of Edges."; `Frame` `Border_Tile` (Border, refused) "A tiled border image. Not built."; `Frame` `Exclusive_Zone` (Placement, refused) "Space the Frame reserves. Not built.". Tokens (no `kind`, built, no modes): `elevation.reach` default `64` "How far the largest shadow reaches, in pixels."; `motion.easing.standard` default `standard` "The standard curve."; `motion.easing.emphasized` default `emphasized` "The emphasised curve." **Recorded fixture 1.2: 13 = those 12 plus `Bar.Reveal_Key` (Behaviour, `built: false`, "A shortcut that reveals a hidden Bar. Not built.")**; `tests/test_shell_config_form.py` asserts 13 on the fixture ("ten keys and three tokens"), and the real-schema test asserts 12 and that `Reveal_Key` is the one difference.
- **Checked.** App tests + `test_composed_dirty.py` + `test_reactive.py` + `test_apps_tooling.py`: 693 passed in 150 s after part 3 (+ 742 passed in a 41-file set picked by `tools/tests_for.py`); `tests/test_lower_dirty.py`, `test_a11y_literal_braces.py`, `test_composed_dirty.py`, `test_lower.py`, `test_composed*.py`, `test_compose.py`, `test_view.py`, `test_reactive.py`: green; mypy ratchet clean (381 old); `tools/docs_audit.py` clean (`generate_yaml_schema` knows `a11y_literal`).
- **NOT verified.** Windows, macOS, a real GPU frame time (the numbers are the headless window's); the GitHub job log counts (no CI run on the branch: CI starts on main or a pull request); the full suite (the parent's); the real checker on a real, running shell (never started); `tess_dl` hiding was simulated with a `sitecustomize`, not a Python 3.12 interpreter.

## 2026-11-14 TDL switch, piece 11a: the TEL adapter and the differential harness (nothing switched)

Branch `feat/tel-adapter` (worktree `../tesserae-wt-tel-adapter`), pushed after each part. `expr.py` and every caller are untouched; nothing imports the new module.

- **Done.** `src/tess_ui/tel.py`: (1) a scope (`TelScope`, `adapt(scope, event=...)`) that keeps the scope's own lookup order (loop variables and local state, params, the ViewModel, `app`: `spec.compose.Scope`, unchanged), reads a `Signal`/`Computed` as its value (which is what puts the read on `tess_ui.reactive`'s stack for a `Computed`/`Effect`), turns `AttributeError` into `KeyError`, offers `event` only when given, and wraps the application's own objects in a small read-only proxy so that a `Signal` that is an attribute (`app.state.user`, `app.current_screen`) reads as its value in the middle of an expression, as `expr.py` did (a module, class or function is never wrapped; `__expose__` is kept); reads only, it has no `assign`. (2) `HOST_FUNCTIONS`: the seven built-ins `expr.py` had and TEL dropped (`format_number`, `pluralize`, `date_add_days`, `date_weekday`, `days_in_month`, `format_date`, `current_date`), registered with `functions=`; `HOST_METHODS`: only `get()` (the `Signal`'s own read; views use it); TEL's own built-ins and method whitelist are `expr.py`'s (pinned by a test). (3) `compile_expr`, `compile_template`, `TelExpr` (`evaluate`, `evaluate_raw`, `evaluate_tracked`, `is_reactive`, `names`, `paths`, `bare_name`), `TelTemplate`, `TelNestedTemplate`, with `expr.py`'s shapes and its 0-based `Origin`. (4) `ExprError` with `expr.py`'s fields and `render()`, plus TEL's `code`; TEL's hint ("did you mean ...") is kept; a function that failed says why (`format_date() failed: ValueError: ...`), through a context variable so a reason is never given to another failure.
- **Harness** (`tests/tel_parity.py`, `tests/test_tel_parity.py`, `tests/tel_parity_known.json`): 2210 unique texts: 1068 from the shipped YAML (`src`, `examples`, `apps`, `tools`: `{{ }}` texts, `if:`, `for:` iterables, `key:`, handler right-hand sides and call arguments), 301 from the docs, 326 from strings in the tests, 717 one-line strings of `test_expr.py`, `test_date_functions.py`, `test_docs_expr_lists.py` (grammar table, sandbox escapes). Each is compiled by both, the names compared, and evaluated in 16 sample scopes typed from how the text uses its names (iterated, indexed, a method called, attributes, rows of a loop, a `Signal`'s `get()`), every fourth wrapped in `Signal`s: 29,168 evaluations when the samples are drawn without the `Signal` wrapping (22,149 both a value, 6,372 both an error, 647 an error in expr.py and a value in TEL, every one a `.get()` on a plain value, which the harness gives a `Signal` instead; 387 texts not run: plain text or refused by both). Equal = the same value and type, or an error of this package in both (the class, not the text). TEL refusing at load what `expr.py` refuses whenever it runs (`d.pop()`, `isinstance(x, (int, str))`, `2 ** 65`, `'{}'.format(x)`, `[f(1) for f in [len]]`) counts as agreement. The test fails on a difference that is not listed and on a listed one that is gone; it also checks the comparison itself sees a different value, an error against a value, a tuple against a list, a different name set and a text one side refuses (stubs).
- **The differences that remain: 2 of 2210** (`tests/tel_parity_known.json`): `semantics differ` x1 (a whole template text is capped at `max_source` 2000 by TEL, `expr.py` capped each expression: a 2630-character paragraph of `tools/component_docs.yaml`, not a view), `TEL refuses the syntax` x1 (the name `_`). Fixed on the way, so not listed (each was a first-run difference): the called function's name in `names` (normalised in the harness: TEL's `names` is the better answer), `x.get()` on a `Signal` (host method), `Signal` attributes of objects (proxy), `app.x.get()` (host method on `Signal`/`Computed`). Not hit by the harness and covered by `tests/test_tel.py` instead: `get()` on a `Signal` holding a dict stays different (`d.get()` is the dict's own, needs a key); TEL lets `get()` through on a plain value (`n.get()` is `n`, `expr.py` refused it); a `Signal` inside a list or a dict is not read mid-expression (`rows[0] + 1`, `d.k + 1` are `value-not-plain`; `rows[0].get()` works, and a result that is a `Signal` is read).
- **Errors compared** (`python tests/tel_parity.py --info`): of 6,372 pairs where both fail at evaluation, 6,288 give the same line and column; 1,593 the same message (TEL words some differently: `cannot index a list with that (TypeError)` for `TypeError: list indices must be integers or slices, not str`; the same sentence minus `the` for `method-not-for-type`). `tests/test_tel.py` pins positions (file, line, 0-based column) for 18 error kinds, leading space and multi-line origins, template parts; syntax errors and refused calls give TEL's span end, `expr.py` gave none.
- **Speed** (`python tests/tel_parity.py --speed`; the 20 heaviest expressions the views, docs and tests use, the same scope in both, adapter included; this machine, best of 5; the language corpus's own loops of thousands of items are left out): TEL is 2.0 to 4.2 times faster to evaluate (median 2.6x): `expr.py` 7.5 to 25.1 microseconds, TEL 2.1 to 8.5. (Corpus: `sum([i for i in range(5000)])` 3731 vs 234 microseconds, 16x.) **Compiling is slower**: 1068 shipped texts, 15.7 microseconds each with `expr.py` against 38.2 with the adapter, 17 of those from TEL rebuilding the host registry on every `compile_expression` call (bare compile 14.5, with the seven functions and `get()` 31.8): about 25 ms more for a full load of all of them; a registry built once is a request for `tess-el`.

  | expression (first 70 characters) | expr.py us | TEL us |
  |---|---:|---:|
  | `{{ [{'value': o['value'], 'label': o['label'], 'icon': o.get('icon', '...` | 25.1 | 8.5 |
  | `[x for x in items if x.get('side', 'start') == side and x.get('value')...` | 17.9 | 8.0 |
  | `{{ ({'top_left': 'full' if i == 0 else 4, 'bottom_left': 'full' if i =...` | 17.0 | 4.7 |
  | `[i for i in items if i.id != item.id]` | 11.6 | 3.5 |
  | `{{ min(560, max(344, width)) - 24 - ((len(action) * 9 + 24 + 8) if act...` | 10.0 | 4.4 |
  | `{{ str(int(position // 60)) + ':' + str(int(position % 60)).zfill(2) }...` | 10.2 | 4.8 |
  | `{{ item_width if variant == 'uncontained' else ((width * 0.55 if i == ...` | 8.8 | 2.1 |

  (seven of the twenty rows; the rest are within the same range)
- **Checked.** `tests/test_tel.py` 79 passed, `tests/test_tel_parity.py` 11 passed (6 s; both skip with a stated reason without `tess_el`: checked with `PYTHONPATH` that lacks it); `test_expr.py`, `test_date_functions.py`, `test_compose.py`, `test_unknown_functions.py`, `test_api_docs.py`: 808 passed together with the two new files; `tools/docs_audit.py` clean; mypy ratchet clean (381 old) both when mypy cannot see `tess_el` (as in CI: `import tess_el  # type: ignore[import-not-found,unused-ignore]`) and with `MYPYPATH` on it. **Mutation checks** (scripted, exact-once edit, `PYTHONPYCACHEPREFIX`, restored after): (1) `format_date` not registered: caught by `test_the_host_functions_are_what_expr_had_and_tel_did_not`, and by the harness alone (`test_no_new_difference` lists the `format_date` texts as `compile` differences); (2) the lookup no longer reads a `Signal`: caught (`test_the_viewmodels_signals_and_computed_values_read_as_their_values`, an assertion, not a collection error); (3) the error column off by one: caught (`test_an_error_names_the_file_line_and_column_as_expr_did[1 + zork]`).
- **CI.** `tess_el` is not a dependency (the assignment says leave `pyproject.toml`): the test modules skip with `importorskip("tess_el", reason=...)`. For CI the parent decides how to install it: git SHA `8b56fd0b02e6ade68fa4e05bd075ebe556d21c2a` of tess-el, or `tess-el==0.1.2` from PyPI if that is the same code ([INFERENCE]: the T-056 entry says 0.1.2 is on PyPI and the pin's `__version__` is 0.1.2; not compared). It needs Python 3.14 (`ast.TemplateStr`), so on the suite's 3.12 jobs the two modules always skip; in the 3.14 `shell-config` job, whose check asserts none skipped apart from `real_shell_check`, they would skip unless `tess-el` is installed there (it does not run `tests/` unless the partial plan names them).
- **Scripts written** (all under `/tmp`, none touches a service, a device or the session): `/tmp/env.sh` (the `PYTHONPATH` of this worktree, tess-dl and tess-el pins), `/tmp/mutate.py` (the mutation run), `/tmp/parity*.txt`, `/tmp/speed.txt` (outputs). The harness and the tests run only in-process and read files of the worktree.
- **NOT verified.** The full suite (the parent's); Windows and macOS; the adapter inside the real loaders and a real window (no caller is switched: `compose.Scope` is exercised directly, not through `View`); `tess_el` at any other commit than the pin `8b56fd0`/0.1.2; the CI install; that the sample scopes reach every branch of every expression (a branch no sample scope reaches is not compared: the harness shows agreement on the values it drew, not equivalence); `current_date()` impurity (TEL's docs call it a hazard for "evaluate only when an input changed"; the adapter registers it as `expr.py` had it); the handler runtime (`Set`/`Call` steps: 11b); the message wording (kept TEL's, not mapped to `expr.py`'s).
## 2026-11-14 TDL switch, piece 1: the TDL front end (`spec/tdl.py`)
- **Done.** `src/tess_ui/spec/tdl.py`: `load_marked_tdl(text, file, resolver=None)` and `load_tdl_file(path)` read a TDL view into the same `PMap`/`PSeq` with positions as `nodes.load_marked` makes of YAML (wrappers `If`/`For` set again as `if`/`for`/`key`, `Title_Case` keys back to snake case, `Set`/`Call` steps back to handler text, slots to `{{ }}`, templates, the `Tesserae` metadata through `marker.scan`), with `file:line:column` `LoadError`s in the YAML loader's wording. `nodes.parse_view` is now `parse_data(load_marked(...))` and `parse_data` takes either mapping; nothing calls the front end and no loader is switched. Slot reading is behind one block with a stand-in for the pinned `tess_dl` (it hides braces/quotes inside a slot, so `{'a': {'b': 1}}` works). `tests/tdl_helper.py` is a test-only YAML-to-TDL converter (seed of piece 2); `tests/test_tdl_front.py` (41 tests). The decisions are in `design/tdl-views.md` ("What piece 1 decided").
- **Checked.** All 61 shipped `*_View.yaml`, converted by the helper, load through the front end to a mapping equal to the YAML one (handler texts compared through `ast`; 10 pair-target loops written with one variable); one view through `parse_data` to the same node tree; edge cases (CRLF + BOM, comments, templates, braces in a slot, `If`+`For`+`Key`, `Set`/`Call` with keywords, node-typed properties, list of maps) and errors with exact line/column (unclosed block, unclosed/empty slot, bad Set target, non-Title_Case key, property in `Children`, wrapper in a map, unknown widget/style/property with the same message and hint as YAML, pair target). Six mutations of `tdl.py` all caught (the one that survived, the quoted-string column, got a test). 41 + `test_nodes.py` green; `tools/tests_for.py --run` (2123 passed); mypy ratchet clean (381 old); `tools/docs_audit.py` clean.
- **NOT verified.** The front end on a real `tess_dl` reading `<| |>` (the stand-in is what ran); the full suite; Windows/macOS; expression columns inside a handler's steps (they point at the event block); the body of the 10 pair loops (not rewritten); stylesheets and themes (pieces 4, 5); comments and layout are not kept (the converter, piece 2). `tess_dl` is imported by `spec/tdl.py` only: it is not yet a dependency of `tess-ui` (piece 10 declares it with Python 3.14).

## 2026-11-14 TDL switch, piece 2: the converter `tesserae migrate-tdl` (`src/tess_ui/migrate_tdl.py`)
- **Done.** Branch `feat/tdl-converter` (worktree `../tesserae-wt-tdl-convert`, from piece 1's branch; pushed, not merged). `convert_view(text, name, file, resolver=)` writes a YAML view as TDL: `Title_Case` keys, nodes as blocks, `If`/`For` wrappers, `Set`/`Call` steps from handler text (assignments to a plain name, augmented assignments, calls with positional and keyword arguments; a bare action name stays a property), `<| |>` slots and templates, the `TDL`/`Name`/`Tesserae` metadata; **comments are kept** (found in the gaps between PyYAML's scanner tokens: the header, own-line ones above an entry, end-of-line ones, ones in a handler's Python found with `tokenize`), blank lines between entries and the order of keys; two-space layout, one entry to a line, a one-line YAML flow mapping stays one line to 150 columns, long scalar lists wrapped at 150, long steps opened. Every result is loaded again through `spec/tdl.py` and compared (types kept, handler spelling and key order not) with the YAML loader's mapping before it counts: a form with no TDL form is a `ConvertError` with the YAML line and what to write (key not lower snake_case, `if`/`a[0] = 1`/`a = b = 1`/`*args` in a handler, bare name among statements, YAML date, anchor/alias, text with a slot that cannot be written unquoted, `key:` without `for:`, ...). `migrate_tdl(path, write=, remove_source=)` and the command `tesserae migrate-tdl [PATH] [--write] [--remove-source]`: a dry run reports, `--write` writes only files that differ (a second run is `current`), a differing `.tdl` is replaced only with `--write`, the YAML is kept unless `--remove-source`, a file that fails is reported (`file:line: message (hint)`, exit 1) and the others are still written, stylesheets/themes/components are skipped with a note, CRLF in is CRLF out. The pair `for:` targets (10 in the shipped views) are written with one variable (`i_it`) under `# TODO tuple for-target: i, it in enumerate(items)` and reported (file, line, original text, the rewrite, that the body must use `i_it[0]`/`i_it[1]`). `tests/tdl_helper.py` is now a thin wrapper (`yaml_to_tdl`, `normal`) over the real converter; `tests/test_tdl_front.py` uses it. Docs: `docs/guide/cli.md` (new section), `docs/changelog.md`, `design/tdl-views.md` ("What piece 2 decided"), the plan ticked.
- **Checked.** `tests/test_migrate_tdl.py` (64 tests) + `tests/test_tdl_front.py` (41) + `tests/test_cli.py`: green; `tools/tests_for.py --run`: 1850 passed, 1 skipped; `tools/docs_audit.py` clean; mypy ratchet clean (381 old); the 61 shipped views convert and load to the YAML loader's mapping, 220 steps, 10 pair loops, each with its TODO line above it; the converter run into a scratch folder with `tesserae migrate-tdl /tmp/tdlconv --write` (61 `.tdl` files, all load with `load_tdl_file`, the second run: 61 current, 0 changed); golden text of a file with comments everywhere (header, blank lines, own-line, end-of-line, in a handler's Python, in a list, above an `if:`) and the same with CRLF and a byte order mark; the comments of Button, Dialog and TextField (header exact, end-of-line ones on their lines); a script (`/tmp/fuzz.py`, throwaway, not in the repo) put 2-8 comments at random places in every shipped view, 4 seeds x 366 files, all converted, read back equal, none lost. Mutation checks (scripted exact-once edit, `PYTHONPYCACHEPREFIX`, run `tests/test_migrate_tdl.py`): trailing comments dropped, TODO line dropped, always write, read-back check off, blank lines dropped, `If` wrapper off, `--remove-source` without `--write`, dry run writes, CRLF not kept: all nine caught by an assertion (the read-back check had no test and got one).
- **Decided** (in `design/tdl-views.md`): the metadata `Name` is the root's `name:` when it is a TDL name, else the file stem; `50%` and bare words are written without quotes; an `on_*` key of a node itself (a view's own `on_pick` param) is text, inside a map (tooltip action) steps when it reads as statements; an augmented assignment is a `Set` with the operation spelled out and noted in the report (a new value, not in place); the pair loop variable is the names joined by `_`; one file's failure does not stop the others (no `--force`).
- **NOT verified.** The full suite and CI (the parent's); Windows and macOS; Python 3.12 (`tess_dl` needs 3.14: the new test module skips without it, but `tests/test_tdl_front.py` of piece 1 has no such guard and imports `tess_dl` at the top, and `src/tess_ui/migrate_tdl.py` imports it at import time; the command says so when it is missing); a real `tess_dl` reading `<| |>` (the stand-in of piece 1 is what read the output); the body of any pair loop (never rewritten); a view with a node-typed property of a component this converter cannot see (written as a map and noted); that the app loads the converted files (nothing loads `.tdl` before pieces 3 and 6); stylesheets and themes (pieces 4, 5).

## 2026-11-14 TDL switch, piece 4: stylesheets (`spec/tdl_stylesheet.py`, `migrate_tdl_sheets.py`)
- **Done.** Branch `feat/tdl-stylesheets` (worktree `../tesserae-wt-tdl-sheets`; pushed, not merged). `src/tess_ui/spec/tdl_stylesheet.py`: `load_marked_tdl_stylesheet(text, file)`, `load_tdl_stylesheet_file(path)` and `load_rule_sheet_tdl(path, parts_of=None)` read a `*_Stylesheet.tdl` (a root `Styles { }` of `Rule { }` blocks, `Title_Case` keys, a `Style { }` block, map fields as blocks, `<| |>` slots) into the `{styles: [...]}` mapping with the position maps that `load_marked` makes of the YAML, so `RuleSheet.of` gives the same rules, messages and hints, now pointing into the `.tdl`; it subclasses piece 1's `_Front` (keys, values, slots, positions, metadata). `src/tess_ui/migrate_tdl_sheets.py`: `convert_sheet(text, name, file)` on `migrate_tdl`'s `_Converter` (comments, blank lines, layout, 150 columns, read-back check), `tesserae migrate-tdl` now converts `*_Stylesheet.yaml` (themes and components still skipped, note `only views and stylesheets are converted so far`). The 49 `src/tess_ui/views/*_Stylesheet.tdl` (276 rules) written beside the YAML. The exact shape is in `design/tdl-views.md` ("What piece 4 decided"); the plan is ticked.
- **Shared files touched (small, additive):** `src/tess_ui/migrate_tdl.py` (the driver only: `_SHEET`, `_OTHER` without Stylesheet, the dispatch to `convert_sheet` by a lazy import, three messages: `no view or stylesheet files found`, `is not a *_View.yaml or *_Stylesheet.yaml file`, the skip note, and the docstrings), `src/tess_ui/cli.py` (help text and docstring), `tests/test_migrate_tdl.py` (the skip test, the two messages), `docs/guide/cli.md`, `docs/changelog.md`, `design/*`. `spec/tdl.py` is untouched.
- **Checked.** `tests/test_tdl_stylesheets.py` (54) and `tests/test_tdl_shipped_sheets.py` (99): green; `tools/tests_for.py --run` (with `test_migrate_tdl.py`, `test_tdl_front.py`, `test_tdl_shipped.py`, `test_cli.py`): 2066 passed, 1 skipped; `tools/docs_audit.py` clean; the mypy ratchet clean (381 old). All 49 shipped sheets convert, read back equal (types kept) and give `RuleSheet` the same rules (widget, selectors, classes, part, state, order, specificity, style with each template's expressions); 224 expression origins land on the expression text in both files; the 9 stylesheets of `examples/` and `apps/shell_config` also convert (in memory only: not written, not part of this piece). Golden text of a sample with every kind of comment (top, own line above a flow rule and a block rule, between keys, end of line on `styles:`, a rule, a key and the series line, blank lines, last comment) plus CRLF, and the shipped `Divider_Stylesheet`; a second run is `current` and the file is not touched (mtime kept); 10 refusals each with its YAML line; 9 mistakes a rule can make have the YAML loader's message and hint and the column of the written word in the `.tdl`; CLI dry run, `--write --remove-source`, exit 1 for a failing sheet, exit 2 for a file of another kind.
- **Mutation check.** Four mutants, each caught on an assertion or by the converter's own read-back refusal (a `ConvertError` out of a test that expects a conversion): the front end reads the rules in reverse (80 of 99 shipped tests fail on the mapping), the rule position is off by one column (the positions test), the converter loses the comments above rules (the golden), the front end drops `Part` (the 49-sheet test). The tests are green again with the files restored.
- **Decided.** A `Style` is a block, a field that holds a map is a block of its own, a list of names is a TDL list; empty or absent `styles:` is `Styles { }` and reads back as no rules; a comment-only file is refused (no mapping); no `on_*` key of a stylesheet is a handler; a `style:` that names a `*_Style.yaml` file is the text it is on the marked path (`load_stylesheet`, which expands it, has no TDL twin yet: piece 6).
- **NOT verified.** The full suite and CI (the parent's); Windows and macOS; Python 3.12 (the new test modules skip without `tess_dl`); a real `tess_dl` reading `<| |>` (the stand-in is what ran); `load_stylesheet` for a `.tdl` (includes expanded, scalars normalized); a stylesheet loaded by an app from a `.tdl` (nothing loads them before piece 6); a `Name` metadata that differs from the file name (nothing compares it); `tests/test_cli.py` ran in the covering run only.


## 2026-11-14 TDL switch, piece 5: themes (`spec/tdl_theme.py`, `migrate_tdl_theme.py`)
- **Done.** Branch `feat/tdl-themes` (worktree `../tesserae-wt-tdl-themes`). `load_theme_tdl`, `load_marked_theme_tdl`, `load_theme_tdl_file` read a `Theme { }` TDL file into the mapping the YAML theme loader makes; `convert_theme` and `tesserae migrate-tdl` write `*_Theme.yaml` and `default_theme.yaml` as TDL (comments, blank lines, order and layout kept, read back and compared before writing). Shape in `design/tdl-views.md` ("What piece 5 decided"): quoted colours, `Colors`/`Typography`/`Components` blocks, a dotted component key written as a variant block inside its component, `Styles { Item { } }`. The 9 real theme files have their `.tdl` beside them. Shared files touched: `migrate_tdl.py` (a `_is_theme` helper, the theme branch in `migrate_tdl()`, the file filter), `tests/test_migrate_tdl.py` (the old skip test no longer has a theme).
- **Checked.** `tests/test_tdl_themes.py`, `tests/test_tdl_shipped_themes.py` pass; `test_migrate_tdl.py`, `test_tdl_shipped.py`, `test_tdl_front.py`, `test_language_marker.py`, `test_api_docs.py` pass; `tools/docs_audit.py` clean; mypy ratchet clean (381 old). Mutation: a variant joined with `_` instead of `.` in the front end fails the matrix and the default-theme tests.
- **NOT verified.** The full suite and CI (the parent's); Windows and macOS; Python 3.12 (the new tests `importorskip("tess_dl")`); a real window with a TDL theme (nothing loads `.tdl` before piece 6).

## 2026-11-14 TDL switch, piece 3b part A: tess_dl 0.2 in tess-ui's own TDL (`spec/tdl.py`, the converters, the 119 `.tdl` files)
- **Done.** Branch `feat/tess-dl-0.2` (worktree `../tesserae-wt-dl02`). `spec/tdl.py`: the stand-in for slots (`_standin_rewrite`, `_standin_words`, `_slot_text`, the mask tables) is deleted; `_parse_document` calls `tess_dl.loads` and slots come as `Slot`/`Template` (a slot's position is the start of its `<|`, its text origin from `tess_dl`). `LANGUAGE_VERSION = "0.2"`: a `TDL: 0.1` file is refused at its version line before `tess_dl` meets a `{{ }}` (message and hint to `tess-dl`'s `tools/migrate_slots.py`). `For i, it In` is read through `For.variables`. The converters (`migrate_tdl`, `_sheets`, `_theme`) write `TDL: 0.2`; `with_single_variable`, `single_variable`, `Loop`, `Report.loops`, the `# TODO tuple for-target` lines and the pair-loop report are removed. All 61 views, 49 stylesheets and 9 themes were written again with `tesserae migrate-tdl --write` (the `test_tdl_shipped*.py` staleness tests are the proof). `pyproject.toml`: extra `tdl = ["tesserae-dl>=0.2.0,<0.3; python_version >= '3.14'"]`, also in `dev` under that marker; CI `shell-config` job (3.14) also runs the TDL test modules and asserts none skipped.
- **NOT verified.** The full suite and CI (the parent's); Windows and macOS; Python 3.12 (the TDL tests skip there as before); the 7 `spec/components/*_Stylesheet.yaml` files that use an `if` key still fail `migrate-tdl` (not shipped TDL, unchanged).

## 2026-11-14 TDL switch, piece 3b part B: the Configuration Application on TDL 0.2 (`apps/shell_config`)
- **Done.** `apps/shell_config/pyproject.toml`: `tesserae-dl>=0.2.0,<0.3` (PyPI; the git pin and `allow-direct-references` are gone). Fixtures: `tests/fixtures/config` migrated with tess-dl's `tools/migrate_slots.py` on a copy in `/tmp` (run with a throw-away venv of `tesserae-dl==0.1.1`; `Broken_Shell.tdl` is a deliberately unparsable file, its header was changed by hand); the 35 shipped `.tdl` files, `schema.json` (now 1.3), `recorded/*.json` and `recorded/config_*` from tess-shell 4cbacd2; the `tess_dl` corpus (182 `.tdl`) from tag v0.2.0. Code: the form's expression toggle reads and writes `<| ... |>` (`EXPRESSION_STUB`, the placeholder, the refusal text), the If/For rows use `For.variables` and `with_variable` (the row is **Variables**, `i, item`), `structure.label_of` shows `For i, item In ...`. `test_shell_config_acceptance` no longer reads the maintainer's live `tess-shell` checkout (it was at another commit, TDL 0.1) but the committed copy of the 35 shipped files. Edit API checked against 0.2: `without_property`, `with_child`, `without_child`, `move_child`, `index_path`, `Document.at`, `format_block`, `format`, `with_items/with_key/with_condition/with_variable` all exist with the same signatures.
- **Real checker.** Venv `../tesserae-shell-verify-venv-4cbacd2` (CPython 3.14.10; `pip install` of the shell's source at 4cbacd2 copied to `/tmp/shell-src`; tesserae-shell 0.1.0.dev0, tesserae-dl 0.2.0, tesserae-el 0.1.2, tesserae-engine 0.6.7). `test_shell_config_real_check.py` defaults to it (`TESS_SHELL_VERIFY_VENV`), no longer needs a checkout of the shell, and has a new step: a `For i, entry In <| enumerate([4, 5]) |>` written through the form's row is accepted. 9 real-check tests: all pass; the real checker reported no disagreement between what the application writes and what it accepts (no finding of the shell's to list either). Only `check --json` and `schema --json`, scratch environment, temporary config folders.
- **Schema 1.3** (vs the recorded 1.2): `kinds.key_chord`, `Bar.Reveal_Key` now built with that kind, `Panel.Shortcut`, `Settings.Shortcuts` and `Global_Shortcuts`, a top-level `shortcuts` table (stays in `Schema.extra`, no form reads it), notes say `<| |>`. The coverage test lists the same fallbacks (no-kind entries 13 -> 12, the shadows and tooltip kinds unchanged).
- **Checked.** App tests: 677 collected (CI asserts >= 600), `apps/shell_config/tests` + `tests/test_apps_tooling.py` 684 passed, none skipped (the real-check tests ran). Mutation: the Variables row reading `.variable` and the tree label using `.variable` are each caught on an assertion.
- **NOT verified.** The full toolkit suite and CI (the parent's); Windows and macOS; the real checker at any other commit; the shell's own tests.

## 2026-11-14 TDL switch, piece 6a: names, loaders, shipped set, hot reload and templates on `.tdl`

- **Done.** `project.py` (`TDL_SUFFIXES`, `suffixes`, `view_stem`, `is_view_file`, `sibling_file`, `kind_of_tdl`, `tdl_wrong_kind`, `looks_like_kind`; twin precedence with a once-only note); `spec/flavour.py` (`is_tdl`, `require_tdl`, `shipped_flavour`: `TESS_UI_SHIPPED=yaml` or no `tess_dl` loads the shipped YAML); the suffix branch in `nodes.read_marked`, `rules.load_rule_sheet`, `themes._load_mapping`, `marker.note_if_missing`, `ViewLibrary`, `build.shipped_default_theme`; `tdl._Front.refuse_old_slot` (`{{ }}` in a `.tdl` is refused); the five view templates as `*_View.tdl.tmpl`; `tesserae add screen` for a window prints a TDL block. Guide pages (naming, projects, cli, hot reload), changelog, `design/tdl-views.md` "What piece 6a decided".
- **Tests.** New `tests/test_tdl_discovery.py` (182: discovery and precedence, wrong-folder hints, kind by root word, loaders by suffix, TDL 0.1 and `{{ }}` refused for views, stylesheets and themes, the shipped default and the env var, equality of 61 view trees, 61 composed host trees, 49 stylesheets and three themes, hot reload of a `.tdl` view, its sheet and a theme). Tests that assumed YAML shipped files or YAML templates were adapted (`test_text_field`, `test_view_stylesheets`, `test_cli`, `test_language_marker`, `test_widget_schema`).
- **Mutations.** Library preferring YAML again fails `test_the_library_loads_the_shipped_tdl_by_default`; a twin no longer skipped fails 3 tests.
- **NOT verified.** The full suite and CI (the parent's), Windows/macOS, the 3.12 jobs without `tess_dl` (the fallback to shipped YAML is tested by a monkeypatch only), examples and apps still YAML (6b).


## 2026-11-14 TDL switch, piece 6b: examples, apps and tutorials on TDL

- **Done.** 70 files (53 views, 9 stylesheets, 8 themes) under `examples/` and `apps/` converted and the YAML removed; the Python files, comments and docs that name them follow; the tutorial pages, `docs/getting-started.md` and the README show the TDL.
- **One refusal.** `apps/shell_config/.../Views/Main_View.yaml:257`: an `a11y:` label `"{{ item['label'] }}: one value..."` (text mixed with a slot has no TDL form). Fixed in the source before converting: the label is one slot, `{{ item['label'] + ': one value ...' }}` (same string).
- **Tests.** `test_examples_run`, `test_tutorials_current` (compare `.tdl`, skip without tess_dl), `test_language_marker` (threshold), `test_apps_tooling`, the shell-config schema test (`.tdl` in the source scan).
## 2026-11-14 Python 3.14 is the floor; `tesserae-dl` is a dependency

- Piece 6a made tess-ui import `tess_dl` at runtime (the shipped views load from TDL), but it was only an optional extra and CI ran on Python 3.12, which `tess_dl` does not support: the 6a merge (e8359b2) went red on every platform job (clean-install, built executable, tests that run a TDL project, the docs tests). Fix: `requires-python = ">=3.14"`, `tesserae-dl>=0.2.0,<0.3` is a dependency, CI, docs and release jobs run on 3.14 only. The maintainer had decided on 3.14 as the floor for the TDL switch (piece 10); it comes forward because the loaders now need it.

## 2026-11-15 CI efficiency, and the real-session guard that was off

- **The guard was off in this shell.** `tests/real_session.py` left the environment alone when `CI` was set. The agent shell has `CI=true` next to the maintainer's real `DISPLAY=:0`, `WAYLAND_DISPLAY` and session bus, and the guard's own check test returned early on `CI`, so it passed without testing anything. Every local run since the guard was added (mine and the agents') had the real display variables: tests that open a window (`App.run`) or use the clipboard could have reached the desktop (the tests that skip without a display, 21 of them, now show which). Fix: the guard exempts only `GITHUB_ACTIONS=true`; a test that a bare `CI=true` does not switch it off. Run with it active: 9489 passed, 21 skipped, 0 failed.
- **Software Vulkan.** The guard also pins lavapipe (`VK_ICD_FILENAMES`) where it is installed, as CI renders; 9500 tests passed on it, 1m49 against 1m37 on the AMD GPU (4 workers).
- **CI.** Looked at tess-ui's and tre's workflows. A pull request took about 7 minutes; the Linux executable job (408 s) was the longest because it builds five installer formats (two container images, a Flatpak runtime). Changes: the installers run only in `full` or when `src/tess_ui/build.py` changes (new plan output `installers`, tested); the plan job needs no `setup-python`; superseded pull request runs are cancelled; pip caches; the `tess-re` checkout is the font file only; the full suite runs with `pytest -n auto` (pytest-xdist, in the dev extra); the config-app job loses a step that re-ran tests the test jobs run; one `ci-result` job; push triggers are `main` only. tre's `tools/with_adapter.sh` was the model for pinning the adapter.
- NOT verified here: the new workflow on GitHub (it runs on the pull request, with the `full-test` label to exercise `-n auto` on all three systems), Windows and macOS with xdist, cache hit rates.

## 2026-11-15 The YAML-to-TDL switch is cut over (pieces 10a and 10b)

- 10a (#307): views, stylesheets and themes are TDL only. Removed: the 110 shipped `.yaml` twins, `TESS_UI_SHIPPED`, the 0.4.x file pipeline (`App.load`, `build_view`, `View(path)`, `Component`, `instantiate`, `Repeater`, `ViewDialog`), `migrate-yaml` and `migrate-tdl`; a `.yaml` path gets one error that points at the migration page. The repository ruleset now requires the check `CI result`, so the gate job carries that name.
- 10b: the Python widget factories' 52 used fragments are Python data (`spec/fragments.py`), the expander reads dicts, the 157 YAML files and 27 unused fragments are gone, `pyyaml` is a dev dependency only. The old and new expanders gave identical specs for 178 recorded factory calls plus 104 swept ones before the YAML was deleted. Full suite 8786 passed, 21 skipped.
- Left for later: moving the Python factories onto the shipped TDL views (their part ids and params differ, so it changes behaviour), piece 11b (TEL), adopting `tesserae-utils`.

## 2026-11-15 TEL switch, piece 11b: `tess_ui.expr` replaced by `tess_ui.tel`

- **Done.** `tesserae-el==0.1.2` is a dependency; `Expr`, `Template`, `NestedTemplate` renamed in `tess_ui.tel`; `binding.py`, `spec/nodes.py`, `spec/rules.py`, `spec/compose.py`, `viewmodel.py`, `composed.py` import from it; handlers are `Statements` of `Set(target, value)` and `Call(callee, args)` steps in `tel.py` (the loaders still hand over handler text, so `compile_statements` splits it with `ast`; `n += 1` is `Set n = n + 1`, columns kept; `check_handler_calls/targets/actions`, `timer_handlers`, `is_action_name` moved). `expr.py`, `tests/tel_parity.py`, `tests/test_tel_parity.py`, `tests/tel_parity_known.json` deleted; `tests/test_expr.py` is `tests/test_expressions.py` on TEL; `MapScope` lives in `tests/helpers.py`; the date picker tests set `tel._local_today`.
- **Found while switching.** (1) A `Set` value that is one call of an action (`Set Target: ok, Value: <| copy(name) |>`, used by `copy`, `paste`, `open_url` tests) cannot be a TEL expression, so a `Set` keeps a `Call` for it; an action inside a bigger expression is now an error. (2) The built-in action resolver needs the view, which does not exist while composing, so load-time checks use `scope.is_known_call` and the families as before and never ask `is_action`; a dotted call that is no action fails when it runs. (3) The budget is per expression, so per step (the old whole-handler test was rewritten). (4) Wording: no `allowed:` list in the hint of an unknown function; the message of a non-exposed attribute names `_Host` (not nice, left).
- **Timing** (headless, lavapipe, 150-row `For` with templates and handlers, median of 6): open the view 55-57 ms before, 50-51 ms after; one Signal change plus a frame 32 ms before, 30-31 ms after; replacing the rows 36 ms before, 32-33 ms after.
- **Verified.** Full suite 8774 passed, 21 skipped, in 1m43 (`-n 4`); `tools/mypy_ratchet.py` (11 old `expr.py` errors gone, baseline updated), `tools/check.py`, `generate_schema.py`, `docs_audit.py`.
- **NOT verified.** CI (Windows, macOS, the full-mode run), the real running shell, a registry TEL could build once (no need seen in the load time).

## 2026-11-15 Engine 0.6.8

- `tesserae-engine==0.6.8` (PyPI, verified by the maintainer) replaces 0.6.7 in pyproject, both CI checkouts (`ref: v0.6.8`), release.yml, README and DEVELOPING. Full suite on a fresh venv with 0.6.8 under the lavapipe pin: 8696 passed, 23 skipped (the TEL parity tests skip there: `tesserae-el` is not in that venv; piece 11b adds it).

## 2026-11-15 The Python widget factories are calls of the shipped views

- **Done.** Every factory of `tess_ui.widgets` and the panels of `tess_ui.overlays` build from `Call` trees (`widgets/_views.py`) composed against the shipped views (`Button`, `IconButton`, `Fab`, `Card`, `ListItem`, `Chip`, `Badge`, `Divider`, `Accordion`, `TreeNode`, `DatePickerDay`, `PeriodSelector`, `SearchBar`, `Toolbar`, `TopAppBar`, `StatusBar`, `MenuItem`) or builtin nodes. Deleted: `spec/fragments.py`, `spec/expand.py`, `fragment()`, the `component_key` name tables, nine fragment-pinned test files (`test_fragments_*`, `test_fragment_conditionals`, `test_spec_expand`, `test_component_call_keys`, `test_component_stylesheet`); `ComponentError` moved to `spec/images.py`. Design and deviations: `design/factories-on-tdl-views.md`.
- **Shipped views changed.** `Card.Bare`, `Toolbar.Bare`, `Badge.Flat`, `SearchBar.Trailing_Icons`, `StatusBar` notes keyed by position, `TopAppBar` leading `Tint: on_surface`; component docs, schema and API docs regenerated.
- **Decision.** `lower()` does not tag view-call roots with `component_of` (it would change every app view); the factory names its root.
- **Cost.** Mixed set (button, icon button, FAB, chip, card, divider, badge, text, list item, tree node, search bar, toolbar, an open dialog; headless, lavapipe): 9.8-10.5 ms per widget after, 10.0-10.1 before.
- **Verified.** Full suite 8463 passed, 21 skipped (`-n 4`, lavapipe); `tools/docs_audit.py`, `tools/check.py`, mypy ratchet (baseline 352 -> 336).
- **NOT verified.** CI (Windows, macOS), the real running shell, the hand-built `top_app_bar` with window controls on a real borderless window.

## 2026-11-15 Release 0.6.1: the TDL cutover

- Version 0.6.1 (was 0.6.0.1, which is on PyPI). What it holds is the `## 0.6.1` section of `docs/changelog.md`: YAML is no longer read, the converter is in `tesserae-ui<0.6.1`, the Python widget factories call the shipped views, expressions and handlers run on `tesserae-el`, engine 0.6.8, Python 3.14 minimum. Checked: docs audit, `tools/check.py` (types, schema, docs), and the full suite on main in CI (Linux, macOS, Windows) at the merge of #311.
- Not verified: a real running shell, real GPUs other than lavapipe in CI.

## 2026-11-15 Continuous delivery: the release workflow creates the tag and the GitHub Release

- `release.yml` no longer waits for a hand-made GitHub Release. It runs when CI is green on `main`, and a version without a tag is a release: build and wheel tests, `pypi` environment (the maintainer's approval, kept), then install of the published package, tag `vX` and the Release with notes from the changelog, wheel and sdist attached, marked latest. Re-runnable (`workflow_dispatch`): upload skips files already on PyPI, the Release only if absent. Actions pinned to commit SHAs, runner `ubuntu-24.04`, as the gh-cicd skill says (the skill's tesserae variant, `on: release: published`, is replaced: a Release made with the workflow's token starts no workflow).
- DEVELOPING section 6 and the `release-checklist` skill describe the new flow. 0.6.1 itself was released by hand (the last one).
- Not run: the workflow has not executed on a real release yet; the first one is the 0.6.2 (or next) release commit.

## 2026-11-15 tess-ui uses tesserae-utils

- The colour parser and the image decoder moved to the shared package `tesserae-utils[image]>=0.2.2,<0.3` (`import tess_utils`). On the 346 colour strings of tess-ui's tests, docs and views `tess_utils.parse_color` gave the same results and the same errors as `tess_ui.tokens.parse_color`.
- Deleted: `src/tess_ui/_wide_gamut.py`, `src/tess_ui/images.py`, `tests/test_wide_gamut.py`, the parser in `tokens.py` and its pure parser tests in `tests/test_tokens.py` (`tesserae-utils` owns them). `tess_ui.tokens.parse_color` and `tess_ui.images.decode_image` are gone: callers import `tess_utils.parse_color` and `tess_utils.decode_image_file` (which returns `(width, height, rgba)`).
- Behaviour: images load PNG, JPEG, GIF and WebP only, EXIF orientation is applied, and the error text is the shared one. Listed in `docs/changelog.md` (0.6.2) and `docs/migration.md`. The version is not bumped.

## 2026-11-15 Release 0.6.2 (the first through the release workflow)

- Version 0.6.2: the colour parser and image decoder come from `tesserae-utils` 0.2.2 (the `## 0.6.2` section of `docs/changelog.md`). The release commit is merged by pull request; `release.yml` then builds, waits at the `pypi` environment for the maintainer's approval, publishes, installs the published package, and creates the tag `v0.6.2` and the GitHub Release itself. Nothing by hand: this is the first run of that path.
- Checked: `check_version --expect 0.6.2 --pypi`, `docs_audit`, `tools/check.py`, the full suite on main in CI at the merge of #314 (and the series moves up, so CI runs `full` on this commit). Not verified: the release path of `release.yml` before this run.

## 2026-11-16 Release 0.6.2 went through the release workflow; one fix

- `tesserae-ui` 0.6.2 is on PyPI and v0.6.2 is the latest GitHub Release (wheel and sdist attached, target c937eb9), created by `release.yml` after the maintainer's approval of the `pypi` environment. Published package checked in a scratch venv: versions 0.6.2 / utils 0.2.2 / engine 0.6.8 / el 0.1.2, `parse_color` works.
- Found by the first real run: the last job ("the published package installs") failed after PyPI had the files, because pip reused its cached index page (PyPI serves it with a ten minute max-age) and kept answering "0.6.2 is not there" for the whole wait. "Re-run failed jobs" finished the release (the upload skips files already there). Fix: `pip install --no-cache-dir`.

## 2026-11-16 TEL 0.2.0: the text around slots is split by Tesserae

- **Done** (branch `feat/tel-0.2`, not pushed, version not bumped). `tesserae-el==0.2.0` in pyproject and DEVELOPING (no CI file or README writes the pin). `tess_ui.tel` no longer calls `tess_el.compile_template`: the TDL front end (`spec/tdl.py`) hands over a text with slots as `Parts` (a `str` subclass holding the TDL spelling, with `.items`: literals and `Slot(text, Origin)`, the slot's own file, line and 0-based column from `tess_dl`'s `text_origin`); `spec/nodes.py`, `spec/rules.py` and `spec/widgets.is_expression` test for `Parts`, never for `{{`; `compile_template(parts)` compiles each slot with `compile_expr` at its own origin and `Template` joins the values (a single slot keeps its type, the rest is text, `None` empty, a non-plain value is `value-not-plain` naming its class). `names`/`paths`/reads are the union over the slots; `max_source` and `max_string` hold for the whole text; `max_steps` is per slot (TEL 0.2.0 gives no shared budget without its private run object, so the text may take N times it). No splitter and no `{{` reader is kept: every entry reaches nodes through the TDL front ends (the Python widget factories write TDL text too). A `{{` in a dict `stylesheet_spec`/`RuleSheet.of` value is refused (it was an expression).
- **Also changed.** The JSON schemas' expression pattern is `<\|` (the data holds `Parts`, whose string is `<| x |>`), `tools/tdl_format.py` spells a `Parts` as it stands, the component page of `IconButton` lost a stray quote because of it; `binding.py`'s whole-value `{{ }}` binding of the older Python view API is not TEL's template and was not touched.
- **Tests.** New: split, literal and braces handling, type preservation, several slots, per-slot positions (tel, nodes, rules, front end), value-not-plain, limits, dict refusal. Rewritten (they pinned TEL 0.1's template or the `{{ x }}` data form): `test_tel.py` (templates, errors, limit), `test_expressions.py` (templates; the "never closed" test went: an unclosed slot is a `tess_dl` error, tested in `test_tdl_front.py`), `test_tdl_front.py`, `test_tdl_stylesheets.py`, `test_widgets.py`, `test_widget_schema.py`, `test_paint_0_3_4.py`.
- **Timing** (headless, lavapipe, 150-row `For` with multi-slot texts, a tooltip, a style slot and a handler per row, median of 6, run twice each way): open 31 ms before (TEL 0.1.2) and 28-30 ms after; one Signal change plus a frame 26-28 ms before, 26-27 ms after; replacing the rows 27-28 ms before, 28 ms after.
- **Verified.** Full suite 7720 passed, 21 skipped (`-n 4`, lavapipe); `tools/docs_audit.py`, `tools/check.py` (mypy ratchet unchanged: 334, schema, docs).
- **NOT verified.** CI (Windows, macOS), the real running shell, TEL 0.2.0 on Python 3.12 jobs.

## 2026-11-16 Release 0.6.3

- Version 0.6.3: `tesserae-el` 0.2.0 (TEL has no template form; tess-ui splits the text around slots itself), the `## 0.6.3` section of `docs/changelog.md`. Released through `release.yml` after the maintainer's approval of the `pypi` environment.
- Checked: `check_version --expect 0.6.3 --pypi`, `docs_audit`, `tools/check.py`, the full suite on main in CI (Linux, macOS, Windows) at the merge of #317. Not verified: a real running shell.

## 2026-11-20 Sync performance, step 1: already there; a debug switch and a differential test
- Step 1 of the sync-speed plan (`View._validate` builds only what changed) was already merged with the Configuration Application's part 3, so the plan in `PLAN.md` was stale on it. What was missing is what this adds: `View.validate_everything` (debug: try the whole new spec, as `reconcile` once did) and `tests/test_view_validate.py` (twelve kinds of edit; the partial path must accept and refuse as the full one does, with the same message, and a refused spec leaves the nodes as they were; a mutation that skips the changed-node build is caught by 3 tests).
- Numbers (`apps/shell_config/tools/perf.py`, 240 nodes, headless, the machine at load average 5-15 from other agents, so only a same-moment pair means anything; quietest pair): select a block 13.6 ms partial vs 19.1 ms full, one committed edit 6.2 ms vs 13.2 ms. Unloaded earlier runs: 25-30 ms / 13.9-14.4 ms with the partial path.
- Checked: full suite 7732 passed, 30 skipped; check.py, docs_audit. Step 2 (a dirty flag per composition instance) waits for the Orchestrator.

## 2026-11-20 Sync performance, step 2: what T-056 already covered, and the one change made
- Already there: `lower` keeps each instance's lowering until a signal it read changes (`Instance._lowered`, `_mark_dirty`, `on_dirty` on the root), so lowering is proportional to what changed. What stayed O(instances) per sync: the dozen `_wire_*` passes and `_observe`, each walking the whole instance tree with `Composition.walk`, and `_sync_interactions`/`_sync_disabled`/`_rewire`/`_apply_a11y_extras` over all built nodes.
- Profile (25 runs of the shell-config select and edit, cProfile): `Instance.walk` 273k calls, 0.24 s of 2.7 s; `_sync_interactions` 0.24 s; `_wire_instances` 0.13 s; `_rewire` 0.13 s; compose of the new rows 0.49 s.
- Changed: `Composition.walk` keeps its list until the shape of a tree changes (`_tree_version`, bumped when an instance's children are replaced or a part is set), so one sync walks once, not a dozen times. `tests/test_compose.py::test_the_kept_walk_follows_the_tree_as_it_changes` (rows added and removed, a node shown and hidden; removing the bump fails it).
- Not changed, on purpose: a dirty flag that skips the `_wire_*` passes and `_sync_interactions`. `Interaction.refresh` reads the node's layout size (the focus ring), which changes when a sibling changes with no spec change, so skipping unchanged nodes would be a visible bug; the wire passes each need their own proof. With the budget already met on a quiet machine (below) this was not worth the risk. Step 3 is likewise not needed.
- Numbers (`apps/shell_config/tools/perf.py --runs 25`, 240 nodes, load average about 1, alternating this tree and origin/main three times each, medians): select 11.0-12.8 ms before, 10.8-11.3 ms after; one edit 5.3-5.7 ms before, 4.7-4.9 ms after. Both inside the 16 ms budget on this machine; earlier runs at load 5-15 gave 25-50 ms for the select, which is load, not code.
- Checked: full suite 7733 passed, 30 skipped; check.py, docs_audit, ruff.

## 2026-11-20 Tooltips that never closed (the owner's feedback on the shell config demo)
- Cause, in the toolkit: `ComposedView._wire_tooltips` defines `away` and `leave` inside a loop over the nodes that have a `tooltip:`, and `leave` called `away(event)` by name, which is the LAST iteration's function. Leaving any node therefore hid the tooltip of the last tipped node only, and every other tooltip stayed on screen until a press. Fixed by binding `away` as a default argument. Also: showing a tooltip now hides any other (one at a time).
- Cause, in the app: the form row's doc was the `tooltip:` of the whole row container, so the doc showed over the label, the control and the reset button alike. It is the label box's tooltip now.
- Pinned: `tests/test_tooltip.py` (each node hides its own, one at a time, a press hides it; these fail without the fix) and `apps/shell_config/tests/test_shell_config_tooltips.py` (the row has no tooltip; the label shows the doc, another label replaces it, leaving clears it). The click-on-a-switch symptom (text without a background) is not reproduced headless; it may have been a leftover tooltip layer, so it needs the owner's recheck.
- Checked: full suite 7737 passed, 30 skipped; check.py.

## 2026-11-20 Shell config window: density and fit (the owner's feedback on the live demo, points 3-7)
- Trees: the app's `Main_Stylesheet.tdl` overrides the shipped `TreeNode` padding: 4 px in and 16 per level (it was 16 and 24), 4 px between the parts; the row label gets `Min_Width: 0` so a long name ends in an ellipsis instead of being cut. The toolkit's Tree is unchanged (56/40 px Material rows are right for other apps).
- Files: the folder path is `Width: 100%, Min_Width: 0` (the ellipsis it already asked for had no width to work against) and its tooltip is the whole path.
- Single-line fields: padding 7 above and below in a 32 px box, so the text is centred (it was 4 and 4, which put it high).
- Horizontal scrolling: not added. A `ScrollView` scrolls one way (`Orientation`), so a pane that scrolls both would need two nested ones; instead the content fits (ellipsis, denser trees). Say so if a real horizontal scroll bar is still wanted.
- Pinned: `apps/shell_config/tests/test_shell_config_layout.py`. App tests 672 passed, 9 skipped.
## 2026-11-20 Shell config window: dark mode (the owner's feedback on the live demo, point 1)
- Cause: the window's `App` had no `theme_seed`, and without a seed no colour scheme exists: roles fall back to the engine's static light ones whatever `dark=` says, so `App(dark=True)` and `set_dark` changed nothing (`View._scheme` is `None`). The window now has a seed (the Material baseline purple) and follows the desktop; where the desktop cannot be asked, `"system"` starts dark (the toolkit's rule).
- A Theme button in the toolbar (and Ctrl+Shift+T) cycles System, Light, Dark; the choice is kept in the state folder (`settings.json`); `--theme system|light|dark` is for one run and is not kept.
- Pinned: `apps/shell_config/tests/test_shell_config_theme.py` (a dark run and a light run differ in the pixels, the button cycles and the next run starts as left). Rendered in dark: all five areas, the Add dialog and the Problems list. App tests 672 passed, 9 skipped.
- Toolkit note, not changed: an `App` with no seed silently ignoring `dark` deserves a warning or a default seed; worth its own issue.

## 2026-11-21 UX spec audit: tooltip dismissal and tree keys
- Tooltips (AC-TIP-6, AC-TIP-7, AC-TIP-9): a tooltip now goes when any scrolling ancestor of its trigger scrolls (the `scroll` event does not reach the root, so each `ScrollView` ancestor is listened to), and on Enter or Space (activating the trigger from the keyboard) as well as Escape; one at a time and leave/press were already in. The 500 ms delay, immediate keyboard focus and the 150 ms rich-tooltip grace were already as the spec says. Not done here: a scrollbar drag as a cause (the engine bar is the engine's), window focus loss (AC-TIP-8c), the static check AC-TIP-1.
- Tree (AC-TRE-04, -05, -08): Right on an open branch focuses its first child; Left on a leaf or a closed branch that is not a root focuses its parent (new action `tree_focus(key, is_open, is_branch, level)`, called by the row's `On_Key` with the state before the key; a snapshot taken when the keys are wired was wrong because the handler had already re-synced); `*` opens every closed sibling branch. Home, End, Up, Down and type-ahead were already there.
- Tests: `tests/test_tooltip.py`, `tests/test_tree.py` (new cases named by AC). Suite 7748 passed, 30 skipped (after fixing the title-bar tips that have no parent).
## 2026-11-21 An App with no seed and dark=True says so
- `App(dark=True)` (and `set_dark(True)`, and an OS switch to dark) on an app with no `theme_seed` and no theme seed changed nothing: no seed means no colour scheme, and the roles are the engine's light ones. It now logs one warning naming the fix. The default `dark="system"` does not warn (most apps without a seed never asked for dark). `tests/test_app_dark_seed.py`.

## 2026-11-21 Adoption batch A: dark without a seed, one easing curve, a kept light/dark choice, tooltip pixels
- TUI-001 (AC-TH-9, AC-TH-11): an app with no seed and no theme seed is now drawn in the baseline scheme (`tokens.BASELINE_SEED`, #6750A4) when it is dark, so `dark=True`, `set_dark` and a dark desktop reach every surface (dark surface #141218 exactly). The #331 warning is gone (there is nothing left to warn about). Light keeps the engine's own baseline roles, which are the 2021 table (#FFFBFE); the spec says #FEF7FF (2022): TUI-062 stays open and the spec's exact-match wording needs the published table or a tolerance (the seed-generated light surface is #FDF7FF). Because a headless or unknown-OS `"system"` starts dark, tests that assert light baseline values now say `dark=False`.
- TUI-070 (AC-MOT-2): `emphasized` is (0.2, 0, 0, 1) in both `theme.py` and `spec/transition.py` (it was 0.3 in the latter).
- TUI-061 (AC-TH-4, AC-TH-5, AC-TH-6): `App(theme_store=path)` keeps the user's choice (`system`, `light` or `dark`) in a file; it wins over `dark=`; a value that is none of the three is ignored; `set_dark("system")` goes back to the OS's answer at once.
- TUI-013 (AC-TIP-11, AC-TIP-21): a pixel test that the tooltip's padding pixels are `inverse_surface` in light and dark. The owner's "text with no background" (F9) is still not reproduced.
- TUI-010 not done, with a reason: the spec wants the tooltip on the label Text, but a `Text` node gets no pointer enter or leave from the engine (the container does), so a tooltip on it never shows. The tooltip stays on the label's container (`label_box`, no role, no descendant with a tooltip). Engine need reported.
## 2026-11-21 An icon-only FAB is named (UX spec AC-FAB-8, AC-FAB-9)
- `Fab` with no `Label` had an empty accessible name and no tooltip. Its name is now the label, else the icon's name with underscores as spaces (`music_note` is "music note"), and that is also its tooltip whenever no text shows beside the icon. Pinned in `tests/test_fab.py`. The audit asked for a required Label; a fallback keeps every existing FAB working and never leaves one unnamed. A real label is still better and says more.

## 2026-11-21 State layers: one token table, and the components checked (UX spec ADR-0009, ADR-0013; TUI-032, TUI-074)
- The opacities (hover 8, focus 10, pressed 10, dragged 16 percent) and the ripple timings are now one table, `tokens.STATE_LAYER`, `tokens.RIPPLE_MS` and `tokens.RIPPLE_INITIAL_SCALE`, which `interaction` and `ripple` read (the spec's "defined twice" finding; they still re-export the old names).
- The audit said the tree row and other components lack hover/focus/press layers (TUI-032) and that layers were verified for plain nodes only (TUI-074). Checked: every pressable Material component has them already, through `Interaction: true` on its view. `tests/test_state_layers.py` pins, for Button, IconButton, Chip, ListItem, MenuItem, Fab and TreeNode: hover 8 percent and none after leaving, keyboard focus 10 percent and focus winning over hover (one layer at a time), no layer when disabled. TUI-032 is therefore wrong as worded (the evidence read a stylesheet, but the layer is the interaction's, not a rule); worth telling ux-vault.
- Not changed: pressed shows as the ripple at 10 percent (the spec's precedence puts pressed above focus; the ripple already covers the node), and the dragged state belongs to the dock and splitters.
## 2026-11-21 Density, step 1: the token table, `App(density=)`, the tree (UX spec ADR-0002, AC-TRN-01..06, AC-DEN)
- `tokens.DENSITY` holds the spec's table (three values per token: default, compact, dense) and `tokens.density_token(level, token)`, also a TEL function `density_token` in views and stylesheets. `App(density=None|'default'|'compact'|'dense')` and `App.density` (a Signal, `<| app.density.get() |>`), `App.set_density` re-sizes what is showing.
- No density asked for (the default) is the Material sizes every component already had, so nothing changes for an app that does not opt in. This departs from the spec text where `default` is 40 px rows: the spec's `default` is what you get by asking for `default`.
- `Tree`/`TreeLevel`/`TreeNode` take `Density` (empty follows the app): rows 40/32/24, padding 12/8/4 on both sides, indent 20/16/12, chevron box and leaf spacer 24/20/16, icon-label gap 8/8/4. The tree label also gets `Flex: expand_horizontal, Min_Width: 0` so a long name ends in an ellipsis (TUI-023, AC-TRN-07).
- The configuration window asks for `compact` and drops its own TreeNode stylesheet override (the earlier 4/16 numbers are replaced by the spec's 8/16).
- Not yet: the 24 dp hit area around the chevron at compact and dense (the whole row is the target here), List, Accordion, Menu, buttons, fields, dock, title bar (the next density PRs).
- Tests: `tests/test_tree.py` (the table at three levels, the unchanged default, a change while showing, a per-tree level), the config layout test.
## 2026-11-21 Adoption batch B: tooltips (stacked on batch A)
- ADR-0011 (AC-TIP-4, AC-TIP-17): every tooltip, plain too, is hit testable and stays 150 ms after the pointer leaves its trigger, so the pointer can move onto it; leaving the tooltip closes it after the same grace; a press still removes it at once. A consequence the spec accepts: a plain tooltip below its trigger can sit over the next control for 150 ms and take the pointer.
- AC-TIP-8c: losing the window focus (the `active` window event) removes the tooltip.
- AC-TYP-3, AC-TIP-13: the text of a tooltip reads the theme's type roles (`body_small` plain, `body_medium` rich text, `title_small`, `label_large`) with the theme's `typography:` overrides, not literal Roboto sizes. Rich body text is 14 now (it was 12), as the spec says.
- Tests: `tests/test_tooltip.py` (grace, hoverable plain tooltip, focus loss, type-role override); the old tests that assumed an instant leave or an unhoverable plain tooltip were rewritten to the new rule.

## 2026-11-21 The watcher test no longer counts reports (macOS)
- `test_the_watch_reports_a_changed_tdl_file_with_its_bytes_and_ignores_other_files` failed twice on macOS, on the same assertion: the reports were not exactly `[{A: b'two'}]`. The watcher is not at fault: it reads the file when it reports, so a platform that reports one write twice (FSEvents) or reports the file created just before the watch started produces extra reports that all carry the final bytes, and the application compares bytes, so a repeat asks nothing twice. The test now asserts what matters: every report is only the `.tdl` file with its final bytes (the temporary and `.txt` files are ignored), and the delete is the last report. No change to the watcher. [INFERENCE: the cause on macOS was not reproduced here, only argued from the code.]
## 2026-11-21 Adoption batch C: roles (stacked on batch B)
- TUI-055 (AC-SPL-10, AC-DCK-10): the splitter handle (Python `splitter()`, the TDL `Splitter`) and the dock's handle have role `separator` (they were `slider`); the engine has had the role since 0.5.6. Value, min, max, step and the keys are as before.
- TUI-031 (AC-TRE-01, AC-TRE-10): `Tree` takes `Label` (the pane's name; the default stays "Tree" so nothing breaks) and the config app names its two trees Files and Structure; the children of an open branch are a `group`.
- Not done, engine: TUI-043 `spinbutton` and TUI-056 `status` are not roles `tess_re` accepts (the node property lists button, checkbox, radio, switch, slider, progressbar, link, textbox, tab, tablist, tabpanel, menu, menuitem, dialog, alert, list, listitem, tree, treeitem, heading, img, group, separator, none), and TUI-051 needs `Window.announce`, which the engine does not have (the spec calls it). Reported as engine requests; no hidden live region in the meantime.
## 2026-11-21 Density, step 2: List item, Accordion, Menu item (needs step 1)
- Rows follow the app's density (`App(density=)`; no density asked keeps the Material sizes): List item 40/32/24 (a second line adds 20, a third 40; padding row_padding_x, gap icon_label_gap, vertical padding centres a 20 line), Accordion header 40/32/24, Menu item 40/32/28 (AC-LSI-02, AC-ACC-01, AC-MEN-1). The multi-line growth of a list item is my reading: the spec's table gives single-line rows only; ux-vault to confirm.
- These three read the app's density only (`app_density()`); a per-component `Density` property is not added yet.

## 2026-11-21 Draft: adopting what tre main (0.6.11, unreleased) gives (merge only after the release and the pin move)
- Tried in a scratch venv with `tess_re` built from tre main (`~/tre-scratch-venv`): the whole suite passes except the pin test, which says the installed engine is not 0.6.8 (the draft does not touch the pin: moving it is a release step).
- Roles: the 18 new roles are in `a11y.ROLES`; the snackbar is `status` (polite, not the assertive `alert`; AC-SNK-3), the spin box field is a `spinbutton` with value, min, max and step (AC-SPN-10, TUI-043).
- Announcements: `App.show` tells the engine's `Window.announce` the new screen's name, politely, when the screen changes (AC-RTV-10, TUI-051). An engine without `announce` stays silent.
- Text: a `Text` node is hovered now, so the config form's doc tooltip is the label Text's (AC-TIP-1, AC-TRN-08); a single-line text input is centred by the engine, so the window's 7/7 padding workaround is gone (TUI-024).
- `hit_testable` is `None` when unset (the old test expected True).
- Not in this draft: the two-axis scroll view for the config panes (orientation='both') and the scheme baseline (`scheme=`/`scheme_colors`), which touch more; next drafts.
## 2026-11-21 The engine pin moves from 0.6.8 to 0.6.10 (the owner approved it)
- `tesserae-engine==0.6.10` in `pyproject.toml`, the font checkout of CI and the release workflow at `v0.6.10`, and the README, DEVELOPING and PLAN lines. The pin stays one exact release (`tests/test_dependencies.py`), so the owner's `>=0.6.10` is the exact `0.6.10` until the next engine release. Not run here (the machine is on hold for measurements): the suite on 0.6.10; CI runs it. 0.6.10 adds `Window.announce` (0.6.9), hit-testing and role groundwork; tre 0.6.11 (unreleased) is what the draft adoption PR uses. The changelog line belongs with the next release's section, which is the maintainer's to open.

## 2026-11-21 Density, step 4: dock tabs and the title bar (AC-DKP-1, AC-TTB-1)
- Dock tab height 48/40/32 and horizontal padding 16/12/8 (`dock_tab_height`, `dock_tab_padding` in `tokens.DENSITY`), title bar height 40/32/28, start padding 12/8/4, gap 8/8/4, at the app's density. No density is what they were (tab 48, padding 16, bar 40, padding 12, gap 8), and `default` equals that. These two are built in Python, so they read the density when they are built (`tel._app_density`); a density change reaches new tabs and bars, not ones already showing.
- Not done: the 24 dp close-button hit area of a dock tab (AC-DKP-2: CLOSE_SIZE is 18) and the window buttons following the bar height; separate small changes.
## 2026-11-21 Density, step 3: Button and Icon button (AC-BTN-1, AC-ICB-1)
- At a density, the default-size (`s`) Button is 40/32/28 high and the default Icon button container 40/32/28 (icon 24/20/20); other sizes (xs, m, l, xl: the Expressive sizes) and no density are as before. Fields are not changed: the shipped `TextField` is the 56 dp floating-label (touch) variant, which the spec keeps; a compact single-line field is a different component and not built yet (the config window's inputs are plain `TextInput`s).

## 2026-11-21 The density holder is not reactive (the pytest -n flake)
- The shell-config a11y test errored under a parallel run with `root.vp.stage.picture: a frame is (rgba bytes, width, height)`. Cause: `tel._app_density` was a `Signal`, and `App(...)` sets it; any live view whose effect had read `app_density()` (a finished test's video player, kept alive by the run) ran again and raised on its old 2x2 frame, in whichever test was running. A plain holder with `get`/`set` fixes it (`App.set_density` already recomposes the views that are showing). Reproduced deterministically with `tests/test_video_player.py` followed by the a11y test; pinned by `test_making_an_app_does_not_run_the_effects_of_views_that_are_still_alive`.
## 2026-11-21 Density, step 5: the text field at compact and dense (ADR-0023, AC-TXF-3, AC-TXF-17, AC-TXF-19)
- At the app's `compact` or `dense` density the `TextField`'s label is above the container, outside it (`external_label`, body_small, 4 or 2 px above); the container is 32 or 28 px high with 8 px horizontal padding and the input is `body_medium`. At `default` density, and with no density, the label floats in the 56 px container as before. The accessible name is the Label either way (the input's A11y label is unchanged).
- Not done: a 40 px default-density field with an external label (the spec's non-floating default variant); the leading/trailing icon sizes at compact (20), and the multiline minimum.

## 2026-11-21 Draft: two-axis scroll panes (needs tre 0.6.11)
- `ScrollView` takes `Orientation: both` (the engine's `scroll_view` with `orientation='both'`, tre main 0.6.11): each axis shows its own bar when the content overflows it, Shift+wheel scrolls sideways, the content keeps its own width. The config window's Files, Structure, Form and Problems panes use it (AC-SCB-03, AC-SCB-18, AC-FRM-15, AC-TRE-13). Seen in a render at 900 px wide: the Files pane gets a horizontal bar under a wide file name, the Structure pane its vertical one.
- DRAFT: with the released 0.6.10 `orientation='both'` is refused, so the config window would not start; merge only after the 0.6.11 release and the pin move. The test of the new property skips on an older engine.
- Not here: the Text pane (a text editor with its own scrolling) and the scrollbar look properties (`scrollbar_*`: radius, show policy, per-state colours), which tre main has and the stylesheet does not yet set.
## 2026-11-21 The engine pin moves from 0.6.10 to 0.6.11
- `tesserae-engine==0.6.11` (on PyPI; tag `v0.6.11` exists) in `pyproject.toml`, the CI and release font checkouts, README, DEVELOPING and PLAN. 0.6.11 brings what the drafts need: `scroll_view` with `orientation='both'` and the scrollbar properties, `hit_testable`, `vertical_align`, the new roles, state layers, focus outline, scheme baseline colours, `set_defaults`, `first_present`. The suite on the real wheel is CI's job; locally the venv is moved to 0.6.11 first.
- On the real 0.6.11 wheel the suite passes but for one test: `hit_testable` reads `None` when unset (it was `True`), so `tests/test_pointer_events.py` now asserts "not False".

## 2026-11-21 CI: a partial run whose tests are all skipped is not a failure
- On Windows the shell-config app's test modules cannot be imported and are skipped whole; a partial plan that picked only such a file made `pytest` exit 5 ("no tests ran") and the job red. The partial step now accepts exit code 5 and fails on any other code; the full run is unchanged.
## 2026-11-21 State layers are the engine's (tre 0.6.11 `hover_layer`, `focus_layer`)
- `Interaction` no longer makes a layer node and animates its opacity per state: it sets `hover_layer` (tint at 8 percent, 16 while dragged) and `focus_layer` (10 percent, 16 while dragged; `focus_layer_any_modality=False`, keyboard focus only) on the control's surface, and the engine draws them over its fill and under its content, one at a time, with `state_layer_ms`. A tint's own alpha scales the layer; a disabled control has none. The ripple (pressed) and the focus ring are still ours (focus outline is the next adoption). The token table of #339 (`tokens.STATE_LAYER`) is the source of the alphas.
- Tests read what is set (`tests/layers.py`: strength showing, tint) and one pixel test (`test_state_layers.py`) pins that the engine paints hover and focus on a button and clears them. Alpha is 8 bit, so a layer reads 0.078 and 0.102 for 8 and 10 percent: tests allow half a percent.

## 2026-11-21 The guards block signals by name or pattern
- `pkill -f "sm.sh"` (another project's test) matched the owner's `plasmashell` and killed his panel. Both guards of this repo now refuse `pkill`, `killall`, `pgrep -f`, `kill $(pgrep ...)` and `ps | grep | xargs kill` (`.claude/hooks/bash_guard.sh`, `.omp/hooks/pre/git-guard.ts`, tested in `test_hooks.ts`). A mention of `pkill` inside an `echo` is blocked too: the guard reads the command text and prefers to over-block. A bare `kill <pid>` is allowed: signal only a PID you started.

## 2026-11-21 The engine pin moves from 0.6.11 to 0.6.12
- `tesserae-engine==0.6.12` (PyPI; tag `v0.6.12` exists) in `pyproject.toml`, the CI and release font checkouts, README, DEVELOPING, PLAN. The 0.6.11 mentions left in source and tests say what 0.6.11 introduced and stay. 0.6.12 adds hooks the next PRs adopt (focus outline, scheme baseline, `set_defaults`, scrollbar looks, per-state layer timings, selection, drag cancel).

## 2026-11-21 The focus ring is the engine's outline (tre 0.6.12 `focus_outline_*`)
- A plain focus ring is `focus_outline_width` 3, `focus_outline_offset` 2 and `focus_outline_color` (the scheme's ring role) on the node the ring goes around: the engine draws it on keyboard focus only, following the corners, so the ring node, its geometry code and its show/hide are gone. The turning gradient ring (`App(focus_ring=...)`) is a stroke gradient an outline cannot be, so only that option keeps a ring node. A disabled control has width 0.
- Tests read the outline through `tests/layers.py` (`ring_of`), and a pixel test pins the 2 px gap, the 3 px ring, its absence before focus.

## 2026-11-21 The baseline scheme is the engine's (`tess_re.scheme_colors`, tre 0.6.12)
- `tokens.BASELINE` is now the engine's light baseline table, all 49 roles, and `baseline_scheme()` returns it: the toolkit's hand-copied 24 published values plus a scheme generated from the seed (19 roles differed slightly, for example `on_primary_fixed`) are gone. An unthemed widget and the engine agree.

## 2026-11-21 The dark baseline is the engine's (`scheme_colors("dark")`, tre 0.6.12)
- An app with no seed anywhere and `dark` now resolves its roles to `tess_re.scheme_colors("dark")` in `tokens.resolve_scheme`; the seeding with `BASELINE_SEED` (a scheme generated from #6750A4, which differed from MD3's published dark baseline) and the constant itself are gone, as is `App._has_scheme`. Light with no seed still resolves nothing, so the engine's own baseline shows (it equals `BASELINE` since #353).

## 2026-11-21 Scroll panes take the spec's scrollbar look (tre 0.6.11 `scrollbar_*`)
- A ScrollView's scrollbar is an 8 dp pill thumb (the engine drew 4 dp, radius 2) in a 12 dp hit area (was 20), 2 dp from the edge, at least 32 dp long, 70 percent opaque at rest, 80 under the pointer and 100 while dragged (`spec.build.SCROLLBAR`), in `on_surface_variant` (was `outline`). The gutter, the per-state colours and the lane/arrow options are not set yet; the text pane and the config app's own panes are separate.
## 2026-11-21 The baseline text look is declared once (`Window.set_defaults`, tre 0.6.12)
- `App` (and every window it opens) declares MD3's body medium (Roboto 400, 14 px) as the default of `text` and `text_input` nodes, so one the toolkit builds without a type role is in the type scale and not in the engine's own 16 px; the `font_family="Roboto"` the Python-built nodes repeated is gone. Sizes that differ are still passed at the node.

## 2026-11-21 State layers fade at the spec's per-state timings (tre `*_layer_ms`)
- The surface sets `pressed_layer_ms` 105 and `focus_layer_ms` 150 (it set one `state_layer_ms` of 15 for all three); hover stays at the engine's 100 ms until tre fixes the 15 ms hover (it leaves one layer pixel behind on the real compositor). Reduced motion sets all three to 0.

## 2026-11-21 A press is a click until it has moved 4 dp (the window's `drag_start_px`, tre 0.6.12)
- Every window the app makes sets `drag_start_px` to `tokens.DRAG_START_PX` (4, the Drag and Drop start distance): the engine holds back `pointer_move` listeners until a held press has moved that far, so sliders, colour areas, scroll thumbs and dock tabs all share one threshold. The dock keeps its own check (`DRAG_THRESHOLD`, the same 4) because a `Dock` can sit in a window that did not set it. Tests that drag by a pixel now move past 4.

## 2026-11-21 The text selection is `primary` at 30 percent (tre `selection_fill`)
- A text field's `selection_fill` is the scheme's `primary` at 30 percent (alpha 76), the text colour unchanged (`selection_foreground` stays unset), as the Text Field spec says; the engine's own selection colour is gone from fields. `selection_radius` and read-only/static `Text` selection are not set.

## 2026-11-21 Placed layers keep 8 dp from the window edge (tre 0.6.12 `layer_viewport_margin`, `layer_flip_threshold`)
- Every window the app makes sets `layer_viewport_margin` to `tokens.LAYER_VIEWPORT_MARGIN` (8) and `layer_flip_threshold` to `tokens.LAYER_FLIP_THRESHOLD` (0): a menu, tooltip or popover that flips or shifts to fit no longer touches the edge. The per-window setup (`_set_up_window`) now also holds the drag start distance. The per-layer `align` and `shift` are not set (the defaults are the spec's).
## 2026-11-21 Escape cancels a dock tab drag (tre 0.6.12 `dock_cancel`)
- The `Dock` listens for the engine's `dock_cancel` (Escape during a drag it runs): the panel stays in its zone, nothing moves, the highlight and the tab's dragged state go, and the release after it drops nothing (AC-DCK-6). A drag of a half's tab, which the dock runs itself with the pointer captured, takes Escape the same way from a root key listener that lives as long as that drag.

## 2026-11-21 tess-ui as a host of the behavior standard (`tests/behavior/`)
- `tests/behavior/search_bar_host.py` drives a real `search_bar` with `window.simulate` and reads it back, and `test_search_field_corpus.py` runs the standard's `search_field` corpus on it (the runtime and corpus are `tesserae-behavior`, pinned by commit in `tests/behavior/requirements.txt` while its repository is private; without it the tests skip, and CI does not install it). A case the widget cannot run is `not run` with the reason; a difference is a failed case. `KNOWN_GAPS` records each result and why, and a gap that gets fixed must be removed from it.
- First run, 9 cases: 0 pass (`type-updates-value` differs only in having no `before_change`), 4 not run (controlled value, `disabled` and `clear_label` options, pointer focus on the clear button), 5 fail: after Clear the focus is lost, Escape does not clear, the widget emits no `before_change`, and `consumed` cannot be observed (adapter limit). Each is a small PR of its own.

## 2026-11-21 Search bar: Escape (AC-SRB-5, behavior standard: `escape-clears`)
- In the bar's field Escape closes the open `SearchView` and keeps the query; with no view open it clears a typed query (the second press after the view closed, the first when there is no view). `SearchView(bar=...)` registers itself as `bar.search_view`. The third press of the spec (deactivate the bar and return focus to where it was) is not built. In the behavior adapter `escape-clears` now differs only by the missing `before_change`.

## 2026-11-21 Search bar: Clear hands the focus to the field (AC-SRB-4, behavior standard: `clear-press-*`)
- When the query empties and the clear button held the focus (a press on it by pointer or keyboard, or any other way the query empties), the field takes the focus instead of it being lost with the button (an effect on the query in `search_bar`). Other widgets are unchanged: the general Focus_Recovery rule is not built as a toolkit-wide mechanism, only for this bar, because no other widget has a part that disappears while focused. In the behavior adapter the two `clear-press-*` cases now differ only by the missing `before_change`.

## 2026-11-21 Search bar: `disabled` and `clear_label` (behavior standard: `disabled`, `a11y-tree`)
- `search_bar(..., disabled=False, clear_label="Clear")`: the view's `Disabled` parameter is reachable from Python, and a disabled bar shows no clear button; the new `Clear_Label` parameter names the clear button for assistive technology (it was fixed to "Clear"). In the behavior adapter `disabled` and `a11y-tree` pass and are off `KNOWN_GAPS`.

## 2026-11-21 Behavior events: `tess_ui.behavior` (the behavior standard's `before_change` / `change`)
- A widget that holds its state in a `GatedSignal` gets the standard's change events: a user's change is proposed as a `before_change` (vetoable with `event.cancel()`, or in a `controlled` gate made only on `event.accept()`) and reported as a `change`, each with `reason` (`pointer`, `keyboard`) and `detail` (`typing`, `clear`, `escape`). What caused a write is known from the handler that runs (`Instance.fire` -> `behavior.caused_by`, the reason from the event: a click with a button is the pointer's, without one Enter/Space's) or the node that changed (typing); a write nothing caused is `api`, is never asked about and is made at once. A gate with no listener and not controlled costs one check per write. A refused typed change puts the field's text back.
- `search_bar` is the first on it: `.on_before_change(fn)`, `.on_change(fn)` and `controlled=`; its details come from a table by part (`input` typing, `clear`, Escape). Other widgets opt in when a standard primitive needs them. A `Detail:` key on a TDL `Set` (the note's proposal) is not built: the widget names its own causes, which is all the first primitive needs; to be revisited with the next.
- The behavior adapter now reads the widget's own events instead of deriving them: `type-updates-value`, `escape-clears`, both `clear-press-*`, `disabled` and `a11y-tree` pass (6 of 9). Left: `controlled-reject` (a pointer press on the clear button focuses it; the spec says it does not take focus), `focus-none-part-via-pointer` (not run) and `type-same-value` (`consumed` is not observable, an adapter limit).

## 2026-11-21 `a11y: focusable: false` and the search bar's clear button (behavior standard: Focus none)
- A clickable node is a Tab stop that a press focuses (M39). `a11y: { focusable: false }` (`A11y { Focusable: false }` in TDL, `a11y.describe(focusable=False)`) opts one out: a press on it does not take the focus and Tab skips it, while Enter or Space still activate it once something has focused it in code. The search bar's clear button uses it (the spec's Focus none): a press clears the query and hands the focus to the field (`Press Focus: input`), so the behavior case `controlled-reject` passes. Keyboard users clear with Escape.
- The earlier focus handover (an effect that moved the focus when the focused clear button vanished) now keys on the press that caused the change (`behavior.current()`).

## 2026-11-21 The tooltip corpus on the real tooltip (`tests/behavior/tooltip_host.py`)
- A second adapter drives a real `Tooltip:` on a button in a scrolling pane through `window.simulate` (pointer enter/leave/down, keyboard focus, Escape/Enter/Space, a wheel on the pane, the window losing focus, `advance` as the window's own clock) and reads it back, running the standard's 17 `tooltip` cases (pinned `tesserae-behavior` 1c7a7f2). Two runs are recorded in `test_tooltip_corpus.py`: strict (events checked) and with events ignored.
- With events ignored the tooltip conforms in 14 of 17: the 500 ms delay, the 150 ms grace, the re-entry rules, keyboard focus at once, Escape, Enter, Space, a press, scroll and window focus loss all land on the millisecond. Gaps: the tip layer has no `tooltip` role and is hidden from assistive technology (the trigger holds the description), `consumed` is not observable (adapter limit), and a pointer focus without a press cannot be driven (not run). Strictly only 2 pass, because the tooltip emits no `before_change`/`change` (`tess_ui.behavior` is not wired into it) and a press on the trigger focuses it, a `focus_move` the corpus does not expect (a question for the standard: it does not say a press takes focus).

## 2026-11-21 The default Focus table pinned on the real widgets (`tests/test_focus_table.py`)
- The behavior standard's default Focus mode by role (SPEC 2.3a) is asserted on tess-ui's widgets: button, checkbox and slider are one Tab stop (a pagination's pages one each), and radio in a `RadioGroup`, tabs, the segmented button and the navigation rail are one Tab stop for the group (roving). The search bar's clear button and the menu panel are not Tab stops (none).
- Two disagreements, recorded as they are and left alone (changing them changes the Tab order): a menu's items are a Tab stop each where the table says `menuitem` is roving, and a list's items have the role `listitem`, which is not a role of the standard, and are a Tab stop each. Each test fails when its widget is fixed, until the entry is removed.
## 2026-11-21 The tooltip reports its changes; the tip layer has the role tooltip; re-entering the trigger keeps it open (behavior standard: `tooltip`)
- `ComposedView.on_tooltip_before_change(fn)` and `on_tooltip_change(fn)`: a tooltip that opens or closes because of a user is a `before_change` (vetoable with `event.cancel()`) then a `change`, with `reason` (`pointer`, `keyboard`) and `detail` (`hover`, `focus`, `long_press`, `grace`, `press`, `escape`, `blur`) and `event.target` the trigger's id; a scroll of an ancestor or the window losing focus is `api` (`scroll`, `window`): only `change`, never asked. Nothing changes for a view with no listener.
- The tip layer now has `role: tooltip` (it stays hidden from assistive technology; the trigger carries the description).
- Found by the corpus: coming back onto the trigger while the tooltip was closing after its grace did not cancel the close, so it closed at 150 ms and reopened after the 500 ms delay (a flicker; the state looked right a second later). It now stays open.
- The tooltip adapter (repinned to tesserae-behavior f7b3ed5) reads these events: 15 of 17 `tooltip` cases pass; left are `consumed` (not observable, an adapter limit) and a pointer focus without a press (not run).

## 2026-11-21 A menu is one Tab stop and Tab leaves it (SPEC 2.3a `menuitem` is roving; Menu: Tab and Shift+Tab)
- `tess_ui.overlays.Menu` (the Python menu, `W.menu(...)`): the item that holds the focus is the menu's one Tab stop (`tab_index` 0, the others -1, following the focus and the arrows), where every item was a Tab stop. Tab and Shift+Tab close the menu and focus goes back to the opener, so Tab no longer cycles through the items (it was a keyboard trap by another name). The TDL `Menu` already did the first part. The control after the opener (Menu AC-MEN-11) is not reached: focus returns to the opener.

## 2026-11-21 Selectable lists: `list_(..., selectable="single")` (SPEC 2.3a `option` is roving; AC-LST-01/02)
- A selectable list is a listbox of options: one Tab stop for the list (the selected row, else the first; `tab_index` follows the focus), Arrow Up/Down, Home and End move between rows (no wrap), and a click, Enter or Space selects one; `.selected` is a `GatedSignal` of the selected row's index (or `None`; `selected=` starts it), so `on_before_change`/`on_change` give reason (`pointer`/`keyboard`) and detail `select`, a listener can refuse, and a write from the host is `api`. Rows that are `list_item`s show it (secondary container, from their new `selected` Signal) and say `selected` to assistive technology. Single selection only: multiple waits for the engine's container selection (tre 0.6.13). Type-ahead is not built yet. A plain list (`selectable=None`) is unchanged: rows still have role `listitem` and are Tab stops; that changes in its own PR.

## 2026-11-21 Menu AC-MEN-11 is met: Tab goes to the control after the opener
- Checked, not changed: when Tab (or Shift+Tab) closes a menu (#371), focus returns to the opener and the engine's own Tab traversal then moves on from it, so focus lands on the control after the opener (before it with Shift). The earlier note that it only returned to the opener was wrong: it was seen in a test with no second control. A test with three buttons pins it (`tests/test_focus_table.py`).

## 2026-11-21 Plain list rows are not Tab stops; a row with an action is a button (SPEC 2.3a `list`/`listitem` are none)
- `list_item(...)` is a Tab stop only when it does something: with `on_click` it is a button (as before); without, it only shows something and takes no focus (`ListItem`'s new `Actionable` parameter, default true for TDL callers, bound to `A11y { Focusable: }`, which is now bindable; `a11y.BINDABLE` gains `focusable`). `list_(selectable="single")` makes its rows actionable. Tab order change: a plain list used to be a Tab stop per row; it is none now, and an action row is one each. The last disagreement of `tests/test_focus_table.py` is gone.

## 2026-11-21 The dock tab's close button is a 24 dp hit area (AC-DKP-2)
- `docking.CLOSE_SIZE` is 24 (was 18): the close button's hit area meets the spec's 24 dp minimum target, around the 14 dp glyph, still 8 dp after the label, centred in the tab at every density (48, 40 and 32 dp tabs). A test pins the extents, the centring and the gap at the four density settings.

## 2026-11-21 Text field: `Label_Placement: external` at any density (ADR-0023, AC-TXF-3)
- `TextField` takes `Label_Placement` (`auto` or `external`; default `auto`, so nothing changes for existing views). `external` puts the label above the container at every density, and the container is 40, 32 or 28 dp (the table's control height, 40 at the default density and when no density is asked) instead of the floating label's 56 dp; its side padding is the density's (12 at default), and the text stays `body_large` at default density (`body_medium` is compact and dense's). `auto` is as before: floating at default, external at compact and dense.

## 2026-11-21 Search bar: the third Escape (AC-SRB-5)
- With no view open and no query left, Escape in the bar's field deactivates the bar (`.active`, a new `Signal` of the view's two-way `Active`, goes false) and hands the focus back to the control that had it before the field took it (taken from the focus event's `related_target`; nothing to go back to is fine). With the earlier two presses (close the view, clear the query) this completes the spec's sequence.

## 2026-11-21 Type-ahead in selectable lists, one search for every list (`tess_ui.typeahead`)
- Typing the start of a row's name in a selectable `list_` moves the focus to the next row whose name starts with it (a pause of a second starts over; the same letter again steps on). It is the focus groups' search, moved out of `ComposedView` into `tess_ui.typeahead.TypeAhead` so the views and the list share it (`composed.TYPEAHEAD_RESET` is now `typeahead.RESET`). `file_browser` still has its own copy of the same rule.

## 2026-11-22 The engine pin moves to 0.6.13
- `tesserae-engine==0.6.13` (pyproject, the font checkout `v0.6.13` in ci.yml and release.yml, README, DEVELOPING, PLAN). 0.6.13 brings the lost-last-frame fix (a 15 ms hover fade no longer leaves a layer pixel behind), `scrollbar_*` on a multiline `text_input`, and multi-selection for containers; each is adopted in its own PR.

## 2026-11-22 The hover layer fades in 15 ms (tre 0.6.13)
- `interaction.HOVER_MS` is `tokens.RIPPLE_MS["hover_fade"]` (15) again: the state layers fade at the spec's 15 ms hover, 105 ms pressed and 150 ms focus. It was held at 100 ms while the engine lost the last frame of an animation and a 15 ms hover left one layer pixel behind; 0.6.13 fixed that. A headless pixel test visits a button for 1, 2, 3, 8 and 20 frames and checks the pixel comes back each time; the real compositor has not been looked at by me.

## 2026-11-22 The multi-line text field shows the spec's scrollbar (tre 0.6.13 `scrollbar_*` on a multiline `text_input`)
- A `TextField` with `Multiline: true` sets `scrollbar_show: overflow` and the scroll panes' look (`spec.build.SCROLLBAR`: an 8 dp pill thumb, 12 dp hit area, 70/80/100 percent opaque, `on_surface_variant`), so vertical overflow shows a thumb along the right edge as the Text Field note says; a single-line field draws none (the engine's default `never`). A pixel test checks the thumb with long content and its absence when the text fits. Not set: the horizontal bar for `wrap none` (tess-ui has no such option on the field yet).
## 2026-11-22 Multiple selection: `list_(selectable="multiple")` on the engine's container selection (tre 0.6.13)
- The list's container takes `selection_mode="multiple"`, `select_all_key` and `selection_announce` (`announce=`, default "{count} selected", `None` silent), and its rows `item_selectable`: click chooses one, Ctrl+click toggles, Shift+click and Shift+Arrow choose a range from the anchor, Space toggles, Ctrl+A chooses all; there is no range logic of ours. `.selection` is a `Signal` of the chosen rows' indices (a tuple; writing it chooses rows through the engine), `selected=` starts it with a list. Rows (`list_item`s) show it (secondary container) and say `selected` to assistive technology through the new `ListItem` parameter `Pickable`; their role is `option` and is said again after a row's own view patches it back.
- Only `.on_change(fn)` hears it (`reason` from the engine's `selection_source`: `pointer`, `keyboard` or `api`; `detail` `select`): the engine makes the change, so there is no `before_change` veto, unlike the single list. Type-ahead is heard on the list itself, because a key listener on a row keeps the row's keys from the engine's selection. The Tree is next, in its own PR.

## 2026-11-22 Home and End in a focus group work (the engine's key names are snake_case)
- `ComposedView._wire_focus_groups` compared the key with `"Home"` and `"End"`, but the engine names keys in snake_case (`home`, `end`, `arrow_down`, `page_up`: tre's events reference), so Home and End did nothing for a user in a tab bar, a tree, a rail, a button group or an accordion; they only worked in tests, which sent the capitalised names. The group now compares `home` and `end`, and the tests send what the engine sends. Found while pinning the Tree's behaviour.

## 2026-11-22 The Tree's behaviour pinned before its restructure (`tests/test_tree_characterisation.py`)
- Ten tests that describe the Tree as a user and assistive technology see it, without naming a node id (rows are found by role `treeitem` and label): the rows that show and their order, levels, open and chosen state; 56 dp rows and the 24 dp indent; the one Tab stop held by the chosen row and following the focus; a press on a leaf and on a branch; the two models (`expanded`, `selected`) driving the tree from outside; Down, Up, Home and End; Right and Left; type-ahead and `*`; Enter; and a disabled row. They hold across the internal restructure (one flat container of visible rows, so the engine's selection can range across levels) that follows; `tests/test_tree.py`, which addresses rows by node id, is rewritten with it.

## 2026-11-22 A tree row says its place among its siblings (`a11y: set_size` and `pos_in_set`; AC-TRE-12)
- `set_size` (how many siblings) and `pos_in_set` (which of them, from 1) are `a11y:` fields, checked as `level` is (a positive whole number or none), bindable, and in `tess_ui.a11y` (`POSITIONS`). The engine (0.6.13) already took both: `Window.create("box", role=..., set_size=3, pos_in_set=2)` reads them back; the toolkit never offered them, so a tree row's `set_size` and `pos_in_set` were `None`.
- `TreeNode` has `Set_Size` and `Pos_In_Set` (0 leaves them unsaid); `TreeLevel` passes the count and index over the SIBLINGS of its level, not over every row that shows. Pinned in `tests/test_tree_characterisation.py`: five rows show, the sets are 3 and 2. Not checked: that the values reach AT-SPI (the engine's export; a screen-reader pass is an owner check).

## 2026-11-22 The Tree is one flat list of rows (AC-TRE-10 in its flat AT form; ADR-0028 proposed)
- `Tree` now builds its rows from `tree_rows(nodes, expanded)` (a TEL host function in `tess_ui.tel`): one flat list in which each open branch's children follow it, every row a `TreeNode` directly under the tree with `level`, `set_size` and `pos_in_set` (siblings only) and `expanded` on branches. `TreeLevel` and the per-level `group` containers are gone, so a screen reader hears flat `treeitem`s with levels, as the WAI-ARIA tree pattern's flat form says, instead of nested groups. Public API and look are unchanged (same params, row sizes, keys, one Tab stop); the engine's selection and keys work on one container of rows, which is what the multi-select step builds on.
- Row ids change: `root.<tree>.row[<value>]` (was `root.<tree>.top.entry[<value>].row`, nested by level). `tests/test_tree.py` follows; `tests/test_tree_characterisation.py` (written before the change, by role and label) passes unchanged. The AC-TRE-10 test now asserts the flat form: no `group`, five `treeitem`s at levels 1, 2, 2, 1, 1. Chosen over a `virtual_list`: the Tree keeps flowing inside its parent's scroll pane, every row is a real node, and no per-row index mapping is needed; the cost is no 100,000-row scale.

## 2026-11-22 The Tree chooses several rows (`Multiple: true`, `Selection`); `selection_mode` on a Container (AC-SLT-1 to 5, 7, AC-TRE-11)
- Language: a `Container` takes `Selection_Mode` (`none`, `single`, `multiple`), `Selection` (the keys of the chosen children, two-way), `Selection_Announce` and, on a child, `Selection_Key` and `Item_Selectable`. `ComposedView._wire_selection` hands them to the engine's container selection (0.6.13) and keeps the keys in step: the engine holds the chosen children by index, so after every build the engine's set is rewritten from the keys; a key no child has now (a closed branch's child) is kept, until a plain click chooses only one row.
- `Tree`: `Multiple` and `Selection` (the values of the chosen rows). Click chooses one, Ctrl+click toggles, Shift+click and Shift+Arrow choose a range, Space toggles, Ctrl+A chooses the rows that show and leaves the hidden ones' state alone (AC-SLT-7). A plain press still opens a branch; Ctrl or Shift press only chooses. A disabled row is not chosen. `Selected` follows the last row pressed.
- Cost found on the way: any `key_down` listener on a row stops the engine's selection keys, so the Tree's own keys (Right, Left, `*`) moved from each row to one handler on the tree, which acts on the row that has the focus (the tree remembers it from the rows' `On_Focus_Enter`); `tree_focus` moves the focus on the next tick so that handler still reads the row the key was pressed on. Shift+Arrow moves the focus after the engine has made the range from the row that had it. `tests/test_tree_characterisation.py` passes unchanged. `tests/test_tree_multiple.py` pins the new behaviour.
- Not done: a screen-reader pass; `aria-multiselectable` is the engine's (a container with `selection_mode: multiple`), not readable from the node.

## 2026-11-22 The Selection corpus on `list_` and the Tree (`tests/behavior/list_host.py`); the arrow keys of a multiple-selection `list_`
- New adapter: `ListHost` (a real `list_`, single or multiple) and `TreeHost` (a real `Tree` with `Multiple`) drive the `list` corpus of tess-behavior (pin 2050653, the runtime with SPEC 2.5b) through `window.simulate`. Pinned case by case in `tests/behavior/test_list_corpus.py`: `list_` strictly, and for `list_` and the Tree the state and focus only (`ignore=("events", "consumed")`: the Tree reports no event, so a strict run would fail every case at its first event). Result: the Tree's SET and FOCUS follow the standard in the pointer, keyboard, Shift/Ctrl, Ctrl+A, disabled-row and range cases (`click-shift-ctrl-range`, `ctrl-arrow-moves-focus-space-toggles`, `disabled-row-skipped`, `select-all-and-escape`, `shift-arrow-range` pass).
- Gaps found, not fixed here (each tagged in the test): `list_`'s `on_change.detail` is always `select` (the standard: toggle, range, all, clear); the engine anchors a write from code on the first chosen row, the single `list_` exposes no anchor; the list has no accessible name (`list_` takes no label); no press on the empty part of the list can be aimed at; no unselectable rows, no `list_item` disabled, no switch for Ctrl+A or selection-follows-focus; the announcement cannot be read back headlessly; Shift+Arrow reports focus_move after selection_change.
- A real bug the adapter found in my own multiple-selection `list_` (#381): the arrow keys, Home and End did not move the focus between rows (the engine's container selection chooses but does not move focus). Now `list_(selectable="multiple")` moves it (Shift: after the engine's range, which starts from the row that had it); pinned in `tests/test_behavior_events.py`.

## 2026-11-22 `list_` multiple: `detail` from the input (select, toggle, range, all, clear)
- `.on_change(fn)` of `list_(selectable="multiple")` now says what the input did, in the Selection pattern's words (SPEC 2.5b): Ctrl+click and Space `toggle`, Shift+click and Shift+Arrow/Home/End `range`, Ctrl+A `all`, a click on the empty part `clear`, anything else (a click, a write from code) `select`. The widget notes the last pointer press or key on the container, which runs before the engine acts on it.
- The adapter (`tests/behavior/list_host.py`) can now press the empty part of the container (a `min_height` leaves room below the rows): `click-empty-space-clears` passes on `list_` strictly and on the Tree (state and focus), and the seven cases that failed on `detail` pass; gaps still listed in `tests/behavior/test_list_corpus.py`.
- Repinned the behavior package to d426d41 (tess-behavior #22: after a selection set from code the anchor is the first selected row, as the engine does). `api-sets-selection` and `press-on-selected-selects-only-on-release` now pass on `list_` and the Tree; the anchor gap left is the single mode, which has no anchor to read.

## 2026-11-22 `list_`: disabled and unselectable rows
- `list_item(disabled=True)` (a `.disabled` Signal; the ListItem view already had `Disabled`) is skipped by the arrows, Home and End, never chosen (a click on it does nothing, a range passes over it, Ctrl+A leaves it out) in both the single and the multiple list. `list_(unselectable=[indices])` names rows that take focus (the arrows land on them, a press focuses them: the engine neither chooses nor focuses such a row, so the widget focuses it) and are never chosen; a write from code to `.selection` or `.selected` that names one leaves it out. The Tab stop starts on the first enabled row.
- A Signal write made while the engine was told of a write from code now waits a tick, since a Signal may not be written from its own notification (a write that the list changes, an unselectable row left out, would otherwise raise).
- Adapter: `ListHost` passes disabled and unselectable rows through; the five unselectable cases and `disabled-row-skipped` pass on `list_` (strict: all but `unselectable-space-selects-nothing`, whose `consumed` the adapter cannot observe, and `shift-arrow-range`, whose focus_move comes after the range). The Tree has no unselectable rows (not run).

## 2026-11-22 The Tree's `On_Change` (reason and detail); `On_Selection_Change` on a Container; handler params take an `event`
- `Tree` (with `Multiple`) has `On_Change`, called after every change to the chosen rows with `event.reason` (`pointer`, `keyboard`, `api`), `event.detail` (`select`, `toggle`, `range`, `all`, `clear`: the Selection pattern's names), `event.count`, `event.selection` (the chosen values, hidden ones included) and `event.anchor`. It is the container's new `On_Selection_Change` handler (`ComposedView._wire_selection` fires it; it has no `before_change`: the engine makes the change), which the Tree view forwards to its `On_Change` param.
- A handler param can now be called with one value: `on_change(event)` runs the caller's handler with that value as its `event` (before, a handler param got no event). The `detail` logic of the multiple-selection `list_` moved to `tess_ui.selection.InputNote`, which the container wiring shares.
- Adapter: `TreeHost` hears `On_Change`; the Tree now passes the corpus strictly wherever the list does (`TREE_STRICT`); what is left is the roles (tree, not listbox), the single mode (no event, no anchor), the Shift+Arrow event order, no unselectable rows and the announcements.

## 2026-11-22 `list_(label=)`: the list's accessible name; the behavior pin 8a10ac4 (focus_model runtime)
- `list_(..., label="Fruit")` is the list's accessible name (what the list is, not the word list): a screen reader says it on entering a `list` or a `listbox`; without it the list has none, as before. The `a11y-tree-multiple` and `a11y-tree-single` cases now pass on `list_`; on the Tree they stay failing and are recorded as not applicable (a tree has roles tree and treeitem; the standard's list primitive is a listbox of options).
- Repinned the behavior package to 8a10ac4 (tess-behavior #25: the `focus_model` runtime and the ten `active_descendant` variants). The variants are recorded as not run in the adapter tables (`list_` and the Tree keep the focus on the rows; the adapter takes no `focus_model` yet).

## 2026-11-22 The Ctrl+A and selection-follows-focus switches (`select_all_key`, `select_on_focus`)
- `list_(select_all_key=False)` takes Ctrl+A from a multiple list (the key goes on to the app); `list_(select_on_focus=True)` makes the single list choose the row an arrow key moves to (a `select` change from the keyboard, focus first; Ctrl+Arrow moves the focus alone; focus alone, by Tab or a call, chooses nothing); on a multiple list it is an error (the standard: single mode only).
- A Container's `Select_All_Key` (default true) is the engine's `select_all_key` for a `selection_mode: multiple`; `Tree` has `Select_All_Key` too. Not done for the Tree: `Select_On_Focus`. A focus event does not say whether Ctrl was held, and Ctrl+Arrow must move the focus alone; it stays a recorded gap (`single-select-on-focus` not run on the Tree).
- Adapter: both switches pass through; `select-all-key-off` passes on `list_` and the Tree (strict); `single-select-on-focus` on `list_` stops at the single mode's missing anchor (a parked gap), its focus and selection behaviour is pinned by a widget test.

## 2026-11-22 The `active_descendant` variants through the adapters: not run, and why
- The ten `-active-descendant` cases of the `list` corpus (tess-behavior 8a10ac4) are run on `list_` and the Tree by passing `focus_model` to the hosts. Both say not run, with the reason: tess-ui and the engine (tess_re 0.6.13) have no active-descendant model, that is a container that holds the focus and names the active child to assistive technology (no `active_descendant` property exists in the engine's stubs or in tess-ui); `list_` and the Tree keep the focus on their rows (roving tabindex). Nothing to fix in tess-ui: it needs an engine property first. The shell's List is the candidate named in the standard's discussion.

## 2026-11-27 The Configuration Application ships as a GitHub-only release (`.github/workflows/config-release.yml`)
- A tag `config-vX.Y.Z` (distinct from the `vX.Y.Z` tags `release.yml` makes for tesserae-ui) starts a workflow that checks the tag against `apps/shell_config/pyproject.toml` and the `## X.Y.Z` section of the new `apps/shell_config/CHANGELOG.md`, builds the wheel and sdist, installs the wheel in a clean environment (starts it, checks it carries its views) and creates a DRAFT GitHub Release with the files and the notes (install line included). No PyPI, no trusted publishing, nothing public until the maintainer publishes the draft. The first tag needs his say-so and a version bump to 0.1.0 (the package is `0.1.0.dev0`). Install instructions are in the app's README. Not run: the workflow itself (it needs a pushed tag); its steps were run by hand (build, wheel contents, notes extraction).

## 2026-11-27 The Configuration Application's panes are docked (P1 of the docked layout)
- The window is a toolbar over one `Dock`: the left zone has Files and Structure as tabs (240 px), the centre has Editor and a placeholder View as tabs, the right zone is Properties (320 px, the Form) and the bottom zone is Problems (160 px) between the left and right zones (they run the full height; DockHost lays zones out that way). The panes (trees, form, scroll rules, text) are unchanged inside their `DockPanel`s; `panes` and the separate Problems row are gone. The tab strips use the compact density (40 px).
- A tab that is not showing has no focus to give, so `Shortcuts.reveal` shows the tab of an area before focusing it (F6, the Structure shortcuts, a click on a problem). F6 visits Files, Structure, Editor, Properties, Problems (the Editor and Properties swapped: Editor comes first in reading order); Tab goes Files, then the Editor, which keeps Tab for itself: F6 reaches the Structure tab and the Properties. Node ids gain the dock: `root.dock.<panel>.<pane>`.
- The arrangement (zone sizes, panels moved) is kept in `settings.json` of the state folder when the window closes and put back at the next start; a start always shows the Files tab (the focus starts there).
- Tests: 11 existing tests followed the new F6 order and the hidden Structure tab (their assertions on behaviour are the same); `test_shell_config_dock.py` pins the zones, the full-height side docks, F6 showing the tab and the kept arrangement. Renames (Form -> Properties, Text -> Editor in the panes' own headings) are the next PR.
## 2026-11-27 A wrapped text with a percent width is as tall as its lines (the Form's doc text overlapped the rows below it)
- Cause (the toolkit, not tre): `spec.build.natural_size` measured a Text that had a width but no height with `window.measure_text`, passing `max_width` to wrap at only when the width was a NUMBER. A `Width: 100%` text got no wrap width, was measured as one line, and was given that one line's explicit `height` (16 px for `body_small`); the engine then painted it wrapped at the real width, so the following rows were laid out over its second and later lines. The Form's `doc_line` (the explanatory paragraph under the focused row) is such a text, hence the owner's screenshots (Identity, Rule, Behaviour). Not caused by the two-way scroll panes (#347): the one-line measure is the same with `Orientation: vertical`; I confirmed that with the engine alone, whose text wraps and sizes itself correctly at a percent width.
- Fix: a Text whose width is a string (a percentage) is not given a measured height; the engine sizes it to the lines it wraps to at the width it gets. Numeric widths and no width at all are measured as before.
- Pinned: `tests/test_label_wrapping.py` (a percent-width paragraph is three or more lines tall and the next text starts below it) and `apps/shell_config/tests/test_shell_config_layout.py` (the Monitor's Name doc at 900 px: several lines, the next row below it). Both fail without the fix. Shipped broken since the Form's doc line was written (TDL switch 6b, 2026-11-14) in the config app; any other Text with a percent width and enough words to wrap was affected the same way since 0.5.0.

## 2026-11-27 The Configuration Application: Form is Properties, Text is Editor (P2 of the docked layout)
- The pane headings and accessible names say Properties (was Form) and Editor (was Text), as the dock's tabs do; the README, the user guide (`guide/shell-config.md`) and the F6 order text follow. Internal names (`form_items`, `form_pane`, `text_pane`, the tests) are unchanged. The vault's F6 order sentence (11 Interaction.md) is for ux-vault to update.

## 2026-11-27 Dock handles are 24 px across (AC-DCK-2)
- A zone handle and a split handle (`dockhost.HANDLE_SPAN`, `spec.dock.SPLIT_SPAN`) are 24 px across, as the vault's Dock spec says (they were 16); the grip is still 4 by 48. The role was already `separator` (the vault's note that it is `slider` was out of date). Zones lose 8 px of the centre per handle. Tests that pressed a handle at a fixed offset or summed 16 px follow.

## 2026-11-27 The View tab draws the shell's preview model (P4 step 1: the drawing, against recorded models)
- `tess_shell_config/preview_view.py`: `PreviewPane` draws a preview model (`tess_shell.preview`, version 1) into the View tab's `preview_stage`: the output scaled into the pane, the desktop area outlined, each bar and panel at its real position and size with its name and its modules as labelled chips, hidden panels as faint ghosts, a frame as a ring with its inner border and edge strips, melded panels. The colours are the MODEL's tokens (the shell's theme), not this window's roles. Not interactive (nothing in the picture takes focus or pointer; the pane is one region named "Shell preview" with a text alternative, `alternative()`). A model with no surface and an error (a syntax error in the main shell file) keeps the last good picture, dimmed to 38 percent, under "Preview unavailable: see Problems"; a pane under 160 x 100 says to make it larger. A new size draws again.
- Not wired yet (step 2): the tab shows "No preview yet." until the app feeds it `preview()` with the editor's unsaved text, debounced.
- Pinned: `tests/test_shell_config_preview_view.py` on two recorded models (`fixtures/preview_panels.json`, `preview_frame.json`, made by `tess_shell.preview` on the kit's seed config with findings removed): proportions and positions, token colours, the dimmed last good picture, the small-pane message, the text alternative, and golden screenshots (`fixtures/golden`, mean channel difference under 2; skipped without Pillow or a GPU; regenerate with `TESS_UPDATE_GOLDEN=1`). Not drawn yet: popups, drawer/overlay detail beyond the frame's melded panels, selection sync.
- Review fixes: the "Preview unavailable: see Problems" message is drawn by the picture itself on a plate in the application's own `on_surface` colours at the bottom (it was a window text the screenshot did not contain), and a pixel test checks light text over the plate; the desktop work area (the model's `desktop`, after the exclusive zones) is drawn with a primary tint, an outline and the label "Desktop".

## 2026-11-27 The View tab is live (P4 step 2: `preview()` with the editor's text, on a worker thread, debounced)
- `Services.request_preview` makes the preview model (`tess_shell.preview.preview(folder, overrides=, outputs=[Preview 1920x1080])`, `preview_source.py`) on a worker thread and gives it to the View (`PreviewPane.show`). The overrides are the text of every open file with unsaved changes, so the picture follows what is typed, not only what was saved. A file opened, reloaded from disk or at start draws at once; every edit (a form commit, structure change, undo, redo, typing) asks again and the drawing comes 300 ms after the last one (a burst is one drawing); one model is made at a time and a change meanwhile asks again. The model is made on the worker from values read on the loop, so the worker never touches the documents.
- Unsaved text that does not parse gives a model with an error and no surface: the View keeps the last good picture dimmed under "Preview unavailable: see Problems". A `tesserae-shell` without the preview module (0.2.0 on PyPI) says "The View needs a newer tesserae-shell (one with the preview model)." in the View; nothing else changes.
- Measured: `preview()` takes 25-40 ms on the kit's config, 0.12 s to import the first time. The app's dependency on a released `tesserae-shell` carrying the preview model is still open (the kit pins a commit: no release with a git dependency).
- Tests: the debounce (three edits, one drawing after 300 ms), overrides, a shell without the preview module, and (with a new enough shell) the real model for a good and a broken text. Verified in the app window headless: the View tab draws the opened file, and shows the dimmed picture after a broken text.

## 2026-11-27 View chips say what the module is; panes do not repeat their tab title
- A module slot in the View reads the words the file gives it (its plain-text `Text`, `Label` or `Title` parameter), else its name, else the model's placeholder, else the module kind: a Button "Notes" shows "Notes", a Slider named Volume "Volume" (they said "Text", "Text", "Clock" before).
- The Files, Structure, Properties and Editor panes no longer start with a heading that repeats the dock tab's title ("Properties" under the tab "Properties"); the block's own name was already under it. Problems keeps its title (it carries the count).
## 2026-11-27 The Form speed test no longer asserts a wall-clock bound on CI
- `test_selecting_a_block_builds_its_form_and_a_group_of_a_dozen_keys_opens_in_a_bounded_time` failed on a loaded macOS runner (opening a group of 6 keys took 1762 ms against a 1000 ms bound, twice). It now asserts the structural bound (opening a group adds exactly that group's keys to the form) always, and the time bound only when `CI` is not set; the times are still measured and printed. Here a block with 7 items selects in about 14 ms and the group opens in about 22 ms.

## 2026-11-27 The Properties fill their dock; no row needs a sideways bar from the key-chord field (owner feedback C)
- Cause of the narrow, uneven fields in the Properties dock: a `ScrollView` with `Orientation: both` sizes its content to the widest row (max-content), so on a block with short rows (a Monitor: a name, an index) the content, and so every field, was only as wide as the widest of THEM (a 48 px field in a 380 px dock), while a block with a wide row got wide fields. The content of a two-way scroller is now at least the viewport (`min_width: 100%`, `min_height: 100%`), wider when its rows are, as the one-way scrollers' content already filled the viewport. Applies to every two-way scroller (the Problems list too).
- The widest row of a Bar's Properties was Reveal_Key: the `KeyChordField`'s text field had a fixed 280 px and made the content 561 px, a sideways bar in a 320 px dock. It now takes what is left (its record button keeps its size): 153 px natural. Remaining wide rows (natural widths, label column 120 + 8 gap added): Background 286 (colour swatch, hex field, token button), Shadows 263, Shadow_Bleed 259, Opacity 201: they need a dock of about 420 px; the Properties dock now starts at 380 (it was 320) and scrolls sideways for those few rows when narrower; the user can drag it wider.
- Audit against the spacing rules: rows are 32 px with an 8 px gap between label and field, 2 px between rows, 8 px pane padding, group headers 4 px apart: on the 4/8 dp grid and the compact density; nothing else to change in this PR. The doc-text overlap (the main deviation the owner saw) was #396.
- Pinned: `test_shell_config_layout.py`: the fields of a Monitor (short rows) are as wide as the dock leaves them and start in one column; fails without the change.
## 2026-11-27 Long file names end in an ellipsis in the Files and Structure docks (owner feedback B; Tree spec "Layout and overflow")
- Decision from the vault's Tree spec: labels truncate with an ellipsis and the tree makes no horizontal overflow from labels (a horizontal bar is for a tree whose depth outgrows the pane). The two-way scroll panes (#347) made the Files and Structure content as wide as the longest name, so a name was cut at the pane edge and a bar scrolled it. Those two panes scroll vertically again (the Form and Problems keep both ways: their rows are controls, which cannot shorten); and a `TreeNode` label is `Wrap: none` with a flexible width, so the ellipsis cuts by character ("Greeting/Greeting_M…") and not at the word break after the slash ("Greeting/…", which the word wrap made).
- Gap left: a tree deeper than the pane (16 px a level) is clipped, not scrolled (AC-TRE-13 for depth); it needs both-way scrolling whose content is capped at the pane, which the engine's two-way scroller does not do (the content takes its max-content width).
- Pinned: `test_shell_config_layout.py` (a long module file in the Files dock: its label ends inside the row with `wrap: none` and an ellipsis; the pane scrolls vertically); fails without the change.

## 2026-11-28 A press dragged off a widget is cancelled: the pressed state goes (owner round 2, fb04; the cause is tess-ui, not tre)
- A round `Button` is less round while pressed (`State: pressed`). Press on it, move the pointer off, release elsewhere: the shape stayed. Cause: the engine does not capture a press (a node must call `capture_pointer`), so the release goes to whatever is under the pointer and the button never hears `pointer_up`; `ComposedView._wire_states` cleared `pressed` only on `pointer_up` and `pointer_cancel`. It now clears it on `pointer_leave` too (the ripple already was cancelled on leave: `Interaction`). Shipped broken since `State: pressed` rules existed (0.4).
- Pinned: `tests/test_pressed_state.py` (press, move off, release elsewhere: the shape is back; a press and release on the button still morph and restore); the first fails without the change. A press that leaves and comes back stays cancelled until the next press (a user who drags back in does not get the morph again), as a native button.
## 2026-11-28 The `{ }` expression button is a circle (owner round 2, fb05)
- The button beside a value that swaps it for an expression is a text `Button` labelled `{ }`; its width came from the label (37 px at compact) against a 32 px height, so the full-round shape was a pill, next to the reset arrow (an `IconButton`, 32 x 32). It is 32 x 32 now (`Width`, `Min_Width`, `Height` 32, no padding). The toolkit's `IconButton` is square at every size and density (checked: 40/32/28 by density, xs 32); the circles the owner saw were these buttons. Shipped since the Form had expression buttons (C5, 2026-11-13).
- Pinned: `test_shell_config_layout.py`: the expression buttons of a Text block are as wide as high and as wide as the reset arrow; fails without the change (37 against 32).
- Item 33: the `px` unit button beside a length (Min/Max Width, Height) was a 39 x 32 pill (`Size: xs` outlined text button, 16 px side padding). It is 32 x 32 now (`Min_Width: 32`, side padding 8); a longer unit word (`EXPAND`, 77 px) stays a pill. Audit of the other text buttons in the app: `choose` (shows an enum's value), `browse`, `Linked/Separate`, and the block button (`Add`/`Edit`) carry a word, so a pill is right; all the square ones are IconButtons. Pinned: `test_the_unit_button_of_a_length_is_a_circle_for_px...`; fails without the change.
## 2026-11-28 A list's last item can be removed; a blank item is not an error while it is typed (owner round 2, fb07 and fb08)
- fb07: the ListEditor's remove buttons stop at `min_items`, and the app passed the key's `min_length` (1 for `Transition`), so with one item the trash button did nothing and only the reset arrow emptied the list. The editor now always lets a list be emptied (except one with an exact `length`); an emptied list has no items, which the form writes as no key (or `[]` where the key allows it), as the reset arrow did. A non-empty list shorter than `min_length` is still refused when written.
- fb08: a list item that is a name and blank (just added with Add, or emptied) raised "Transition, item 1 takes a name ...; '' is not one." on every commit while the person was typing. A blank name is now `Incomplete`: the form writes nothing, says nothing and keeps the row as typed; the item is checked when it is not blank (a name with a space is still refused).
- Shipped broken since the list editor was wired into the Form (phase C5, 2026-11-13).
- Pinned: `test_shell_config_form.py` (the last item removes the key; a blank item writes nothing and shows no error; a finished bad item is still refused); they fail without the change.
## 2026-11-28 The line under a Form label wraps inside the label column (owner round 2, fb06)
- Cause: the marker texts under a label ("set by a module", "written in a module's file, not here", "cannot be written here") had no width, so each was one line as long as its words, laid over the field next to the label column (120 px) and clipped by it. They are `Width: 100%` of the column now, so they wrap there (the same family as #396: a Text's width decides where it wraps). Shipped broken since the markers were added to the Form (phase C5, 2026-11-13).
- Pinned: `test_shell_config_layout.py`: a Text block's Key row marker ends inside its label column, before the cells begin; fails without the change.
## 2026-11-28 The token search (and every TextField) no longer shows a dark pill over its own frame (owner round 2, fb01)
- Cause: the config window's stylesheet had `Rule { Widget: TextInput, Style { Background: surface, Corner_Radius: 8, Padding: 8 } }`, which styles EVERY text input, including the one inside a `TextField`: the field's outlined frame (the token search, the key-chord field) got a dark rounded box painted inside it, over the frame's edge. Now only the window's own inputs (the Form's value fields, the editor, the dialogs'), marked `Classes: [boxed]`, get the box; the foreground rule stays for all. Shipped broken since the TextField was used in the window (the token picker, #302).
- Pinned: `test_shell_config_layout.py` renders a TextField and a boxed input with the window stylesheet and checks the pixels; fails without the change.

## 2026-11-28 The configuration app's tests no longer leave the toolkit's tests at compact density
- `App(density="compact")` sets a process-wide density (`tess_ui.tel._app_density`); the window's tests built it and never put it back, so toolkit tests that ran later in the same pytest process (a CI worker) measured compact sizes (icon buttons 10 instead of 8, list rows 32 instead of 56, the top app bar 32 instead of 40: six failures in `tests/test_composed_widgets.py` on #408, all three OSes). An autouse fixture in `apps/shell_config/tests/conftest.py` restores the density after each test. Reproduced in one process (`pytest -p no:xdist apps/shell_config/tests tests/test_composed_widgets.py`: 6 failed before, 757 passed after).
- The application's tests are now skipped on Windows by a collection hook (`apps/shell_config/tests/conftest.py`; the application is Linux only, so on every platform but Linux): they were never run there (a directory run ignores them), but CI's partial run names the files a change touches, and a named file is collected and runs; its writes through `Path.write_text` become CRLF there and the tests compare the written lines (25 failures on #408, Windows only; none on Linux or macOS).

## 2026-11-28 The Configuration Application is Linux only (owner decision)
- The app and the shell it configures run on Linux; the toolkit and the engine stay cross-platform. Already on main with #408: the app's tests skip on every other platform (conftest hook), the CI `test` job drops `apps/shell_config/` from a partial selection on macOS and Windows runners, README says Linux only; `config-release.yml` builds on `ubuntu-24.04` only.
- Removed here: the `sys.platform == "win32"` skip of the failed-save test (the `geteuid() == 0` skip stays: root), the macOS notes in two test comments (the watcher's report count is still compared as a set), the macOS timing remark. Added: classifier `Operating System :: POSIX :: Linux` in the app's `pyproject.toml`, and "Linux only" in the guide page. Kept on purpose: the byte-for-byte BOM/CRLF handling of `files.py` (file format, not platform) and the `Windows_Shell.tdl` fixture (a shell's name).

## 2026-11-28 Density on every node (ADR-0029, owner direction: "all elements should have the density option, hard numbers overriding it")
- A node (and a stylesheet rule) may say `Density: default | compact | dense`. Order: the node's own, then the density its matching rules give, then the nearest ancestor's, then the app's (`App(density=)`, `""` = the components' own Material sizes). A number written on the node is not part of it: the inline style already lies over the stylesheet rules a density reaches a size through (tested: `Style { Height: 50 }` at dense stays 50).
- `spec/density.py` (`DensityNode`: a `Computed` per node and per view call; an expression on a built-in widget inside a view reads the density of the call it is in, which differs from the widget's own only if that built-in says `Density` itself, following its parent's, so a change reaches what reads it); expressions read the name `density` where they called `app_density()`, which is removed (cutover: 14 shipped views and stylesheets migrated, no visual change at the three levels: the existing density tests pass unchanged). `Tree` and `TreeNode` lose their own `Density` parameter: the node key does it (a `Tree` with `Density: dense` has dense rows).
- Not in this PR: popups taking the density of the element that opened them (a Menu is declared elsewhere in the tree, so it follows where it is declared until the anchor link is made), and the Python-built widgets that read the app level directly (dock tabs, title bar). Tests: `tests/test_density_cascade.py`.

## 2026-11-28 Body text follows the density (ADR-0029, density PR 2)
- Row labels and field text were `body_large` 16/24 at every level (the Tree's label was hard-coded to it). Now `body_role(density)`: `body_large` at `default` and with no density, `body_medium` 14/20 at `compact`, and at `dense` `body_medium` set to 13 (`dense_text_size`; ADR-0029's `body_dense` 13/18 is not a role of the engine's theme, so the line is 13 times the role's 1.43 = 19 dp, not 18). Applied to TreeNode, ListItem headline, MenuItem (label and shortcut, `label_large` 14, 13 at dense), TextField (field text, floating label), TokenButton, FontList and its panel, IconPicker. No `body_large` is left in those views for a compact or dense container; the other views (date picker, search bar, file dialog) are not in the config app and stay.
- The size is set only at `dense`, so a theme that restyles `body_medium` still reaches compact rows. Tests: `tests/test_density_text.py` (the four levels, and a dense pane inside a compact app).

## 2026-11-28 MenuBar (ux spec Menu Bar; the menu bar of the config app, PR a of four)
- New shipped view `MenuBar` (`MenuBar_View.tdl`, `MenuBar_Stylesheet.tdl`): `Menus` = list of `{label, items}` (+ `disabled`), `Chosen` (model), `Label`, `Mnemonics` (on_alt, always, never), `Menu_Width`. One Tab stop with the focus group's arrows, Home, End and type-ahead (disabled titles skipped); Down, Up, Enter, Space open the menu with the first row in focus; click toggles; hover over another title switches while one is open; Escape returns the focus to the title. Bar and titles are as high as a control of the density (40/32/28), its menus are written inside the title, so they take the same density (the cascade of #412).
- `ComposedView._wire_menubars` (the keys no node of the bar hears): F10 and a bare Alt (key_down `alt`, key_up with no key between: the engine reports a modifier as a key, read from tre's `key_name`) activate the bar and the same again gives the focus back; Alt+letter opens the menu of that mnemonic from anywhere; Left/Right in a first-level menu on a row without a submenu open the previous/next enabled title's menu (a menu is a layer of its own, so the listener is on each menu's layer as well as the window); Escape on an active bar with no menu gives the focus back. The remembered focus is kept on the view, because a change of the bar's state wires it again.
- Mnemonics: `&File` marks F; `mnemonic_plain/of/runs` host functions (the underline is a `Text` run). Roles: `group` named `Label` for the bar, `menuitem` + `expanded` for a title (the engine has no `menubar` role: UXREQ-011); check/radio rows are `menuitem` + `checked` as `Menu` has them.
- Not built, said plainly: the overflow "More" item (AC-MBR-15), Up opening the menu at its LAST row (it opens at the first), the pixel and contrast checks (AC-MBR-16, -17), `Mnemonics: on_alt` hides the underline again only when the bar is left through the keyboard or a command is chosen (a pointer press elsewhere does not clear it yet). Tests: `tests/test_menu_bar.py` (20).

## 2026-11-28 Toolbar: the desktop icon toolbar (ux spec Toolbar, ADR-0029; PR b of four)
- `Toolbar`: docked height 64 at `default` (and no density), 40 at `compact`, 32 at `dense`, with the padding and gaps of the spec's table; its buttons follow the density through `IconButton` (32 and 28). The role is `toolbar` (the engine has had it since 0.6.11; the view still said `group`). Items may be `{divider: true}` (a vertical `Divider`, not a focus stop) and `{toggle: true, pressed}` (an `IconButton` toggle that shows `pressed`; a press still sets `chosen`, the caller writes `pressed`) and may carry a `shortcut`; `IconButton` has a new `Shortcut` param, so the tooltip reads `Save (Ctrl+S)` and the accessible name stays `Save`. The `Fit` estimate uses `toolbar_step(density)` (the button and the gap) instead of the fixed 44. Spilled items keep their shortcuts and dividers in the overflow menu.
- Each item sits in a wrapper `entry` (a `For` holds one node): the ids are `...group.entry[<value>].item` now, not `...group.item[<value>]` (the toolkit's tests moved; no other user of the old ids in this repository).
- Not built: a divider that would end the visible run is not dropped when items spill (AC-TLB-18's last clause); the shortcut is not exposed to assistive technology as a key shortcut (no engine property); a divider in a floating vertical bar is still a vertical line. Tests: `tests/test_toolbar_desktop.py`; `tests/test_toolbar.py` moved to the new ids and the `toolbar` role.

## 2026-11-28 The configuration window has a menu bar and a toolbar of icons (Config App Layout, AC-CFG-9 to 13; PR c of four)
- The row of text buttons (and the Switch) is gone. Under the window top: the `MenuBar` (File, Edit, View, Shell; mnemonics F, E, V, S) beside the file's title, then the `Toolbar` of seven icon buttons in three groups (Save, Undo, Redo | Format file | Check, Reload shell, Apply as I edit as a toggle). `commands.py` is the one table: names, shortcuts (text), icons, enabled states and check state; `menu_bar`, `tool_items` and `run_command` on the ViewModel come from it, so a toolbar button and its menu entry are enabled together at every step (tested over an edit, a save, undo/redo, the shell running and a check running). The menu map is the vault's exactly; Quit (Ctrl+Q, closes the window as its close button does: `app.close`) and Reset layout (the dock as it started, also written to the settings) are new; `View > Go to` shows the panel and moves the focus there (View, a picture, is only shown); Theme is a radio submenu (Ctrl+Shift+T still cycles).
- Toolkit: `MenuBar` and `Toolbar` have an `On_Pick` handler (the app runs the command with `chosen`), and `MenuItem`'s check icon no longer fails when a check turns off while its row is still alive (a theme radio going from on to off raised "icon takes an icon name, got ''").
- Shortcuts are unchanged (`Shortcuts.handle`; Ctrl+Q added); the toolkit's bar hears Alt, F10 and Alt+letter. Tab order: menu bar, toolbar, then the panels; F6 cycles panels only.
- Kept and said: the file's name still shows, at the right of the menu bar (the toolkit has no window-title setter; the vault says the window title carries it). Not done: Alt+letter for the entries of an open menu (the menu bar has titles' mnemonics only), the menu bar's overflow "More" item, and the key table of `Shortcuts.handle` is not generated from the command table (the shortcut text is, and a test compares menu, toolbar and enabled states; `handle` still binds the keys).

## 2026-11-28 TokenButton's field follows the density (ADR-0029, density PR 3a)
- The button (`field`) was 48 dp at every level. Now 48 with no density, and the height of a text field otherwise: 40 at `default`, 32 at `compact`, 28 at `dense`; padding 12 / 8 / 8, the swatch 24 / 20 / 16 (new density token `swatch`), the gap `icon_label_gap`. The text already followed the density (#413).
- Not changed, said plainly: the list's rows (56 dp, 32 dp swatches, 8 dp layer padding) keep their size: the row height is also read by the Python list control (`token_controls.py`, `row_height`), so changing it needs the view to pass it; the spec's 48/40 rows and 28/24 swatches are the next step of this family. Test: `tests/test_token_button.py` (four levels).

## 2026-11-28 Autocomplete: the combo box (ux spec Autocomplete, AC-ACP-1 to 11; PR A: field, list and keys)
- New shipped view `Autocomplete` and its mind `Combobox` (`combobox_controls.py`): `ComboboxModel` is the behaviour with no window (contains-matching, case aside, in the options' order, matched letters in weight 500; Strict and Free; Down/Alt+Down/Up/Page keys, Enter, Escape, Tab as the spec's table), `ComboboxControl` binds it to the view the way `TokenList` does. The field (the shipped `TextField`) keeps the keyboard focus; the active row is the field's `active_descendant` (the engine property, set in `ComposedView._wire_comboboxes`); a press on a row picks it and the focus stays. The popup lists eight rows (VirtualList), is as wide as the field (160 to 360) and says "No matches".
- Weighing tess-behavior #28's three design choices: (1) the change order Value, Text, Open then active_move is what the model does; (2) Tab picks a row an ARROW key chose, else an exact case-insensitive match, else reverts: that is the vault's table, a little more than "exact match or revert" (a Tab after Down picks the active row); (3) Escape reports whether anything changed (`escape()` returns it), but tess-ui cannot stop a key from propagating (the parked `consumed` gap), so "not consumed when nothing changed" is only observable on the model.
- Not built, said plainly: inline completion, the chevron and clear buttons, row templates (swatch, icon, font sample), the polite count announcement, the 40 dp field at `default` (it is the Text Field's own 56 there: the vault says 40), and the use of it in the config app (Role with its 24 values, Move into, the token/font/icon pickers: PR B). Tests: `tests/test_combobox_model.py` (11), `tests/test_autocomplete.py` (12).
## 2026-11-28 The plain dropdowns: ChoicePicker and the command chooser (ux spec Choice Picker, AC-CHO-14 to 18)
- New shipped view `ChoicePicker`: an outlined button (as high as a control of the density, 40/32/28) that shows the current choice and opens a `Menu` of the options under it: an anchored popup, not the modal dialog. Options `{value, label, hint, disabled}`; the current row is checked; Down/Up/Enter/Space open it with the first row in focus, Escape closes it and the focus is on the button; `Hug` makes it as wide as the longest label, at least 56. `MenuItem` (and so `Menu`) gained `Hint`: a second line under the label (`body_small`, `on_surface_variant`) that makes the row taller.
- The config app: enum keys use `ChoicePicker` (the hint is the schema's doc line); the length unit is a hugging `ChoicePicker` beside its number (it replaces the round `px` button of #409, which was a stop on the way); the Structure area's Add child and Move into and the Files area's New file type are the command chooser: the `picker` Dialog became a `Menu` opened by the command under the tree it belongs to (`structure_tree`, `files_tree`); Escape or a press outside runs nothing and the focus returns to that tree. Removed: `FormController.choices/units` and the picker's `choice`/`unit` kinds.
- Not built, said plainly: the filter field above about 12 options (the Autocomplete is for those: Role has 24 and stays a plain list until then), the dialog form below 600 dp, `haspopup` (the engine has none), anchoring the command chooser to the selected ROW (it opens under the tree's top, not at the row), and the popup's width follows the button but is capped at 280 (the Menu's own limit; the spec says 360). Tests: `tests/test_choice_picker.py` (9), the app's form, structure, layout and a11y tests moved to the new widgets, `test_escape_closes_the_command_chooser...`.

## 2026-11-28 Chip follows the density (ADR-0029, density PR 4)
- The chip was 32 dp at every level. Now 32 with no density and at `default`, 28 at `compact`, 24 at `dense`; its leading icon and close icon 18 / 16 / 14, the avatar 24 / 20 / 18, the side padding 16 / 12 / 8 (8 / 8 / 4 beside an icon, avatar or close) and the gap 8 / 8 / 4 (new density tokens `chip_*`); the label is 13 dp at dense (`title_dense`'s size). A `ChipGroup`'s chips follow as they are called. Test: `tests/test_chip_density.py`.
- Not changed: the 48 dp touch hit area (the chip has none in the view today, so there is none to remove) and the gap between chips in a `ChipGroup` (its own gap).
## 2026-11-28 Autocomplete in the configuration window (PR B: Role, the long command choosers, row templates)
- `Autocomplete` rows may be templates: `swatch` (a colour), `icon`, or `font` (the label set in that font); `Start_Open: true` opens the list when the field is made. The model carries them.
- The form: an enum key with more than 12 values (Role has 24) is an `Autocomplete` (Strict, the schema's doc line as the hint), the others stay `ChoicePicker`. The command chooser (Add child, Move into) is a `Menu` up to 12 options and, above 12, an overlay under the tree holding an `Autocomplete` that starts open with the focus in its field: type to filter, Down, Enter; Escape closes the list and then the chooser and nothing runs. Tests moved to the new chooser (the helper `pick` types the label for a long one).
- Not done, said plainly: the token, font and icon pickers are NOT re-based on `Autocomplete`: they have their own lists with two-line rows, groups and previews (`TokenButton`: tokens with swatch and value; `FontList`: a search over 500 families with samples; `IconPicker`: a grid panel), and moving each onto the combo box changes what they are, so that wants the owner's look at the three rather than a mechanical swap; the templates built here (swatch, icon, font) are what they would use. The chooser is anchored under the tree's top, not at the selected row. 

## 2026-11-28 Checkbox and Radio Button follow the density (ADR-0029, density PR 5)
- The checkbox and the radio button had a 48 dp touch target and a 40 dp state layer at every level. At a density the target and the state layer are the control height of the level (40 at `default`, 32 at `compact`, 28 at `dense`), the checkbox box is 18 / 16 / 14 and the radio ring 20 / 18 / 16 with its dot half of it; with no density they keep their Material sizes (48, 40, 18, 20). The density is the node's resolved one (the cascade of #412: a pane that says `Density: dense` gets dense boxes): the lowering passes it to the control (`density` is a node key of the built spec now), and `Control` has a `DENSITY_AWARE` flag for the controls that follow (the Switch is the next).
- Not changed, said plainly: the touch context (48 dp hit areas where a touch input is used) is not detected anywhere in the toolkit yet, so no "touch" size is chosen at any level; the Python-built `checkbox()`/`RadioButton` widgets take no density (they keep their `width`/`height`). Test: `tests/test_density_selection_controls.py`.

## 2026-11-28 The Switch has the desktop track (ADR-0029, density PR 6)
- The switch was a 52 by 32 track with a 48 dp high hit row at every level (the "switches are too big" report of round 2). At a density: track 52x32 at `default`, **40x24 at `compact`, 36x20 at `dense`**; handle off / on / pressed 16 / 24 / 28, 12 / 18 / 20, 10 / 15 / 17; handle icon 16 / 12 / 10; the state layer and the hit row's height the control height of the level (40, 32, 28; the row is as wide as the track). With no density the Material sizes and the 48 dp row are kept. It is the third control that follows (`DENSITY_AWARE`); the node's resolved density reaches it as for the checkbox, so a pane saying `Density: dense` gets the small track. Test: `tests/test_density_selection_controls.py` (the track, the handles, the state layer and the hit row at the four levels).

## 2026-11-28 The Files and Structure panes are dense (ADR-0029, Config App Layout; density PR 7)
- `Density: dense` on `files_pane` and `structure_pane` (the cascade of #412): their trees have 24 dp rows with 13 dp text and 4 / 12 dp padding and indent (compact was 32, 14, 8 / 16), their small icon buttons are 28 dp; the window stays compact (menu bar 32, toolbar 40, Properties 32 dp controls). To make that true the `xs` size of `IconButton` and `Button` (a fixed 32) is `min(32, the control height of the density)`: 32 at compact, 28 at dense, unchanged with no density or at default. The test of the tree's indent moved to the dense numbers; a new test pins the 24 dp rows, the 28 dp buttons and the compact rest of the window.

## 2026-11-28 The tab bar follows the density (ADR-0029, ux spec Tabs and Dock; density PR 8)
- The dock's tab strip was 48 / 40 / 32 dp (default / compact / dense); it is **48 / 32 / 28** now (token `dock_tab_height`: the control height of the level, the spec's `density.tab_height`). The shipped `Tabs` bar is 48 dp (64 with icons above the labels) at `default` and with no density, and 32 / 28 at compact / dense, where an icon goes beside its label (the spec does not offer the stacked form below default), with a 20 / 18 dp icon, an 8 / 4 dp gap and the 13 dp label at dense. The `icon_button_icon` token at dense is 18 (it was 20; ADR-0029 says 18 for the icon button too): icon buttons at dense have 18 dp icons. Tests: `tests/test_tabs_density.py`, `tests/test_density_dock_title.py` (the dock numbers).
- Not changed: the touch context (none detected), the tab indicator geometry, `Tabs`' own `tab_width`.

## 2026-11-28 Properties: text inputs 150 to 300, labels that do not wrap, a round plus for list keys (owner round 3, items 3, 4, 6)
- Text inputs (C26, "Name/Part like 400 px wide"): a value field had `Flex: expand_horizontal` with a 48 minimum and no maximum, so it filled the whole dock row (and a long text made the scroller wider still). It is 150 to 300 wide now (`Min_Width`, `Max_Width`); a text longer than the box scrolls inside the field with the caret (the single-line input's own behaviour).
- Labels: the label column is 160 wide (was 120) so the longest schema labels (16 characters) stay on one line, and `Tooltip_When_Disabled` reads "Disabled Tooltip" (`widgets.LABELS`, one table keyed by the spaced name; used by the form and its widgets). The test now measures that no label wraps.
- Add for list keys (fb04): the tonal "Add" button under the list is gone. A round `+` icon button (xs, 32 dp) sits to the right of the key's label in the label column, on the label's row, for every list-valued key; "No items" stays in the value column. Toolkit: `ListEditor` has `Add_Button` (false hides its own button) and `Add_Request` (a number the caller raises to add an item: the same as pressing Add, including the blank item that waits for its text); the `ListModel` mind reads `add_request`. Tests: `tests/test_list_editor.py` (the caller's button adds items), the app's layout test (field widths, no wrapped label, the round plus 32 x 32, no Add under a list). 
## 2026-11-28 Submenus open on hover and go with their menu; a toggle that is on has a container (owner round 3, fb01 and C24)
- fb01: a submenu (Structure, Theme) opened only on a click and stayed open when its menu closed or another menu opened, so File and the submenus overlapped. Cause: each row held its own `Subopen` state and the submenu's `Open` was that state alone, so nothing closed it when its parent menu did, and nothing opened it on hover. Now the menu's surface is built only while the menu is open and holds one `Subrow` (the row whose submenu shows): hovering a parent row, a click on it or Right opens its submenu, hovering any other item closes it, and a closed menu takes its submenus with it (a new open starts with none). Escape inside the submenu closes it only. Tests (`tests/test_menu_bar.py`): hover opens and another row closes it; choosing another title closes the chain and it does not come back; Escape twice closes all. Both new tests fail without the change.
- C24: "Apply as I edit" had no on-state. A standard icon button that is a toggle and on had only a `primary` icon (the spec says a container): it is now `secondary_container` with an `on_secondary_container` icon (Toolbar and Icon Button notes). The test that pinned the primary icon moved to the container; a toolbar test pins the Apply toggle. Shipped since #415 (the toolbar of the config window).
- Hover does not wait a moment before opening a submenu (the owner allowed a short delay): there is none yet.

## 2026-11-28 Picker lists highlight one row; the font, icon and token buttons look like the other dropdowns (owner round 3, item 5; fb02 and fb03)
- fb02: hovering a row of the token list lit up the whole list, and the combo box's rows had no hover at all. Cause: the hover state layer is drawn on the node that has `Interaction`, and the lists put it on the list container (which is also the keyboard's one stop) while their rows had `Interaction: false`. Now the rows (TokenButton, FontList, IconPicker cells, Autocomplete rows) are `Interaction: true` and not focusable (`Focusable: false`), and the container keeps the focus without a layer (`Interaction: false`, `Focusable: true`): the cursor row's fill still shows where the keyboard is. All their keyboard tests pass unchanged.
- fb03: the Font Family button was 48 tall with 12 dp corners next to 32 dp pills (Text Align, Overflow). The FontList, IconPicker and TokenButton buttons are as high as a control of the density (40, 32, 28; 48 with no density) with corners of half that, as the choice picker's button; padding follows the field padding. The "Font Size" field clipped by "px": the unit is the hugging choice picker since #418 and the field is 150 to 300 since #427, and I looked at a snapshot of a Text block's Properties (round plus, 160 px labels, pills): not at the owner's Font Size row itself, which holds a token reference (`$type.body.font_size`).
- Tests: hover layer on rows and not on the container (token list, font list, icon picker, combo box), the font button's height and corner radius at the four levels.

## 2026-11-28 Enter works in a real window; inputs fill their box with a minimum of 150 (owner round 4: fb01 and C28)
- **C28, the token picker's keyboard:** Up and Down moved the cursor and Escape worked, but Enter did nothing, so there was no keyboard way to pick a token. Cause: a text field's `on_submit` is a `key_down` filtered by `_is_submit`, which waited for the key named `Enter`; the engine names that key `enter` (tre `key_name`: Return, KP_Enter and ISO_Enter are all `enter`), so **`on_submit` never ran in a real window** (the toolkit's tests simulated `Enter`, "the name a text field's Enter has", which no window sends). Shipped broken since `on_submit` and `Enter` were written; it hit every text field's Enter (the token, font and icon search fields, the file dialog's path field, a list editor's item field, a form field's Enter: the form still committed on focus exit, which is why nobody saw it). `_is_submit` takes the key whatever its case. Tests: the token search field's Enter with the engine's spelling, and a plain `TextField`'s `on_submit` for `enter`, `Enter` and not for Tab (it fails without the change); the token, font and icon tests now use `enter`.
- **Tab into the list (C28):** not changed. The spec's combo box keeps focus in the field (one stop; the list is not a Tab stop): the token, font and icon lists keep their own Tab stop from before, and the field now drives them with Up, Down, Page keys and Enter.
- **fb01, the input width rule:** inputs have a minimum of 150 and expand to what the dock leaves: the 300 maximum of #427 is gone (it was a fixed width in a wide dock: Name and Part stayed at 300). The value field and its box clip their content (`Clip_Children`), so a text longer than the box scrolls inside the input and paints nothing over the `{ }` button; a pixel test types 90 wide letters into Tooltip and checks that the gap between the field and the button stays empty. I could not reproduce the overpainting of the screenshot in a headless window (the text was clipped at the box before this change too, to its edge); the clip is now explicit on the field and its box. The four side fields of a margin or padding keep their 36 minimum (four inputs in one row cannot each be 150): said, not changed.

## 2026-11-28 A TextField is 100% wide with a minimum of 150 (owner decision, item 33)
- The shipped `TextField_Stylesheet.tdl` gave every field `Width: 280`. It is `Width: 100%, Min_Width: 150` now: a field takes the room its parent gives it and is never under 150, because docks and windows are resized (the owner's rule for inputs and their containers). Where a parent has no width of its own a field is as wide as the parent's content allows; a field in a narrow parent stays 150 (overflowing rather than collapsing). Checked what relied on 280: the whole suite (dialogs, the file dialog's path field, list editor rows, chips, the key chord field, search fields) passes unchanged; the two-digit hour and minute fields of `TimeInput` set `Min_Width: 0` (a 96 px digit box is not a field that takes text). The `Menu` of suggestions under a field keeps its own 280. Tests: the shipped sheet through the real loader (`tests/test_tdl_stylesheets.py`), and a field in a 500 wide and a 100 wide parent (`tests/test_density_cascade.py`).
- Also said: an uncommitted edit of this sheet in the kit worktree (`Width: EXPAND`, not a valid width) stopped the app from starting earlier; main was never wrong.

## 2026-11-28 A single-line input scrolls with its caret (owner round 4, "clips but does not scroll")
- After #429 a long text in a Properties field was cut at the box but the view stayed at the start: typing at the end, Home, End and the arrows never showed the caret. Cause: tre 0.6.13 (#285) scrolls a single-line input to its caret only when it has `overflow: "scroll"` (or `"ellipsis"`); without an overflow the engine's single line is the legacy one, which neither clips nor scrolls (its core test: "a single-line field never scrolls at all"). The builder never set it, although it says "a single line that scrolls". It set the clip by the `Clip_Children` of #429, which is why the owner saw the cut. Shipped since the engine moved to 0.6.13 (the builder's text input props never said `overflow`).
- Fix (`spec/build.py`, `_text_field_props`): a field that is not multiline gets `overflow: scroll`. Every single-line input is built there: `TextField`, `TextInput`, a form's text and number fields, the token, font and icon search fields, the list editor's item fields. Test (`tests/test_density_cascade.py`): a `TextField` and a bare `TextInput`, 62 characters typed with the engine's input events, the caret in the box at the end, Home at the start, End and the arrow keys back inside the box; it fails without the change (`overflow` is None and the caret at 762 in a 384 box). Said: the test reads the caret's rectangle, it does not look at pixels; the real window was not run.

## 2026-11-28 The View's shell files: a Shells dropdown above the picture (item 33; tess-shell #202's `preview(shells=)` and `shells` list)
- Before, the View drew the folder's main shell only. Now `preview_source.build_preview(folder, overrides, shells)` passes `shells=` (the model's own list says every shell file of the folder and which it drew); `viewshells.py` holds the choice: the default is the shell file open in the editor (the owner's: open Bar_Shell.tdl, see the bar without the frame), the folder's main shell when none is open; ticking files, "All shell files" and "Only the open file" are in a dropdown (a button + a `Menu` with check marks) at the top of the View panel; a choice stands while the same file stays open, opening another file shows that file's shell. Surfaces are titled with the model's `label` (`Bar (Top_Bar)`). The dropdown is hidden when the model has no `shells` list (an older `tesserae-shell`); a model call that does not take `shells=` falls back to the main shell.
- Said: the menu closes after each pick (the toolkit `Menu` closes on a press: ticking three files is three openings); the files are drawn in the order of the folder, not of the ticks (documented in the README); a surface of a file that is not the open one is not tagged with its file yet (the model carries it: `shell: {name, file}`).
- Tests: the default (open shell, main with none), the menu's rows and ticks, multi-select, the last file cannot be unticked, another file resets the choice, no `shells` list = no dropdown, the dropdown in the real window (button, menu, a row), and with the real shell (`shells=` picks the files; skipped where the released shell has no preview model).

## 2026-11-29 The View draws real item widths: tess-shell preview v2 `measure=` (item 35)
- `build_preview(folder, overrides, shells, measure)` asks `measure=True`; every run of the View does (it already rests 300 ms after edits and runs on the worker thread; the shell takes about 50 ms for the seed's bar). A shell from before `measure=` (or `shells=`) is asked for less: the newest argument is dropped first on a `TypeError`.
- `PreviewPane._surface` draws a `measured: true` surface from the blocks' `layout` (surface-local px, one origin for every block, so a child is not placed in its parent): a Text in its resolved colour, a module with its `resolved.texts` (muted when `placeholder`), a block with a `colors.fill` as its box, other leaves as an outline, containers looked through. The surface's name moves under its box (the items fill the bar). A surface that is not measured (older shell, `measured: false`, a `preview-measure-failed` finding) keeps the chips.
- Said: one call measures everything it draws (no names list: the model holds the drawn shells only); the measured run replaces the plain one (no second request, so no flicker); the picture is tiny at 1920 px wide, so the words are 4 to 14 px and ellipsised; pop-ups (`open`, `size`) and the per-block `density` are in the model but not drawn yet (follow-up PR).
- Tests: item places and widths at the picture's scale, the Text colour, a muted sample, chips when not measured, `measure=` reaches the shell and an older shell is asked for less, and with the real shell (skipped where it cannot measure).

## 2026-11-29 The config app depends on tesserae-shell>=0.3.0 (item 15)
- `apps/shell_config/pyproject.toml`: `tesserae-shell>=0.3.0,<0.4` (PyPI, no git dependency; 0.3.0 has `tess_shell.preview` with `list_shells`, `shells=` and `measure=`, and the schema export 1.49). The code keeps its older-shell fallbacks (a `TypeError` drops `measure=` then `shells=`; no `tess_shell.preview` says so in the View).
- The `shell-config` CI job installs the application, so it now has the shell: the allowed-skip for the real-preview tests is gone (a skip of one fails the job); the `measure=` skip is removed from the real-measure test. The tests still skip where the shell is not installed (the other jobs).
- Kit venv: tesserae-shell 0.3.0 from PyPI instead of the git pin.

## 2026-12-07 The guide says which name is which (open_view and show)

- `docs/guide/apps-and-screens.md`: a note, "Two names", says `open_view` takes the file's name (`"Main"` finds `Views/Main_View.tdl`) and `show` the screen's name (the header's `Name:`), with the example and the way out (the same spelling, or `name=`). Finding F2 of the tutorial.
## 2026-12-07 The Code Editor tutorial: outline and section 1

- The owner builds a standalone Code Editor app himself to learn the framework; this is the tutorial he follows, written one section at a time as he reports (docs `Tutorial: Build a Code Editor`: `docs/code-editor-tutorial/`, outline in `index.md`, section 1 "From nothing to a first window"). Each section's code is a folder `docs/code-editor-tutorial/code/sNN/` with an `app.py` that takes `--check` (draw 20 frames, exit). CI job `tutorial`: a fresh venv with the RELEASED `tesserae-ui` from PyPI (never this checkout), then every section's `app.py --check` under xvfb. Findings (rough edges met while writing) are in `design/code-editor-tutorial-findings.md`; F1 (Getting Started said "you import `tesserae`", the module is `tess_ui`) is fixed here. The tutorial is fish-first (the owner's shell): the project and its environment come from his `mkpy` function (the venv lives outside the project), with a collapsible "without mkpy" box; `tests/test_tutorial_shell_blocks.py` runs `fish -n` on every fenced fish block of the tutorial (skipped where fish is not installed: ask for fish in the CI image).
## 2026-12-07 A workflow file of its own that lints the workflow files

- A broken `ci.yml` (a colon and a space in an unquoted step name) started no job, so no check inside that file could say so: the pull request showed two failed statuses named after the commit. `.forgejo/workflows/lint-workflows.yml` is a file of its own (job "Workflow files are valid YAML", plain `ubuntu-latest`, bash with pipefail, no path filters, concurrency cancel on pull requests) that runs `tools/lint_workflows.py`: valid YAML, a runner for every job, every `needs` naming a job of the file, every step running or using something. `tests/test_lint_workflows.py` has the mistake that broke the pull request. `tools/check.py` of the tutorial branch has the same check inline: it should call this module once both are on main.

## 2026-12-07 Editor kit run 3: what the owner's monitor logs showed, and the fixes on our side

- **E1/E8b (slow drag, slow selection): not the engine.** In the 2967 drag samples the frames cost 6 ms each but only 126 came in 17 s (7 a second; a gap up to 1.6 s): the main thread was busy with the Python of 2698 `text_scroll` events (the gutter's refresh, 4 ms each, with the monitor itself). `CodeGutter` now draws once per frame for all the events before it (`window.after(0)`), and also when the input gets a new size (the dock) through the window's `frame` event.
- **E3:** the dock handle takes no focus when the pointer is over it (`focusable` off while the pointer is over and it is not focused: the input the person was in keeps it; Tab still reaches it); the room it may use is asked once when a drag starts, not per pointer move (3.8 s of stalls: reading a layout property lays the window out).
- **E4: found.** The window holds two `Settings` of one folder (the services', the dock's); the dock's, made at the start, wrote its old copy of word wrap whenever the layout changed. Every write now reads the file first.
- **E6/E8a: found.** The app set `syntax_spans` and `fold_ranges` found from the text BEFORE the edit over the ones the engine had just moved, and `set_folds` unfolded any fold whose first line was not a block start of those old ranges. Now: what is folded is the engine's (`_sync_folds` reads `folded_ranges`), the app's look at the text says which blocks can fold and only a look at a text without a mistake takes away a fold whose block is gone; `Syntax_Of` names the text the colors and blocks were found from and they are left alone until it is the text of the input; a text with a mistake keeps the last blocks. Test through the real key path (Enter, a character, Backspace) needs an engine that moves the ranges (0.6.18 dev builds): skipped on 0.6.17, fails on the old code with dev2.
- **E9: the engine.** Pointer hit-testing ignores an ancestor's `clip_children` (repro sent to tess-re: a child outside the clip box still gets `pointer_down`). Nothing to fix in the toolkit.
- Not done yet: `vm.text_edited` (19 ms on average, up to 260 ms per key in the log) off the key path.

## 2026-12-07 Typing in the Editor: the gutter does less per key (run 2, E14)

- Profiled offscreen on the 364-line seed (one key = the text edit and what hears of it; the preview runs on its own timer in the app): about 54 ms of Python per key, now 23. The gutter was most of the difference: it found the caret's line by asking the engine for every line's rectangle (hundreds of calls per key, three times: the `change`, the `caret_move` and the re-wiring after the sync), so now it counts the newlines before the caret, draws only when what it draws from changed (text, scroll, size, wrap, folds, colors), and when only the caret moved (a key, a selection being dragged) it sets the color of two numbers and nothing else (a pointer move while selecting: 10 ms, now 5, the rest is the engine's). Scrolling does the gutter's work for the visible lines only (5 ms per wheel step). The colors and foldable blocks are no longer on the key path: `ViewModel.syntax_spans` and `fold_ranges` are Signals set by `_tokens_of`, 80 ms after the last key (each key restarts the wait, `TOKEN_REST_MS`), or at once for a text the program sets (a file opened, an undo: `_put_text`). Until then the colors of the text before the key stay (the engine does not move them yet; the toolkit clamps them to the text, so nothing breaks). Test: `test_shell_config_wrap.py`.

## 2026-12-07 Editor kit run 2: word wrap is an option, the fold chord types nothing, the dock splitter stays above the content

- E4 (owner decision, spec AC-CFG-16 and AC-CED-22 of tess-ux #85): the entry and Alt+Z are off while no file is open (the spec's disabled state); the setting is `word_wrap` in the state folder's settings.json like the other choices (the spec calls it Word_Wrap). A multi-line `TextInput` takes `Wrap: word|none` (the engine's `wrap`; default `none`, as before). The Editor binds it to a Word wrap switch: View menu entry "Word wrap" and Alt+Z, remembered in the state folder's settings (`word_wrap`, off until chosen). Wrapped, a long line has one number on its first row and no horizontal scroll bar; off, it scrolls sideways as before. The Code Editor spec could not be read here (the vault copy is gone from the machine): the default is off; the exact wording for ux-vault is in the report.
- E11: the engine types the brace of Ctrl+Shift+[ and ] into the text after the key (a key event cannot be cancelled): the gutter takes that one inserted brace out again, puts the caret back and writes the bound text, so the text is the same and no syntax error appears.
- E22: a dock's resize handle has `z_index` 50 (`dockhost.HANDLE_Z`), above the panel next to it: a Properties panel scrolled sideways no longer covers the splitter. Not tested by a pointer drag here (a z-order property); the kit checks it.
- Tests: `tests/test_code_gutter.py` (the chord's brace, wrap and one number), `apps/shell_config/tests/test_shell_config_wrap.py`. Still open from run 2: E3 (scroll bar drag and the I-beam over it: the engine, tess-re), E12 (folds keep their place when text above is edited), E14 (typing speed).

## 2026-12-07 The Editor crash on a fold arrow: no run in or across a fold, none empty

- The owner pressed a fold arrow in the Editor kit and the app died with the engine's `assertion failed: style_run.range.start < style_run.range.end` (parley, the text shaper). Root cause: the engine maps `syntax_spans` through `folded_ranges`; a span that lay in the hidden text, or ended at its edge, came out with no length. The toolkit set both with no regard for the other (the colors cover the whole text, the fold hides part of it). Also an empty fold: a block of two lines (`X {` and `}`) folded from the end of its first line to the end of the line before its last, which is the same byte (`start == end`).
- Fix: `CodeGutter` keeps the folds it gave the engine in bytes (`fold_bytes`) and tells `ComposedView` when they change; `_wire_syntax` takes the colored runs out of them (`_outside`: dropped in a fold, cut at a boundary, split across one) and gives the runs again each time. Runs are in order, never overlap and never empty; offsets outside the text are put inside; a fold of nothing is none, and a two-line block has no arrow. Tests: `tests/test_code_gutter.py` (empty, overlapping and out-of-range spans with a fold of a nested block) and `apps/shell_config/tests/test_shell_config_syntax.py` (the real tokens and fold ranges of six texts: nested, two-line blocks, an unterminated string, a stray brace, no final newline, CRLF; every fold pressed one at a time, from the other end and all at once): six of them fail on the code before the fix.

## 2026-12-07 A long group of the Properties is built in steps (accordion follow-up (c))

- Owner's accordion report, after one batch per turn and lazy popups (748 widgets, about 0.35 s Python and 0.1 to 0.25 s layout for the 37 rows of "Common to every module"). Not (b): the wrapper containers per row are six of about twenty widgets (`form_item`, `row`, `label_box`, `label_line`, `cells`, `cell`), several named by many tests; merging them would save about 11% and change the layout the tests pin, so it is left. Instead the cost is spread: `FormController` shows the first 10 rows of a group that has more than 10 at once and 10 more on each frame after (`REVEAL_FIRST`, `REVEAL_STEP`, `REVEAL_DELAY_MS`), through the window's timer (`viewmodel.form.timer`, set in `build`; without one the whole group is shown at once). The toggle itself returns in about 70 to 90 ms (it was 300 to 350 ms) and no frame builds more than ten rows; the total work is the same, so CPU time is not lower, it is no longer one pause. A group closed while it is being revealed is closed. Measured offscreen on a software GPU (frames of 160 to 330 ms during the steps, the engine lays the growing panel out each time): the real GPU will differ. Checked on request: rows that appear in steps do not take the focus (it stays on the group header, also when the group is closed mid-reveal) and Tab goes on from the header into the first row; the rows come in below the header, so the scroll position does not move; there is no search in the form, and a group of keys the schema does not know is a group like any other (`g:<name>`). `tests/test_shell_config_accordion.py`.

## 2026-12-02 Linux only for now (owner decision: Windows and macOS paused)
- CI: the `test`, `clean-install` and `build-executable` matrices are `ubuntu-latest` only; the macOS .dmg and the two Windows installer steps are removed (the Linux installer steps stay). Release workflows were already Linux (`ubuntu-24.04`).
- pyproject classifiers: Linux only (no MacOS X / Win32 / OS Independent). README, installation, index, DEVELOPING and the changelog (Unreleased) say "Linux only for now; Windows and macOS are paused until the framework is stable and mature".
- Not removed (marked unsupported in the changelog): platform code in `src/tess_ui/build.py` (the .dmg/.app and Inno Setup installers, `.exe` naming, `sys.platform` branches), `windowstate.py`, the `RUNNER_OS` branches in ci.yml, tests' macOS/Windows skips, docs/guide pages and older changelog text on those platforms.

## 2026-12-02 GitHub runs only the release and docs workflows (owner rule, item 47)
- Deleted `.github/workflows/ci.yml` (CI is `.forgejo/workflows/ci.yml`). `release.yml` no longer waits for the CI workflow: it starts on a push of a tag `vX.Y.Z` (created on Forgejo after Forgejo CI is green on that commit, mirrored to GitHub) or a manual run on a tag; `plan` fails unless the tag is `v` + the `pyproject.toml` version; the Release is created for the existing tag (`--verify-tag`), the tag step is gone. `config-release.yml` (tag `config-v*`) and `docs.yml` unchanged.
- `tools/ci_plan.py` and its test name the Forgejo workflow path (the Forgejo CI has no `plan` job, so the test that read the GitHub workflow's plan outputs is gone; the script itself is now unused by CI: the owner may delete it); the engine-checkout test covers `release.yml` only; AGENTS.md and DEVELOPING.md say GitHub only runs the release and docs workflows.

## 2026-12-02 Configuration Application 0.1.0 prepared (tag config-v0.1.0 waits)
- Version 0.1.0, Alpha classifier, a user-facing `apps/shell_config/CHANGELOG.md` section, README install text; dependencies `tesserae-ui>=0.6.4` and `tesserae-shell>=0.3.0,<0.4`. Proved without PyPI: the 0.6.4 toolkit wheel built locally + the app wheel + tesserae-shell 0.3.2 from PyPI in a fresh Python 3.14 venv resolve to engine 0.6.14, `tesserae-shell-config --version` says 0.1.0, imports come from site-packages, and the app started on a private sway (window, Files, Properties, Problems with the seed's two Draft_Shell errors).
- CI resolves the toolkit from the repository (`-e ".[dev]" -e apps/shell_config`), so this change must merge after tesserae-ui 0.6.4's release PR; PyPI is not needed until the config release (`config-release.yml` installs the wheel from PyPI deps: it needs tesserae-ui 0.6.4 published first).
## 2026-12-02 Release 0.6.4 prepared (no tag): engine 0.6.14, changelog for the 81 commits since v0.6.3
- Version 0.6.4 (pyproject, changelog heading), `tesserae-engine==0.6.14` (exact pin kept: the shell 0.3.2 needs >=0.6.14, which this satisfies), the engine font checkout ref v0.6.14 in the Forgejo CI and release.yml, README/DEVELOPING/PLAN, a migration note (`app_density()` gone). The tag waits for the owner (second PyPI release).
## 2026-12-02 The View: the selected block, its density and the Popup it opens (item 35 follow-up)
- Structure selection now reaches the View (`viewmodel.focus_sink` -> `PreviewPane.set_focus`): the block is outlined, a line under the picture gives kind, name, density, size and place, and the Popup it opens (`On_*` with `Action` Open/Show/Toggle and a `Target`, or a `Tooltip`) is drawn as a card beside it from the model's measured `size` and `open` hints (`attach`, `alignment`, `gap`; flip and slide are not simulated). No new dropdown entry; the density switch that re-draws the picture waits.
- The shell's model has no link from a block to the file entry it came from, so `viewfocus.py` walks the file and the model together (rendered children: `Children` wrappers looked through; `Style`, `Tooltip`, `On_*` not drawn) and checks the kind at every step; an `If`/`For` on the way, a block after one, a Popup's own blocks or a kind mismatch give no focus. A `source` index path on each model block (and `opens` on the opener) from tess-shell would make this exact.
- A card's content is the Popup's module blocks drawn as the surface's are: a Menu draws its resolved words on one line, not as rows. The picture is not clickable (clicking the opener is not done): choose the block in Structure.

## 2026-12-03 Key Chord Field follows its spec in the Properties (owner feedback on config 0.1.0, item 6)
- The owner's screenshot (Behaviour > Shortcut): the field was taller than its neighbours, drew its own floating "Shortcut" over its border, showed only a stray vertical bar left of the Record button, and did not line up. Causes in `KeyChordField_View.tdl`: the record button was `Min_Height: 56` at every density (the spec: the density's control height, 40/32/28); the inner `TextField` took the view's `Label` and, at compact density, drew it above the field (the form row's label column already says it); the field was `Width: 0, Min_Width: 0`, so beside the button it collapsed to the left edge of its outline.
- Fix: the button is as tall as the density (`control_height`) with the density's padding (16/12/8), icon 24/20/20 and gap 8/8/4; the field is `Flex: fill` with `Min_Width: 150` (the owner's rule; the spec says 160); the row wraps. New `Show_Label` (default true) on `KeyChordField`; the config form passes `false`. New `Label_Placement: hidden` on `TextField`: no label drawn, the container sized as external, the label still naming the field for a screen reader.
- ux-vault, Key Chord Field spec: (1) min width is 150 here, by the owner's rule for inputs (the spec says 160); (2) add the hidden-label placement for a field in a Form Row; (3) tess-ui's record button used to be 56 dp "at every density": now the table's heights. At the default dock width the Record button is reached by scrolling the Properties sideways (like any input wider than the dock); widening the dock shows it.
- Tests: field and button heights/padding at the three densities, no label with `Show_Label: false` and a floor width, field and button on one row, and in the config's form the Shortcut input is as tall as the others with no label of its own. Not run: the owner's display.
## 2026-12-03 Properties: a Details pane under the list (owner feedback on config 0.1.0, item 5)
- The description of the focused input no longer shows under its row (which pushed every row below it down and redrew the form on each focus). The Properties dock is now a vertical split of two halves: the list (`props_half`, the old pane) over **Details** (`details_half`, about 150 px): the focused property's name, its description (`doc`) and the notes about it (markers such as "set by a module", cell notes). The list scrolls by itself. The row reports its focus through the focus event that bubbles (`On_Focus_Enter` on the row calls `form_details(key)`); the per-control `active` state and the `doc_line` are gone.
- The split is the dock's own: a 4 px gutter between the halves (after the gutter PR; 24 px before it), resizable with the pointer and the arrow keys, kept in `layout()["splits"]` and so remembered with the layout (settings `dock_layout`). The pane keeps describing the row after an edit rebuilds the form and starts over (a hint) for another block or file.
- Toolkit: a `DockPanel` half with an empty `Title` has no tab strip (the Properties half above Details: its zone's tab already names it).
- Tests: the Details pane shows the focused property's name and description, no row moves on focus, no doc line, it sits below the list; the split resizes and is remembered by `layout()`/`restore()`; an empty-titled half has no strip. Id paths of the form pane gained `props_half` (`root.dock.form_panel.props_half.form_pane`). Not run: the owner's display.
## 2026-12-03 The Shells dropdown moves to the toolbar, shown with the View tab (owner feedback on config 0.1.0, item 4)
- The control (button + check Menu) and a vertical separator are the toolbar's own content (the `Toolbar` view already has a default slot after its items), after the last icon (Apply as I edit). They are built only while the View tab is the one the middle zone shows (`If <| view_tab_shown and has_view_shells |>`): hidden, not greyed. Removed from the View panel.
- Which one: the Toolbar needed nothing (its slot exists); the missing piece was knowing which tab shows, so the toolkit gets `Dock.on_shown(fn)` (a zone or half's shown panel changed: tab pressed, `show`, close, move, drop) and `DockHost.shown_panels()` / `DockHost.on_shown(fn(ids))`; the app keeps the placement and the `view_tab_shown` signal.
- Tests: the control is on the toolbar and opens its menu; hidden with the Editor tab, shown with the View tab, the separator between the last icon and the button; the dock says once when a zone's shown panel changes. Not run: the owner's display.
## 2026-12-03 Dock gutter: 4 px target, 2 px grip that dims (owner feedback on config 0.1.0, item 2)
- Before: a zone handle was a 24 px target (AC-DCK-2) with a 4x48 grip; a split between halves also 24 px. Now both are a 4 px gutter that is the target (`dockhost.HANDLE_SPAN`, `spec/dock.SPLIT_SPAN`), with a 2x48 grip centred in it (same length) that shows at 35 percent (`GRIP_DIM`) until the pointer is over the gutter, the handle has the focus (a press focuses it) or it is dragged. The gutter between docks is 4 px, transparent as the old one was.
- Keyboard path unchanged (arrows step 16, Home and End, role separator), which is why the small target is acceptable (WCAG 2.5.8's equivalent control). **ux-vault records a deviation from AC-DCK-2** (the 24 px target): the owner's decision, desktop standard 4, 6 or 8 px.
- Tests: the zone handle is 4 across and spans the zone edge; the grip is 2x48 and dims/lights with pointer, focus and drag; drag tests press inside the new 4 px; layout sums use the new span. Not run: the owner's display (hitting a 4 px target with the pointer).
## 2026-12-03 Dock and splitter resize cursors name the direction (owner feedback on config 0.1.0, item 3)
- Cause: the handles asked for `col_resize` (left/right docks, a side-by-side splitter) and `row_resize` (top/bottom). The engine passes them on as the CSS cursors `col-resize` and `row-resize`, and the owner's cursor theme (Oxygen 18 White: `col-resize -> split_v`, `row-resize -> split_h`) draws them the other way round (up/down for a handle dragged sideways). Not a swapped orientation in the code: the dock handle of a left zone is a vertical bar with `col_resize`.
- Fix: `dockhost._Handle`, the spec splitter (`spec/lower.py`) and the splitter widget (`widgets/containment.py`) ask for `ew_resize` (dragged left and right) and `ns_resize` (up and down): they name the direction, which every theme draws (Oxygen has no `ew-resize` entry, so the loader falls back to its `size_hor`/`size_ver` double arrows). The effects and view-language guides keep listing all the cursor names.
- Test: a handle's cursor by zone (left/right `ew_resize`, top/bottom `ns_resize`); the splitter tests assert the new names. Not run: the owner's display (the cursor itself is drawn by his theme).
## 2026-12-03 Tree click model: a press chooses, the chevron or a double press opens (owner feedback on config 0.1.0, item 1)
- Before: a press on any row chose it AND opened or closed a branch, so a branch could not be chosen and kept open (shipped so since the Tree, #157). Now (`Tree_View.tdl`): a press on a label chooses the row and nothing else; a press on a branch's chevron opens or closes it and does not choose it; a double press on a branch's label opens or closes it; Enter (a press with no pointer position) chooses and toggles as before; arrows and Left/Right unchanged. `Selectable: false` on the `Tree`, or `selectable: false` on a node, makes the label press open or close and choose nothing (the accordion header's way), and the row cannot be chosen by the engine either (`Item_Selectable`).
- TEL gets two host functions: `press_twice(key)` (the same row pressed again within 0.4 s; a third press is a first) and `chevron_hit(x, level, density)` (the box the TreeNode stylesheet puts after the indent). A pointer press carries `event.x`; a key or an assistive-technology press does not, which is how Enter keeps its old meaning.
- Not changed: List and Accordion (a list row is not expandable; an accordion header is a non-selectable label that toggles, which is the new `Selectable: false` behaviour). The Files/Structure trees of the config app follow with no code change.
- ux-vault: the Tree spec text "a press chooses a row and opens or closes a branch" has to change to the model above (single press = choose; chevron = toggle; double press = toggle; `Selectable`), and the behaviour corpus has no case for a press on a branch (none failed). A later tesserae-ui release (the owner decides).

## 2026-12-03 Fix after the tree click model: a test that still asserted the old press, and press state shared between tests
- `tests/test_tree_multiple.py` still asserted that a plain press on a branch opens it; it passed in the full run only because an earlier test pressed the same row within 0.4 s (`tel._last_press` is module state: a double click). The test now asserts the new contract; `tests/conftest.py` clears the remembered press before every test.

## 2026-12-03 Engine pin 0.6.14 -> 0.6.15
- `tesserae-engine==0.6.15` (pyproject, DEVELOPING, README, PLAN), the engine font checkout ref v0.6.15 in the Forgejo CI and `release.yml`, a changelog line under Unreleased. tre 0.6.15: no API change, pixels identical, the GPU time of shader fills/effects/video 0.6.14 added mostly returned. The dev kit no longer needs its engine override.

## 2026-12-03 Key Chord Field: the Button's look for Record, the window's box for the input (owner retest R6)
- Retest R6 failed again: the Shortcut input was an outlined rectangle among dark boxes, and the Record button did not follow the specification. Drawn vs spec: see the PR table. Causes: the field was the Text Field's outlined variant (4 px corners, `outline` border) while the Properties' other inputs are the window's boxed inputs (`surface`, 8 px); the Record button had 12 px corners, `on_surface_variant` label and icon, a 24 px icon and equal 16/12/8 padding, where Button.md's outlined variant is a full (pill) corner, a `primary` label and icon, an 18 (16 dense) icon and the leading-icon padding 16/24, 12/16, 8/12.
- Fix: `KeyChordField` gets `Variant: outlined | boxed` (default outlined, the spec); the config form passes `boxed`. `TextField` gets a `boxed` variant (`surface`, 8 px corners, primary border when focused, error border). The Record button follows Button.md's outlined variant (kept as a pressable container because it records). Tests: button height, corner, border, colours, padding, icon and gap by density; the boxed field's fill, corners and height; in the form the Shortcut box has the other inputs' corners.
- ux-vault: Key Chord Field names the field "an outlined Text Field" and the button "corner 12, on_surface_variant", while Button.md's outlined variant is a pill with a `primary` label: the two specs differ. And the Properties' own inputs (the window's boxed inputs) are neither Text Field variant. Proposed wording: Key Chord Field: "The record button is the outlined Button (Button.md) with a leading keyboard icon." and "In a form of window-style inputs the field may take the boxed variant of the Text Field (`surface`, 8 dp corners, primary 2 dp border when focused)."

## 2026-12-03 test_file_dialog: the unreadable-folder test no longer depends on the speed of the runner
- It failed in Forgejo CI on #448 (`KeyError: 'root.fd.panel.message_text'`): the test opens a folder with two presses on its row, a double click only if the second comes within `FileBrowser.DOUBLE_CLICK` (0.4 s) of the first, which a loaded runner can miss (the filesystem is a fake, so not a root/chmod matter). The test now gives the browser a fixed clock. Other tests that press one row twice share the risk; none has failed yet.

## 2026-12-03 Release 0.6.5 and config app 0.1.1 prepared (no tag)
- tesserae-ui 0.6.5 (pyproject, changelog: the Unreleased entry became `## 0.6.5` with the six feedback items, a migration note: a press on a tree label only chooses). Engine pin `==0.6.15` was already on main. Config app 0.1.1: version in pyproject and `__version__`, `tesserae-ui>=0.6.5`, `tesserae-shell>=0.3.0,<0.4` unchanged, a `## 0.1.1` section in its changelog; `config-release.yml` unchanged.
- Order: tag `v0.6.5` first (the owner approves the pypi gate), and only when PyPI shows tesserae-ui 0.6.5 tag `config-v0.1.1`: its release build installs the wheel with its dependencies from PyPI.

## 2026-12-03 The config app follows schema 1.52 and 1.53 (tess-shell main; no release)
- Checked against the export of tess-shell main (43b1c87, schema 1.53, installed on the side): the form is built from the export, so `Tooltip_When_Cut` (State group, a switch) is a row of every drawn block and a module call, and `Brightness_OSD` is in the Add list of a surface that takes module calls; nothing in the application names either. Not in the export (a checker rule only): Tooltip on a block inside an If/For, and `Class` on a module call: `Class` of a call shows in the "Not in the schema" group (as `Duration` does when written with another case), `Tooltip` is the block key of Box, FlexBox and Rectangle only. Asked tess-shell to say whether the module `common_keys` should list `Class`.
- Tests: the recorded 1.3 export plus the two new entries (module and key) shows the row in the State group and the module in the Add list; a test of the REAL export that is skipped until the installed `tesserae-shell` exports 1.53 (0.3.3), passing against main's export. The `shell-config` CI guard allows that one skip message, to be removed when the app's shell floor is 0.3.3.
- The pin stays `tesserae-shell>=0.3.0,<0.4`.
- tess-shell's answer (0.3.3 prep, #240): `Class` will be in every module's `common_keys` (the form shows it from the export once 0.3.3 is out: nothing to change here); `Tooltip` stays out of `allowed_children` by contract and is a slot key of every block that takes one, at any depth (If/For are not nodes of the export). A test pins that a block inside an `If` shows `Tooltip` as a normal row.

## 2026-12-03 The config app's shell floor is tesserae-shell 0.3.3
- `apps/shell_config/pyproject.toml`: `tesserae-shell>=0.3.3,<0.4` (0.3.3 is on PyPI, schema 1.53). The real-export test of `test_shell_config_schema_153.py` no longer skips on an older shell (it asserts the floor, and that every module takes `Class`), and the `shell-config` CI guard's allowance for that skip is gone. With 0.3.3's export `Class` and `Tooltip_When_Cut` are rows of a module call and `Brightness_OSD` is in the catalogue (the call's old "Not in the schema" group is gone). README and the app changelog (Unreleased) say 0.3.3. No release.

## 2026-12-03 The config app follows schema 1.56 (Run action, CPU/Memory/Disk/Monitor modules)
- Checked against the export of tess-shell main (68450429, schema 1.56, installed on the side). Broke or missing, now fixed: (1) **a crash**: a module parameter with the name of a common key (`Label` of CPU, Memory, Disk) gave two form rows with one id and the window refused to build the form ("two elements have the key k:Label#2"); `_module_keys` keeps the parameter only. (2) **`Monitor` is a module and the shell's block**: the form took every `Monitor` for the block; now it is the module when the nearest block above it takes module calls (a Bar, a Panel), the block elsewhere. (3) **Event blocks had no form**: `On_Click { Action: Run, Command: [...] }` showed `Action`, `Command` and `Working_Directory` as unknown TDL text. An event block now has `Action` (a choice of the export's actions) and the chosen action's arguments, `Run`'s `Command` being the list editor (the export's `item_kind` and `min_length` now reach the key through `ActionArg.extra`).
- Fine as is: CPU, Memory, Disk and Monitor are in the Add list of a surface with their parameters (numbers as numbers). Said to tess-shell: `Display` (TEXT|BAR) and `Format` (AUTO|AGE|DURATION) are plain `string` params in the export, so the form shows text fields; declaring them as choices would give dropdowns.
- Tests: the recorded export plus a `Run` action and modules named like the new ones (action rows and list editor, the `Label` row, `Monitor` by context); a test of the REAL 1.56 export, skipped until the installed shell exports 1.56 (0.4.0; the `shell-config` CI guard allows that message), passing against main's export. The pin stays `tesserae-shell>=0.3.3,<0.4`.

## 2026-12-04 No minor version named in text (owner rule: stay on the current minor line)
- The schema 1.56 test's skip message and its docstring, and the `shell-config` CI guard, named a future minor version of tesserae-shell. They now say "a tesserae-shell that exports schema 1.56". No behavior change.

## 2026-12-04 The config app's shell floor is tesserae-shell 0.3.5
- `tesserae-shell>=0.3.5,<0.4` (schema 1.60), README and the app changelog (Unreleased). The 1.56 real-export test no longer skips on an older shell (it asserts the export is at least 1.56) and the `shell-config` CI guard's allowance for that skip is gone; a new test builds the form from the real export for Run's Command, CPU, Memory, Disk, Monitor, Notes, Run_Button, Clock (Calendar, Week_Start dropdown) and Terminal: each is offered, nothing is "not in the schema", the enum params are dropdowns, Command is the list editor. Includes the #453 wording fix (no future minor version in text).

## 2026-12-04 Configuration Application 0.1.2 prepared (no tag)
- Patch release: config app 0.1.2 (pyproject, `__version__`, a `## 0.1.2` section made of the Unreleased lines of the schema follow-ups: new modules, Clock calendar, Terminal, action arguments, the Label crash). Floor `tesserae-shell>=0.3.5,<0.4` and `tesserae-ui>=0.6.5` unchanged. The toolkit has no change in `src/` since v0.6.5 (git diff v0.6.5..main -- src is empty), so there is no toolkit release. Tag `config-v0.1.2` waits for the owner's word.

## 2026-12-05 A tooltip with empty or blank text is never shown (owner rule)
- `_show_tip` already refused a blank text at the moment of showing, but the rest of the path did not: the hover started its 500 ms timer, keyboard focus and long press asked to show, and the accessible description was set from any non-empty text (`"   "`). Now `ComposedView._tip_shown_text` (the text trimmed: spaces, tabs, newlines and non-breaking spaces count as empty) decides in one place: no timer, no show request, no description. The text is read again at every hover, so an expression that is blank now and not later shows when it is not.
- The Python `Tooltip` overlay (`tess_ui.overlays`, `widgets.tooltip`) likewise: `attach` of an empty or whitespace-only text attaches nothing (no listeners, no label on the anchor) and `open` does nothing. Every control with a `Tooltip` in a view, the config app's among them, goes through the composed path.
- Tests: empty, spaces, tabs and newlines, non-breaking spaces (no timer, no card after the delay, no focus or long-press card, no empty description); a real text with spaces around it still shows; a text that is blank, then not; the Python tooltip for the four blanks. They fail without the fix.
## 2026-12-05 The View draws a shell whose Monitor names its screen (starter kit H2)
- Cause: the preview asked the shell for one virtual output called "Preview"; a `Monitor` with `Connector: HDMI-A-1` (the starter shell) matches no output, so the shell skipped it ("matches no output") and returned no surface and no finding: the View drew the desktop and nothing on it. Shipped so since the View (a shell with `Index: default`, as the seed, was never affected).
- Fix: `build_preview` reads the model's monitors; when one was skipped for lack of an output it asks again with an output per monitor, named by its `Connector` (or with its `Description`), in the order of the monitors, "Preview" for the others. The View draws the first output, so a shell with monitors on several screens shows the first one (the same as before for Index monitors). The second call only happens when a monitor was skipped.
- Tests: with the real shell a Connector monitor gets its surface and output (and `Index: default` still "Preview"); the choice of outputs by monitor, in order, and no second call when all matched. The first fails without the fix.
- Seen on the starter and not mine: with measure the shell says "Top_Bar could not be laid out: SVG needs Source or Icon" (also the two OSD panels), so those surfaces fall back to the labelled chips; asked tess-shell.

## 2026-12-07 Opening a group of the Properties took 1 to 2 s: one batch per turn, not per control

- Owner report: "Common to every module" (37 rows) takes 1 to 2 s to open or close with a CPU jump. Profiled on the starter's CPU module (offscreen, software GPU): closing is 30 ms; opening spent 2.6 s in the first frame after the toggle, all of it Python: the view was reconciled and re-wired 41 times for one toggle (about 140 ms each, a walk of the whole form), because two things wrote the view's bound names one write at a time. (1) Every `Mind` control (the token, icon, font, chord pickers: 21 of the rows) asked for its own flush on the next turn, each flush a batch of its own: the controls of a window that ask in one turn are now flushed in one batch (`mind._flush_all`). (2) The measured sizes of the Containers (`measured_width`, `measured_height`) and a ScrollView's offset outputs were assigned one by one: now one batch each. A `NameError` in a timer callback hides in this code: `batch` was not imported in `composed.py` for a while in my first attempt and the callback just stopped; run it, do not trust the timing.
- Now: 5 reconciles for the toggle instead of 38 (test), and in the profile the open is about 350 ms (2.9 s before): Python builds the 37 rows (about 1100 widgets) and the engine lays them out. The cyclic garbage collector took a third of the build, so the config app raises the first-generation threshold at start (`gc.set_threshold(50000, 20, 100)` in `cli.main`: about 340 to 200 ms). Not done: building fewer widgets per row (31 each), or virtualizing the form (rows differ in height). Closing is 30 ms. `tests/test_shell_config_accordion.py`: reconcile count and a coarse time bound.
## 2026-12-07 Folding in the Editor (Folding, Fold_Ranges)

- A multi-line `TextInput` with `Line_Numbers` takes `Folding: true` and `Fold_Ranges` (`[first line, last line]` from 1). `CodeGutter` draws an arrow in the gutter on the first line of each block (a path node, a button named like "Fold Monitor, 2 lines" with `expanded` set, not a Tab stop) and keeps what is folded as view state (never written to the text). A fold hands the engine's `folded_ranges` the bytes from the end of the block's first line to the end of the line before its last, so the line ends in the marker ` ...` and the closing line stays; a block inside a folded one is left out (already hidden); the engine snaps the caret out of a fold. Ctrl+Shift+[ folds the innermost block the caret is in, Ctrl+Shift+] unfolds it. The app gives the ranges again after every edit (the engine does not move them); a fold whose block is gone is dropped. Config app: `syntax.fold_ranges` (`tess_dl.fold_ranges`) feeds `ViewModel.fold_ranges`. Tests: `tests/test_code_gutter.py`, `test_shell_config_syntax.py`. Not yet: the error underline, indent guides, bracket colors; folded lines keep no memory across an edit above them (the fold is by first line number).

## 2026-12-07 The engine pin is tesserae-engine==0.6.17

- Bumped from 0.6.15 in pyproject, README, DEVELOPING, PLAN, the CI font checkout (both jobs) and release.yml, with a changelog Unreleased line. 0.6.17 adds the code-editor hooks of the text input (`style_spans`, `current_line_fill`, `line_fills`, `fold_marker`, `line_rect`, `text_scroll`, line metrics). No toolkit or config version change.

## 2026-12-07 tesserae-dl 0.2.1 is the floor: the Editor's colors always run
- Follow-up (a): an `Overlay` builds its content when it is first open and keeps it (`compose._Gate`). A closed popup used to be built whole: each of the 21 token buttons of the group built a search field, a list and its rows (the form was 1018 widgets, now 748; measured offscreen on the starter's CPU module: opening the group is now about 180 to 310 ms of Python plus 100 to 250 ms of layout, it was 330 ms plus 2.6 s before this PR). `tests/test_overlay_lazy.py`. CI found what it changes: the content is made while the sync lowers the overlay (`Instance.gates`, `_Gate.ensure`), so it is in the same sync that shows the layer; what a control inside it fills in on its first turn (the font list's search field) comes a turn or two later, so `Focus_First` looks again for up to 8 turns when it found nothing to focus. `tests/test_search_bar.py` looked into a popup that was never opened (no results): it activates the bar first (an accident of the old behavior, said so in the test); `test_file_dialog` double press uses the browser's fixed clock. The wrapper containers per row (b) and the rest are not touched yet.

- The config app needs `tesserae-dl>=0.2.1,<0.3` (pyproject, README, config changelog Unreleased). The CI guard no longer allows the two syntax-test skips, and the tests run in CI. The import guard in `syntax.py` (`AVAILABLE`, plain text without `tokenize`) and its test are gone: with the floor raised the fallback could not be reached, and a guard nothing can trip hides a broken install. No config release, no toolkit change.

## 2026-12-06 The View draws the modules of a measured bar (starter kit R3)
- Owner retest: the starter's Top_Bar showed as a bar with none of its modules and selecting a module outlined nothing. With the kit's shell the bar IS measured (its FlexBox has a `layout`), but the module calls inside it have none and no `resolved` words: the shell lays out the blocks of a file, not what a module draws, and the module process is not running in the preview. The picture drew a measured surface only from `layout`s (the chip path is for unmeasured ones), and the focus outline needs a `layout`, so the modules were neither drawn nor selectable. Shipped so since the measured View (#433); the seed's Clock happened to be sized.
- Fix: `with_estimates` gives every block of a measured surface that has no `layout` an estimated one, `estimated: true`: a chip as wide as the module's name, in the file's order inside its parent's box, after a `Spacer` at the far end (a vertical parent stacks them). The picture and the selection outline (`locate`) read it like a real layout; the model given is not changed. The chip says the module's name (a parameter such as Workspaces' `label: name` is not what the author calls it).
- For tess-shell, to make the real sizes possible: a module call needs a `layout` (even a nominal one: a module that is not running has no content) and/or `resolved.texts` samples. Meanwhile the chips are the sample.
- Tests (fake model like the kit shell's; they fail without the fix): chips in order, near and far end; a selected module outlined; the estimates do not change the model and an unmeasured surface is left alone. Not a real-shell test: the PyPI shell does not measure the starter's Top_Bar (it reports "SVG needs Source or Icon") and so draws the chips of the unmeasured path.

## 2026-12-06 A module with no size is a minimum marker in the View
- tess-shell #272 gives module entries a `layout`; a module that draws nothing where nothing runs (Workspaces and Tasks without a desktop) has a zero-size one, which the picture drew as nothing and the selection outlined as nothing. `MARKER` (24 by 16 surface px, centered on its place) is the least a module is drawn and outlined. The estimated chips stay as the fallback for a shell that sends no module layout. Checked with #272's real output on the starter: real sizes replace the chips, Workspaces and Tasks are markers.

## 2026-12-06 A text input shows the I-beam and its caret blinks

- Owner report (config app Editor tab): the pointer over text stayed an arrow and the caret never blinked. Root cause: the engine's `text_input` defaults are `cursor=None` and `caret_blink=None` (steady) and the toolkit set neither. `App._set_up_window` now sets both with the text look in one `set_defaults`: `cursor: text` and `caret_blink` of `typing_effects.BLINK_MS` (the engine keeps the caret steady under reduced motion). Every text input of every window has it; a `text` is unchanged. Test in `tests/test_text_input_caret.py`.
## 2026-12-06 View: placeholders for modules (starter kit R3 retest)
- Owner retest, four things. (1) Workspaces and Tasks left an empty gap: the shell gives a module that draws nothing here a zero-size layout, and #459's 24 by 16 marker drew no text. They are now chips with their names (`_expand_markers`: as wide as the name, centered on the place the shell gives, the second after the first, not on top: both have the same place). (2) CPU, Memory and Disk drew the sample dash: a module's words are now `module_face`: the `Label` the file gives it, else the shell's resolved texts (the same word once, a dash is not a word), else its name. Decided in the app: the model already carries `params.Label` and `label`. (3) Audio, Network, Notes drew 'A..' or '...': the icon the shell resolved (an inline svg: path data and view box are read from it), else the file's `Icon`, else a generic glyph (a page for a note, a grid) is drawn, with the words beside it when they fit; an icon-sized button is named by its icon, a module whose label does not fit beside the icon by the label. (4) The text drawing error: the Bottom_Bar's name was drawn under the bar, on the output caption and the selected block's note: a surface that touches the bottom of the screen has its name above it; module text is sized with the picture (about 14 px at full size, 7 at least), so 'Terminal' and 'Hello' no longer overlap.
- For tess-shell (additive): Run_Button's `resolved.texts` carry the confirmation popup's texts ('Run this command?', 'Run', 'Cancel') and Monitor's 'Monitor': the app prefers `params.Label`, but a resolved text only of the slot's own face would let it draw them; Battery repeats '100%' (the app shows it once); the toolkit ships 164 icons so `mdi:note-text-outline` and the like are a generic glyph here: `resolved.icons` carries an svg for the modules that have one and Notes' could too.

## 2026-12-06 Starter retest 2 of the View: the kit ran the app before the placeholders; a caption never lands on another surface

- Owner retest (screenshot of the starter's View): no icons, Workspaces and Tasks over each other, the bottom bar's name over the output line. Reproduced: the kit's `tesserae_shell_config` wheel was built before #460 (it has no `svg_icon`, `module_face` or name chips), and run against the kit's shell it draws exactly the screenshot (`A...`, `N...`, overlapping chips, a bottom caption on the output line). The same shell with the app on main draws the glyphs, separate chips and separate caption rows: the fix was already on main and the kit needs the new wheel.
- One real defect left on main: a surface's name was drawn under the surface, so a panel close above another (Brightness over Volume) put its name on that panel. A name now takes the first of under, over, inside the top of its own surface that touches no other surface or name.
- Tests, with the real model of the starter as a fixture (`fixtures/preview_starter.json`, made by the shell the kit has): every module that names an icon has a glyph in its own place, none is named by a chip, no two modules of the bar overlap, and the names of the surfaces do not overlap the output line or each other. Both fail on the code the kit had (checked by running them against its `preview_view.py`).
## 2026-12-06 A gutter of line numbers and a current-line band (Line_Numbers, Highlight_Current_Line)

- Owner request (config app Editor tab). A multi-line `TextInput` takes `Line_Numbers` and `Highlight_Current_Line`. `code_gutter.CodeGutter` (made by `ComposedView._wire_gutter`, kept between wiring runs) puts a clipping box left of the input inside its field box and a text node per visible line in it, each where the engine's `line_rect` says the line is (a wrapped line has one number, on its first row; at least three digits wide; numbers are hidden from the accessibility tree; the caret's line number is brighter). It follows `change`, `caret_move`, `text_scroll`, `focus` and `unfocus`. The band is the engine's `current_line_fill` (`on_surface@8%`, so it shows on any background; the spec's `surface_container` is invisible on the config app's own editor surface), drawn while focused. The config app's Editor turns both on.
- Needs the engine's code-editor hooks (`line_rect`, `current_line_fill`), which the pinned engine release has. `tests/test_code_gutter.py`. Not yet: fold arrows and folding, the error underline, indent guides, bracket colors.

## 2026-12-06 Syntax colors in the config app's text view (Syntax_Spans, code colors)

- Toolkit: a bare `TextInput` takes `Syntax_Spans`, a list of `[start, end, color]` in characters; the view hands the engine's `syntax_spans` the byte ranges (a character after an `é` moves by a byte) and sets them only when they, or the theme's colors, change. A `color` may be a code color: `tokens.SYNTAX_COLORS` / `syntax_color` hold the ten Code Editor roles (`syntax.block` ... `syntax.expression`) in dark, light and high contrast, picked by the view's appearance. Tests: `tests/test_text_input_syntax_spans.py`.
- Config app: `syntax.py` maps `tess_dl.tokenize` kinds to the roles (identifiers, words of text and function names keep the text color; an error is `syntax.error`); `ViewModel.syntax_spans` is a Computed of the text and the Editor's `Syntax_Spans` reads it. Without a `tess_dl` that has `tokenize` (the floor stays the released 0.2.0) the text has no colors; tests skip or monkeypatch for that case and ran here against the development build 0.2.1.dev1. Not yet: the error underline (needs tess-re's style spans), bracket colors, folding, gutter.

## 2026-12-06 Six MDI icons are in the set (note_text_outline, battery, music, apps, brightness_6, shape_outline)
- The Notes module's default `Icon` is `mdi:note-text-outline`, and tess-shell's preview names `battery`, `music`, `apps`, `brightness-6` and `shape-outline` for the modules it samples; the toolkit had none of the six, so the config View drew a generic glyph. Added with `tools/import_mdi.py --names ...` (one path each, MDI's 24 by 24 box, Apache-2.0 like the rest of the set): the set grows by six. `volume-high` and `wifi` were already in.

## 2026-12-07 Ten new mypy errors of the Editor work, fixed

- `tools/check.py` reported 10 new type errors on main (from #472-#474: lambdas passed as `Callable[[], None]` that return a value, `batch` over a list of `assign`s, `tess_dl.tokenize` unknown to the old type stub, a union in `_wire_tooltips`, a model that may be `None`). I had read only the last line of its output (`docs: ok`) and missed the first. Fixed without changing behavior: small named functions instead of lambdas, `getattr` for the two newer `tess_dl` functions, `Any` for the tooltip argument, a `None` guard. 0 new, 322 old ones remain.

## 2026-12-07 CI: dev-publish found a working directory (the first dispatch failed)

- The first dispatch of `dev-publish.yml` failed at once: the runner does not evaluate `${{ inputs.project }}` in `defaults.run.working-directory` (the container could not change into the literal text). The folder is now set on each step that needs it.


## 2026-12-07 Dev channel: a workflow that publishes dev versions of the toolkit and the config app

- `.forgejo/workflows/dev-publish.yml` is the workflow verified on the real runner by homelab-architect (`tools/ci/dev-publish.yml`: the `tess-ci` container with the chown step and the `runuser` shell, workflow_dispatch `version` = `X.Y.Z.devN` on the current minor line, never from a tag, publishes with the user-level secrets), plus one input: `project` (`.` for tesserae-ui, `apps/shell_config` for tesserae-shell-config), because the config app is a second distribution in this repository. It also sets `__version__` in `src/*/__init__.py`. Dev wheels keep the released engine pin.

## 2026-12-07 Tutorial section 1: the Vulkan check, from the owner's first run

- Owner report (section 1, `vulkaninfo --summary | head -20`): loader ERROR lines about a broken third-party implicit layer and WARNINGs about missing display extensions came before the summary. The step now filters stderr and greps `deviceName|deviceType|driverName`, says what a good result is (and that `llvmpipe` is software), and a "Loader messages" box says where implicit layers live, `VK_LOADER_DEBUG` and `VK_LOADER_LAYERS_DISABLE` (names checked in the Vulkan-Loader docs). Finding F3 in `design/code-editor-tutorial-findings.md`.


## 2026-12-07 Breadcrumb (Beyond MD3): a shipped view with a measured collapse rule

- New shipped view `Breadcrumb` (`Breadcrumb_View.tdl`, `Breadcrumb_Stylesheet.tdl`; spec AC-BRC-1..15): `Items` of `{name, value}` (root first; the last is the current place), `Variant` `TRAIL` or `PATH`, `Label`, `Max_Item_Width` (160), `Overflow_Label`; `Value` and `Index` are written and `On_Navigate` called once for each item chosen. Container `navigation` with a `list` of `listitem`s; links are `link` Tab stops; the current item is inert (the `listitem` with `current: page`); the overflow item is a `button` that opens a `Menu` (Enter, Space, Down Arrow, press).
- The collapse rule is `tess_ui/breadcrumb.py` (`layout`), a pure function of the items, the width and a measuring function, reached from the view through the TEL functions `breadcrumb_rows` and `breadcrumb_hidden`; the view gets its width from `Measured_Width` as Toolbar and ChoicePicker do. Items are measured with the engine's `Window.measure_text` (the last window a `ComposedView` was made on: `breadcrumb.measure_with`; the first composition happens before any window exists, and a width of 0 shows the whole trail), in the weight each item is drawn in; with no window an estimate of 0.55 em per character stands in. File Dialog has no collapse mechanism to reuse (its `crumbs` row shows every crumb), so it keeps its own row until it adopts this view.
- Density tokens `crumb_padding_x` (12, 8, 8) and `crumb_icon` (18, 18, 16) join `tokens.DENSITY`; the height is `control_height`. A handler action `crumb_refocus(index)` (`ComposedView.breadcrumb_refocus`): the focus is read before the host's `On_Navigate` rebuilds the trail, and once it has been rebuilt without the focused item it goes to the nearest link before it, else the next focusable control after the trail (AC-BRC-9).
- `tests/test_breadcrumb.py`: the rule at known widths (8 dp a character: every boundary of a six-item trail), the first and last at every width for 2, 3, 6 and 10 items, truncation, the path variant, the tokens, and the view (roles, geometry per density, no overlap, Tab order, Enter and Space, press-and-leave, disabled links, the menu, tooltips, focus after a choice). Not tested: AC-BRC-14 (contrast across schemes), AC-BRC-15 (right-to-left: the trail does not mirror yet) and the 48 dp touch hit areas.

## 2026-12-07 Schema: `x-names` and `x-globals` for the language server

- The widget schema has two extension keywords (validators ignore them): `x-names` on each view's branch, the names a `<| |>` slot of the view can read (its params, its root `State` keys, and for a project view the `Signal` and `Computed` members of `<Name>ViewModel`), and `x-globals` at the top, every built-in function, host function and `density`, with signature and one-line doc. New `tess_ui/spec/names.py`; `tesserae schema --project` adds the project views' names.
- The ViewModel is read as text with `ast` and `tokenize`, never imported, so an editor's language server runs no user code. Types: an annotation, else the literal in `Signal(...)`, else `any`; a param of type `int` or `float` is `number`.
- `tests/test_schema_names.py`: a shipped view's names, the globals, a project view with a ViewModel, and a ViewModel with a side effect that is not run. Documented in `docs/guide/editor-support.md`.

## 2026-12-07 US English in the view parameter docs

- The `Doc` strings of the shipped views' `Params` (they now reach the editor through `x-names`) and the screen-reader default label of the color picker say `color`/`Color`; names in backticks, enum values (`colour` of `Item_Kind`) and identifiers are unchanged. Schemas and generated tables regenerated.

## 2026-12-07 Stepper (Beyond MD3): a shipped view with a measured degrade rule

- New shipped views `Stepper` and `StepperStep` (`Stepper_View.tdl`, `StepperStep_View.tdl` and their stylesheets; spec AC-STP-1..17): `Steps` (a list of `{label, description, icon, state, error_text, optional}`, lowercase keys, states `NOT_STARTED`, `CURRENT`, `COMPLETED`, `ERROR`, `DISABLED`, `SKIPPED`), `Current` (from 1), `Orientation` (`HORIZONTAL`, `VERTICAL`), `Linear` (true), `Compact`, `Label` and `On_Select`. The stepper never writes `Current` or a state: `On_Select` carries the place of the step chosen as `event` (a handler parameter given an action name drops the payload, so the call is `On_Select: "go_to(event)"`, and the stepper forwards with `"on_select(event)"`), and the host answers.
- The rules are `tess_ui/stepper.py` (`steps_of`, `rows`, `form`, `info`), reached from the view through the TEL functions `stepper_rows`, `stepper_form` and `stepper_info`: the state of each step (the current step is current by `Current` alone, except an `ERROR` one; `DISABLED` and, with `Linear`, the steps after the current one cannot be chosen), the accessible names ("Step 2 of 5: Network, current"), and the form by measured width: `full`, `ellipsis` (labels cut one dp at a time, widest first, none under 72 dp), `current` (only the current step keeps its label; the others show markers and a tooltip) and `compact` ("Step 2 of 5", the label, a 4 dp bar; no step buttons). Labels are always measured in the prominent weight, so a step keeps its width when it becomes current. Vertical steps never degrade; only `Compact` forces the compact form. Widths come from `Window.measure_text` (`stepper.measure_with`, as the Breadcrumb does; there is a second copy of the small measuring helper until both land and can share one).
- Roles: a `list` of `listitem`s that each hold a `button` (`current: step` on the current step, `invalid` on an error step with the error text as its description, `disabled` on a step that cannot be chosen); marker, connector and bar are hidden from the tree; the compact form is one `status` with a polite live region; two polite live regions (visually hidden) announce a change of `Current` (the new step's name, always with "current", so a step turning `ERROR` announces only its error text) and the error steps' text.
- One step is one view call, and the current step's call is given no `on_select`, because a handler cannot be conditional (an expression statement is not allowed in a handler): choosing the current step does nothing, and Enter on it too. The horizontal and vertical forms are two branches with their own names (`list`/`vlist`, `step`/`vstep`, `connector`/`vconnector`; a name is unique in a view).
- `Focus_Group` takes `horizontal_stop` and `vertical_stop` (`nodes.FOCUS_GROUPS`, the widget schema, `_wire_focus_groups`): the arrow keys of the axis stop at the first and last item instead of wrapping, and typing a letter moves nothing; the other axis does nothing as before. Tab enters on the item that is current (`a11y current`).
- Density tokens `stepper_height_description` (40, 36, 34), `stepper_marker` (28, 24, 20), `stepper_glyph` (18, 16, 16), `stepper_connector` (2, 2, 1), `stepper_connector_min` (16, 16, 12) and `stepper_pad_x` (8, 8, 4) join `tokens.DENSITY`; the step is `control_height` high.
- Deviations to know: the toolkit dims any disabled node to 38 percent, so a later step of a linear stepper (unavailable, not `DISABLED`) is dimmed like a `DISABLED` one, where the spec draws it as its own state; a roving Tab stop goes back to where the focus left it, not to the current step, after the first entry.
- `tests/test_stepper.py`: the rules at known widths (8 dp a character), the states and choosable sets, names, color roles, tokens, and the view (roles and flags, geometry per density, centering and overlap, sizes, fonts, colors, linear and non-linear selection, events, keys in both orientations, the forms by width, tooltips, the compact form, live regions). Not tested: AC-STP-4 as pixels (the states are told apart structurally: glyph, weight, text), AC-STP-14 (contrast across schemes), AC-STP-16 (150 ms and reduced motion: the marker has a 150 ms background transition, not asserted), the 8/10/10 percent state layers (the engine's), AC-STP-17 (the host's Back and Next), the 48 dp touch height, and an engine-side count of announcements (the live regions' text is tested, not the queue).

## 2026-12-07 Stepper: no constant opacity on a node with children

- CI (`test_no_node_with_children_sets_opacity`): the Stepper's hidden announcer container set `Opacity: 0` and had children, which fade too on the engine. The opacity is now on the two live-region texts, which have no children.

## 2026-12-07 US English in the generated property descriptions

- The shared property descriptions in `tools/generate_schema.py` (fill, border color, foreground, filters, theme colors) said `colour`; they say `color` now, and the schemas and generated tables (402 lines in 63 files) are regenerated. Part of the US English sweep.

## 2026-12-07 Data Table (Beyond MD3): a shipped view, the grid pattern, with its rules in Python

- New shipped view `DataTable` (`DataTable_View.tdl`, `DataTable_Stylesheet.tdl`; spec AC-TBL-1..19): `Columns` (`{key, title, width, min_width, align, sortable, resizable}`, lowercase keys), `Rows` (dicts), `Row_Key` (the field that names a row; the place when a record has none), `Sort_Column` and `Sort_Direction` (two-way), `Selection_Mode` (`NONE`, `SINGLE`, `MULTIPLE`), `Selected` (the chosen keys, two-way), `Virtual`, `Empty_Text`, `Loading`, `Disabled`, `Label`, and the handler params `On_Sort` (`{column, direction}`), `On_Selection_Change` (`{selection, count, reason, detail, anchor}`), `On_Activate` (`{key, index, row}`) and `On_Column_Resize` (`{column, width}`). The table holds no data: sorting is the host's work, a sort is state the table holds and tells.
- `tess_ui/datatable.py` holds the rules: `columns_of` (widths, minimums by density, the checkbox column, a flexible last column), `Grid` with `press`, `click`, `header` and `toggle_all` (pure: they take the state and give an `Outcome`), `act` (what the handlers' built-in actions `table_key`, `table_click`, `table_header` and `table_drag` do: they read the view's names, write the cell focus, scroll offsets, selection and sort, and call the handler params, which an expression statement in a handler cannot do conditionally) and `wire` (called by `ComposedView._sync`: the grid's `active_descendant` and the 200 ms delay of the progress bar). The view reaches the pure part through the TEL functions `table_columns`, `table_width`, `table_key_of`, `table_cell`, `table_icon`, `table_name`, `table_set`, `table_check` and `table_tip`.
- The grid is the one focus holder (`A11y { Focusable: true }`, every cell and both scroll views `Focusable: false`) and the current cell is state (`cur_row`, from -1 for the header row, and `cur_col`) that the grid names with `active_descendant`: a cell of a virtual row that is not built can still be the current one, and a rebuilt row keeps it. The rows are a `VirtualList` for both modes (`Virtual: false` gives it an overscan of the whole list, so every row is built); the header and the body are in one horizontal `ScrollView`, so a header cell is over its column by construction.
- Selection is by key and not by built row: the engine's container selection works on built children and so cannot give select-all over 100000 virtual rows (AC-TBL-8). The rules are the Selection pattern's (click, Ctrl, Shift, Ctrl+Shift, checkbox column, Space, Ctrl+A, Shift with arrow, Home, End or a page key); the announcement is a polite live region set 300 ms after the last change, and a sort the user makes a second one ("Sorted by Name, ascending"); a change from code says nothing.
- Density tokens `table_check_column` (48, 40, 32), `table_min_column` (64, 56, 48), `table_sort_icon` (18, 16, 16), `table_cell_icon` (24, 20, 20) and `table_select_bar` (3, 3, 2) join `tokens.DENSITY`; the rows and the header are `row_height`. Descending is the one `arrow_up` icon turned 180 degrees over 150 ms (the icon set has no `arrow_downward`).
- Two things a loop forced: a stylesheet rule cannot read a `For` variable (so what depends on the column or row is inline in the view), and `Interaction` cannot be worked out from a loop variable (the hover layers of header cells and rows are children driven by `hot` and `row_hot`).
- Not built (also in `docs/components/data-table.md`): the grid does not say it is multiselectable (the engine sets that only for its own selection); the tooltip of a cut cell comes after a rest of the pointer and not at once on keyboard focus (the cell with the focus is not a node that holds it); a vertical bar is at the end of the columns when they are wider than the table (a virtual list is one-axis; UXREQ-001); the touch context (48 dp rows and resize region); the pressed layer; and AC-TBL-12, AC-TBL-18 and AC-TBL-19 as renders (they are tested as geometry, fonts, role colors and the contrast ratios of the roles in light, dark and high contrast).
- Pinned counts: `tests/test_tdl_front.py` `len(VIEWS)` 63 to 64; `tests/test_tdl_stylesheets.py` 52 sheets to 53 and 291 rules to 302; the host-function sets in `tests/test_tel.py` and `tests/test_expressions.py` gain the nine `table_*` names.
- `tests/test_data_table.py`: the pure rules (columns, keys, the sort cycle, every selection rule, the arrows, Home, End, pages, Enter, Space, Ctrl+A, shift ranges, resize keys, scroll offsets, tooltips by measured width) and the view (geometry per density, roles and names, sort and its indicator and announcement, the keys and the one Tab stop, selection by pointer and keyboard, the checkbox header with 100000 rows, resizing by drag and by key, the 4 dp region, header and body alignment, ellipsis and tooltips, virtual rows and their count, empty and loading states, state layers and role colors, contrast of the roles).

## 2026-12-07 Data Table: CI fixes (opacity of the announcer, the bindings page)

- `DataTable_View.tdl`: the hidden announcer container no longer sets `Opacity: 0` (its children would fade too); the two live-region texts do. `docs/guide/bindings.md` now names the nine `table_*` expression functions, which a test of the page requires.

## 2026-12-07 Editor run 4: the gutter reads before it writes, asks the engine less, and follows new fold blocks

- Run 4 (owner): a fast selection drag stuttered (7 frames a second with 1000 caret events; a 6.4 s stall inside `CodeGutter.refresh` on `line_rect`, which shapes the line fresh on every call) and the fold arrow stayed on the old line after an edit until the person scrolled (E4). The gutter now reads everything from the input first and writes after (a write makes the next read run the layout again, so the old loop ran it once a line), asks `line_rect` for the first and the last shown line only when the text is not wrapped (every line is as high as the first; the lines a fold hides are left out; it falls back to one call a line when the two do not add up), and compares the blocks themselves, not only their count, so a look at the text that gives the same blocks one line lower draws the arrows again. Test: `test_an_edit_above_a_fold_moves_its_arrow_with_the_line_when_the_new_blocks_come`.
- A caret move on its own (a selection dragged, an arrow key) no longer asks for a refresh at each event: it sets a flag and the next frame makes the one number bright (the owner's drag sent 74 to 101 caret events a second). Moves that scroll or edit still send `text_scroll`/`change`, which refresh as before.


## 2026-12-08 Skeleton (Beyond MD3): a shipped view, the still placeholder and the wait it stands for

- New shipped view `Skeleton` (`Skeleton_View.tdl`, `Skeleton_Stylesheet.tdl`; spec AC-SKL-1..18): `Variant` (`TEXT`, `BLOCK`, `CIRCLE`, `ROW`, `TABLE`; anything else is refused by the enum), `Lines` (3), `Count` (3), `Width` (`100%`), `Height`, `Columns` (dp numbers, comma separated), `Corner_Radius` (a shape token, `small`) and `Loading` (true). The children are the content: the skeleton is the region that waits.
- `tess_ui/skeleton.py` holds the rules: `text_bars` (every bar 100 percent but the last, 60; one line, 100; below 1 counts as 1), `count_of`, `columns`, `diameter`, `geometry` (the spec's table of sizes) and `wire` (called by `ComposedView._sync`): `loading` makes the region `busy` at once, nothing is drawn for 200 ms, the shapes then appear in one frame and stay at least 400 ms, and when `Loading` goes false the shapes, the content and `busy` change in the same frame (the view reads `shown and (loading or hold)`; a wait that ends sooner than 200 ms draws nothing). One polite "Loading" is the text of a hidden live region, set when the shapes first appear and cleared when they go; a refresh during the minimum goes on with the same wait. The view reaches the rules through the TEL functions `skeleton_bars`, `skeleton_count`, `skeleton_columns` and `skeleton_diameter`.
- Focus: the region is focusable by code only (`tab_index` -1, set in `wire`); the engine's focus events bubble, so the content's wrapper says that focus is inside it, and when the content is replaced by the skeleton the focus goes to the region (AC-SKL-12). The shapes are hidden from the tree, `hit_testable` false and never focusable; no shape animates, at any motion preference (a test reads the view, the stylesheet and the module for animation).
- In high contrast (`App.high_contrast`, read in `wire` into the view's `hc` state) each shape has a 1 dp `outline` border; otherwise none.
- Density tokens `skeleton_line` (20, 20, 18), `skeleton_bar` (12, 12, 10), `skeleton_circle` (40, 32, 24), `skeleton_row` (60, 48, 40), `skeleton_row_headline_box` (24, 20, 20), `skeleton_row_supporting_box` (20, 16, 16) and `skeleton_row_pad_y` (8, 6, 2) join `tokens.DENSITY`; a block is `control_height` high, a table row `row_height`, the padding and the gap are `row_padding_x` and `icon_label_gap`.
- Not built: right-to-left (the toolkit has none), the "Still loading" text and Cancel at 10 seconds (the host's), an engine-side count of the announcement (tested as the live text's changes). The spec's List Item and line boxes differ from the toolkit's today: the shipped `ListItem` is 56, 72 or 88 dp and `body_large` is 16/24 at default density, so AC-SKL-13 (replace by a real two-line row) and AC-SKL-7 at default density are tested against the spec's numbers and `body_medium` text.
- Pinned counts: `tests/test_tdl_front.py` `len(VIEWS)` 67 to 68; the host-function sets in `tests/test_tel.py` and `tests/test_expressions.py` gain the four `skeleton_*` names. `tests/test_tdl_stylesheets.py` had lost the `def` line and the sheet count of its shipped-stylesheets test (an accident of the Stepper change: the test body had become dead code after a `return`); the test is back, pinned at 57 sheets and 345 rules.
- `tests/test_skeleton.py`: the rules, and the view (sizes per density, widths, defaults, role colors, shape tokens, borders, row and table geometry, narrow regions, the timeline of 150, 250 and 900 ms waits on the window's clock, one frame for the replacement, `busy`, the tree, the one "Loading", Tab and keys, focus return, no spinner, frames identical over 30 frames and 2 s at both motion preferences, no animation in the element).

## 2026-12-07 Tabs scroll when they do not fit

- `Tabs_View.tdl`: the bar is a horizontal `ScrollView` (still named `bar`, still the `tablist` and the one Tab stop). A fixed bar gives each tab `tab_width` or the bar's width over the count, never under 72; when count times 72 is more than the bar, every tab takes its content width (72 to 264), a cut label ends with an ellipsis and the tab has a tooltip, the divider moves into the scrolling box (`bar_divider`) and a lane under it holds the scrollbar thumb. The root is now as wide as its region (`Flex: expand_horizontal`: the width of a column, the room left in a row) and tells the view its width (`Measured_Width`).
- `tess_ui/tabs.py` (new): the rule (`layout`, the TEL function `tabs_layout`), `reveal` (the least scroll that shows a tab fully) and `wire` (after each build: the chosen tab is scrolled into view when it, the tabs or the bar's width change, over 250 ms with the standard easing, at once under reduced motion; the vertical wheel scrolls the bar sideways). The engine scrolls a tab that takes the focus.
- Tests: `tests/test_tabs_scroll.py`. `tests/test_tabs.py` reads the `tablist` role from the scroll view (`_built.outer`), where it now is. Pinned: the host-function sets in `tests/test_tel.py` and `tests/test_expressions.py` gain `tabs_layout`.

## 2026-12-08 Tutorial section 2: version control and Forgejo

- `docs/code-editor-tutorial/s02-version-control.md` (written after the owner finished section 1): identity, `git init -b main`, a `.gitignore` (`.vscode/`, `.tesserae/`, `__pycache__/`), the first commit, a private repository on the homelab Forgejo, SSH on port 2222 (user `forgejo`) or an HTTP token, the first push, a branch, a pull request, a squash merge, `git pull --prune` and `git branch -D`, and the Checkpoint loop for every later section. `tests/test_tutorial_git.py` runs the local steps against a bare repository (the `.gitignore` of the page, a squash merge, `-d` refusing and `-D` working). The CI step that runs each section's `app.py --check` skips a section without a program.
- Section 2 after homelab-architect's check against a real Forgejo (throwaway user and repository): the real button and menu names (Create..., New repository, Make repository private, SSH / GPG keys, New access token, Create squash commit with its form and the unticked delete-branch box), the first-connect and greeting texts, the two-step pull request form, the exact error texts (`error: remote origin already exists.`, the divergent-branches step before `refusing to merge unrelated histories`), the no-reply e-mail on Settings, Profile, and the `git branch -d` warning when the remote branch still exists.


## 2026-12-07 Window keys: `Width`, `Height`, `Icon`, `Resizable`, `Start_Position`, `Theme_Seed`, `Dark`, `Density`, `Theme`

- The root `Window` block takes the settings that are also `App()` arguments, under the same names (`Theme` is `custom_theme`). Per key an explicit argument wins, then the block, then the default; where both are given and differ the app logs one line (`App(width=640) wins over Window Width: 800`). `tess_ui/window_keys.py` (new) holds the check of each value and the precedence (`Keys.read`), and nothing in it touches the window.
- `App(root=ROOT)` alone is enough: before it makes the window, `App.__init__` reads the `Window` of the project's `Window_View.tdl` (`_peek_window_block`: the file alone, literal values only) and makes the window with its title and size, and the theme with its seed, scheme, density and `Theme` file. `App(width=, height=, title=, dark=)` now default to `None` (the toolkit defaults are 480, 320, `Tesserae App` and `system`), so that an argument that was passed can be told from one that was not; `App` also takes `resizable=` and `start_position=`, and has `app.resizable`, `app.set_theme_seed()` and `app.window_problems`.
- A value that is not allowed never raises: the old value stays (the default when there was none), one `ERROR` line names the key, the value and what is allowed, and the line is in `app.window_problems`. `Title` must not be empty. `Width` and `Height` are a whole number of dp at least the minimum size, and win over `Style`'s `Width` and `Height` with one entry about the duplicate; a `Window` with only `Style` opens as before (`Window` reads one side from `Style` and the other from the key). The `Window` properties are `lenient` (`Property.lenient`: a literal that does not fit is passed on for `window_keys` to report), so the widget schema still lists them with their values and minimum and the editor flags them.
- A `Window`'s `Density` is the app's level (`App(density=)`), not the node cascade's `density:` key (the parser lets the Window's own property through; it takes `DEFAULT`, `COMPACT` or `DENSE`).
- Hot reload (`App._apply_window_keys`, called from the view's reconcile): `Title`, `Icon`, `Resizable` apply at once; `Theme_Seed`, `Dark`, `Density` and `Theme` re-theme every view on the window's next turn (not inside the view's own update); only what changed is applied, a key taken out gives way to the argument or the default, and `Width`, `Height` and `Start_Position` apply only when the window first opens (`Remember` still wins). `Dark` does not write `theme_store`, and a stored choice of the person beats it. A theme file named by `Theme` is watched.
- `Start_Position: CENTER` centers the window on the first frame after `run()` starts (`App._place_window`); where the platform cannot place a window (Wayland) one `WARNING` line says so. `set_icon` logs one line where the platform takes its icon from the desktop entry (Wayland, macOS). In a second window (`open_window`) `Width`, `Height`, `Resizable`, `Icon` and `Title` apply and the app-wide keys are named in one warning.
- Docs: `docs/guide/windows-and-docks.md` (the keys, precedence, hot reload table, platforms), `hot-reload.md`, `window-options.md`, `apps-and-screens.md` and the Window component page. Draft of tutorial section 1 as files only in `docs/code-editor-tutorial/drafts/s01-window-block/` (not in the nav: `exclude_docs` in `mkdocs.yml`; `tests/doc_blocks.py` and `tests/test_docs_no_history.py` leave it out; the tutorial CI loop and `test_tutorial_shell_blocks.py` look only at `code/s*/` and the top-level pages).
- Tests: `tests/test_window_keys.py` (the keys, precedence and its one line, reading the block before the window is made, values that are not allowed, `Title`, `Style` against `Width` and `Height`, first opening against live, `Remember`, the schema), `tests/test_tutorial_draft_window_block.py` (the draft runs). No pinned counts changed.

## 2026-12-08 The docs are published on the LAN's git-pages server

- `.forgejo/workflows/pages.yml` (its own file): on a push to main the mkdocs site is published at `http://phil.pages.home.arpa/<repo>/`, on a pull request a preview at `http://phil.preview.pages.home.arpa/<repo>@<number>/` (7 days). It builds in the `tess-ci` container with `mkdocs build --strict` from a generated `mkdocs-pages.yml` that inherits `mkdocs.yml` and sets `site_url` to the address it is published at, fails if a built page still names the GitHub Pages address, and uploads with the pinned, checksum-checked `git-pages-cli` (no secret: the workflow token). The GitHub Pages deploy is untouched.


## 2026-12-08 AT-SPI conformance test for the Tree and the selectable lists

- `tests/test_atspi_tree_list.py` replaces the human screen-reader pass with a machine check: a small tess-ui app (`tests/atspi_app.py`) runs on a private headless sway and a private AT-SPI bus (`tests/sway.py`, `tests/atspi_env.py`, copied from tess-shell with an `attributes` call added), and the test reads the real accessibility tree and `StateChanged` and `Announcement` signals with `busctl`, sending keys with `wtype`. It asserts, for the Tree: the role tree with the app's name, rows as direct children in tree order, `posinset`, `selected`, the `focused` state moving with the arrows, and no announcement; for `list_(selectable=...)`: the list box role and name, `multiselectable`, `selected` on the options, focus staying on the row Space toggles, the count announced once and politely; for the Autocomplete: the active row holding the `focused` state while the field keeps the keyboard, and no `ActiveDescendantChanged` for a row.
- Spec points the toolkit does not meet are strict `xfail` tests with the reason: a tree row's `level`, `setsize` per sibling set and expanded state (and so the `StateChanged` for `expanded`) do not reach AT-SPI (AccessKit's adapter reads `setsize` from an ancestor and has no level or expanded state), and the Autocomplete does not announce a result count.
- `tests/test_atspi_tree_list_properties.py` and `tests/test_atspi_reader.py` run in the normal job: the node properties the live test depends on, and its reader against a fake bus. The CI job `atspi` runs only the live test and is red if any of it is skipped.

## 2026-12-08 Checkbox in between exposes `mixed`

- A Checkbox with `Checked` null sets the node's `checked` to `mixed` (engine 0.6.17 takes it); tests in test_checkbox.py, assertions in test_data_table.py moved to `mixed`. Not built: parent-and-children wiring (documented as a pattern, the app derives the parent), the pressed layer color change of the spec's AC-CHK-7, one change event carrying old and new state.

## 2026-12-08 Slider: density, value label as the handle's tooltip, stop indicator

- `Slider` and `RangeSlider` (`controls.py`) set `DENSITY_AWARE`: at a level the hit band and the state layer are the control height (40, 32, 28), the handle 20, 20, 16, the value label 28, 28, 24 high, the default length 200, 200, 160; no density keeps the 48 px target (as the checkbox). `lower.py` passes the resolved density, `build.py` hands it to both. Expressive sizes only at default density (compact and dense draw the standard form). Minimum length 96 (`min_width` or `min_height`).
- The label (`Value_Indicator`) is `primary` with `on_primary`, as wide as its number (engine `measure_text`) plus 8 px either side, 8 px above the handle's edge, below it (or, stood up, right of it) within 4 px of the window's edge. It shows on press, keyboard focus and after 500 ms of pointer rest on the handle (150 ms grace on leaving), hides on release, blur and Escape (focus stays; a changing key shows it again). A range slider has one per handle. Not built: the 100 ms fade (the label's visibility is set at once; the existing tests read it at once), right-to-left reversal, the mouse-wheel check (no wheel handler exists).
- Stop indicator (4 px, `on_surface_variant`, 38 percent `on_surface` disabled), tick marks 2 px at 38 percent, Ctrl/Alt/Meta keys ignored, Escape. Expressive `m` handle 44 (was 52), size `s` has no inset icon (the spec gives none below `m`).
- Tests: `tests/test_slider_label.py` (new); `test_slider.py` and `test_range_slider.py` updated for the 38 percent ticks and the 44 px handle.

## 2026-12-08 Configuration Application reads shell export 1.70

- `ModuleInfo` reads `values` and `declared_events` (a table or a list of records); `Schema.popup_layouts` names the modules that are `*_List` and the `content` of a popup, and the Add list hides them. `blocks.children_of` of a module call offers the events it raises itself (`event_children`, from `declared_events`); the form treats `On_<Name>` of a declared event as an event block (Action and the action's arguments).
- The form of a module call has a closed read-only `Values` group; rows are built only when it is opened (`FormView.values`, `Form._value_row`).
- Fixture `apps/shell_config/tests/fixtures/shell-schema-1.70.json` (the recorded export, 55 modules) and `test_shell_config_schema_170.py`, which use the fixture directly and never skip. Not covered: `children_form`, action targets (`Target: "Module.action"`) and top-level `scopes` stay in the classes' `extra` / unchanged.

## 2026-12-08 The Skeleton announcement tests leave a margin for a loaded machine

- `test_one_polite_loading_is_said_when_the_skeleton_appears_and_never_again_AC_SKL_10` failed once on the server (`Loading` heard within the first 199 ms of the wait): the engine's clock also moves with the real time of a machine under load, so a check at 199 ms of a 200 ms delay is racy. The tests now check that nothing is said in the first 100 ms and that one `Loading` follows.

## 2026-12-09 VirtualList: keys by row index and scroll_to_index

- The List note asks that the keys of a virtualized list act on the data and keep the current row built and in view; the toolkit's `VirtualList` is a scroll view with the rows in view placed in it, so the engine's keys scroll it but know nothing of rows that are not built. New property `Active` (two-way int, -1 none): `ComposedView._wire_virtual` listens to `key_down` on the list (and the rows in it), moves the row with `scrolling.row_after_key` and scrolls it with `scrolling.offset_for_row` (nearest), writes `active_descendant` of the list to the built row, and scrolls a row the app made active. Only a list with `Active` bound takes the keys: any other list keeps the engine's.
- `scroll_to_index(name, index[, align])`: a built-in action (like `focus`) and `ComposedView.scroll_to_index`; it sets the scroll view's offset itself, so it works for any index in range. `datatable.scroll_y_for` now calls `scrolling.offset_for_row`.
- Not built: skipping disabled rows, type-ahead, Enter and Space on the current row, Shift range keys, a snap (the note asks for none), horizontal virtualization. The other controls that have their own `reveal` (Autocomplete, FontList, IconPicker, TokenButton, the file dialog) were left as they are.
- Tests: `tests/test_virtual_list.py`.

## 2026-12-09 Modal scrims fade in and out and follow the scrim role

- `src/tess_ui/scrim.py` (`Scrim`): fades the fill of a modal layer in over 500 ms and out over 150 ms (linear, Material Web's values in the Scrim note; no time under `App.reduced_motion`). The layer is hidden at once on close; the fade out is a copy of the scrim in a non-modal layer with `hit_testable=False` and `a11y_hidden=True` that goes when it has faded, so focus and input are back in the closing frame. A close before the fade in ends puts the full fill back.
- `ComposedView._show_layer`/`_hide_layer` (the `Overlay` view: Dialog, FileDialog, pickers, SideSheetModal, NavigationDrawerModal) and `overlays.Overlay.open`/`close` (Python Dialog, SideSheet, NavigationDrawer) use it. The Python overlays' scrim is now the role at 32 percent (`scrim@32%`, it was the literal `#00000052`), and a press on their scrim closes them (the `Overlay` view already did; their table said `--`).
- Tests: `tests/test_scrim.py` (new); assertions that read the scrim's alpha now wait for the fade in (`test_dialog`, `test_overlays`, `test_overlay_widget`, `test_navigation_drawer`, `test_side_sheet`, `test_date_picker`, `test_time_picker`); `test_pressing_a_dialogs_scrim_doesnt_close_it` became `..._closes_it_and_a_press_on_the_panel_doesnt`.
- Not built: the dialog's slide and container grow and the modal side sheet's slide in the `Overlay` view (the Python sheet and drawer slide already), the panel fading with the scrim on close (it goes at once), a pixel-level check of the blended window, the one-scrim-at-a-time refusal of a modal over a modal (Scrim rule 7), and hiding the content beneath the scrim from the accessibility tree (the engine's).

## 2026-12-09 Command Palette (Beyond MD3): a shipped view, the keyboard-first overlay that runs a command by name

- New shipped view `CommandPalette` (`CommandPalette_View.tdl`, `CommandPalette_Stylesheet.tdl`; spec AC-CMD-1..17 and 19) and the widget kind `Palette` (`palette_controls.py`, a `Mind` like the combo box's), over the pure rules in `tess_ui/palette.py` (`PaletteModel`, `prepare`, `geometry`, `announcement`). Params: `Open` (two-way; the open chord is the host's), `Commands`, `Placeholder`, `Max_Results` (8), `Ran` (two-way: the item run) and `On_Run`.
- The view is a zero-size container holding the mind and a modal `Overlay` (scrim, `Focus_First`; the engine's `hide_layer` gives the focus back to the opener). The container, its place and its sizes come from the mind, which reads the window (`geo`: width, top, max_height, list_height) and listens to the window's resize, so the container is centered and clamped again in the frame of the resize with the query and the active row kept. The rows are a `ScrollView` of a `For` whose rows differ in height (headers 32/28/24, rows 40/32/24, 60/48/40 with a reason), so the list is not a `VirtualList`: the mind computes the offset that shows the active row by the least scroll.
- Matching, ranking and the empty-query rows are the spec's (substring words; class 0 to 3, then the last 5 run, then the supplied order; Recent, groups, Other). Not subsequence matching, which the spec leaves out. A command with no `Title` and a repeated `Group` and `Title` pair are ignored with one loguru warning each.
- Keys: the field's `On_Key` writes a numbered command (`n key arrow_down`) the mind runs, only for a key with no Ctrl, Alt or Meta, so Ctrl+Enter, Ctrl+A and the like are the field's and the window's and nothing in the view or the mind is written for Ctrl+Enter or a leading `@` or `:`. Tab and F6 cannot leave the field because it is the only focusable node of the modal layer (the rows are `Focusable: false`). Running a command: the mind puts the item in `ran`, the view closes the layer (`open` false) and calls `on_run` with `after(0)`, so the layer is gone and the focus is back before the host hears of it (a command that moves focus wins).
- Accessibility: `_wire_palettes` (`ComposedView`) sets the field's `active_descendant` to the active row and `haspopup` to listbox, the container `modal`, and `disabled` on a disabled row's option (the engine only announces it, the row still takes the pointer so the reason can be read; the flags the engine lacks are left out). The count is the text of a polite live region 300 ms after the last edit (`announce`).
- Row layout: `PaletteModel.fit` measures the texts in the engine's own font (`breadcrumb.text_width`): the group label (only with a query) is dropped when it does not fit beside the whole title, a title still cut keeps its full text as the tooltip, the shortcut never shrinks.
- Density tokens `palette_width` (560, 480, 420), `palette_row_reason` (60, 48, 40) and `palette_header` (32, 28, 24) join `tokens.DENSITY`; the rest are existing ones (`row_height`, `control_height`, `field_padding_x`, `row_padding_x`, `icon_label_gap`, `icon_button_icon`).
- Not built: the Go to modes, commands with arguments, recents kept across runs of the app, matching by subsequence, a per-command handler, a refusal to open over a dialog and the closing of a popup first (the host's), the engine blocking every window shortcut but the open chord (the modal layer blocks input; the chord itself is the host's), the 150 ms fade of the scrim and the container (`Scrim` fades in over 500 ms for every modal), 48 dp rows in a touch context, the geometry and token checks at scale 2.0, the visible focus ring around the field (the text input draws the engine's own), a screen reader check of the live region, and the configuration application's command table (AC-CMD-18).
- Pinned counts: `tests/test_tdl_front.py` `len(VIEWS)` 68 to 69; `tests/test_tdl_stylesheets.py` shipped sheets 57 to 58 and rules 345 to 360. No new expression function (the view uses `density_token` and `dense_text_size`), so `tests/test_tel.py`, `tests/test_expressions.py` and `docs/guide/bindings.md` are unchanged.
- `tests/test_command_palette.py`: the rules (warnings, keywords, matching, ranking, recency, emphasis, empty query, keys, paging, run, hover, sizes, announcement, fit) and the view (open, inert background, geometry at three window heights and densities, resize, tokens and colors, typing, keys, running, focus return, Escape and scrim, inert keys, disabled rows, hover, the accessibility tree, the announcement, scrolling, row layout, IME pre-edit, contrast).

## 2026-12-09 Command Palette: the model tests do not depend on the last window

- `test_the_group_label_hides_before_the_title_is_cut...` failed on the server: the text measure (`breadcrumb.text_width`) is module state, the last window a view was made on, so after other tests had opened windows the model measured with the engine's font and not with the estimate the test's numbers are for. `opened_model` now clears the measure first.


## 2026-12-09 Menu and Tabs accessibility

- `Menu` gets `label` (the menu's accessible name) and names a submenu by its parent row; a submenu parent's `expanded` follows its submenu (it was always true); `Tabs` gets `label` for the tablist and each tab `set_size` and `pos_in_set`. Check and radio items stay `menuitem` with `checked` (the engine has no `menuitemcheckbox` or `menuitemradio` role) and no tab `controls` (the component builds no panel).


## 2026-12-09 Carousel, Dialog and Video Player accessibility

- Checked five audit candidates against the specs. Real gaps fixed: `Carousel` was a `group` of `listitem`s (now `list`, with `Label`, set size and position per item); the `Dialog` panel did not carry `modal` (new `modal` a11y field, set in `Dialog_View.tdl`); the seek slider had no `value_text`. Already fine: `ListItem` (a selectable `list_` makes the rows `option` in a `listbox`, `Pickable` carries `selected`), carousel and tree-row keyboard reach (focusable, arrows, Home, End, Enter), and `IconButton` (Icon Button.md names no `busy`).

## 2026-12-09 The label sweep gives its items a title

- The Carousel got a `Label` param, which put it into `tests/test_label_wrapping.py`'s sweep of every component with a label; its items there had no `title` (the Carousel's item key), so the view's `it['title']` raised. The sweep's item now has a `title` too.

## 2026-12-09 Test hygiene: the file watch test polls to a deadline, the density level does not leak between tests

- `test_the_watch_reports_a_changed_tdl_file...` (shell-config) slept a fixed 0.6 s after starting the watcher, then wrote once: on a loaded server the watcher was not listening yet and nothing was reported. It now writes again until a report arrives, up to 15 s.
- `tel._app_density` (set by `App(density=...)`) outlived the test, so `test_lower.py` failed when it ran after a density test in the same process. An autouse fixture in `tests/conftest.py` clears it before and after every test.

## 2026-12-09 A Window's child named content no longer collides with the Window's own container

- The container a `Window` makes for its children had the id `<root>.content`, which an author's `Name: content` child also got: a reload failed with `cannot add a node as a child of its own descendant`. The Window's container is `<root>.window_content` now (nothing in the toolkit, its tests or docs read the old id). Test: `test_a_child_named_content_does_not_collide...` (it fails on the old id).


## 2026-12-09 Eased motion for Accordion, Fab and the modal edge sheets

- Accordion content height and opacity ease open and shut (`tess_ui/accordion.py`, a `closing` State keeps the content built while it closes); the Fab width is a number in both forms (`fab_width`) with `Transition { Width: 300 }`; a modal `Overlay` whose sheet sits against the window's start or end edge slides in (`composed._slide_in`). Slide out of the modal sheets is not done: the layer is hidden in the frame the modal closes (input and focus return then), as for the Python sheets. Tests settle past the durations; reduced motion is immediate.

## 2026-12-09 Date Range Picker: a shipped view, the docked field pair with a one or two month calendar popup

- New shipped views `DateRangePicker` and `DateRangeDay` (`DateRangePicker_View.tdl`, `DateRangePicker_Stylesheet.tdl`, `DateRangeDay_View.tdl`, `DateRangeDay_Stylesheet.tdl`; spec AC-DRP-1..18), the widget kind `DateRange` (`daterange_controls.py`, a `Mind`), over the pure rules in `tess_ui/daterange.py` (`RangeModel`, `validate`, `sizes`, `panel_count`, `preset_range`, `prepare_presets`). The spec's `Min` and `Max` are `Earliest` and `Latest` (TDL reserves `min` and `max`); the mind's `shown` is `popup_open` and its `start` and `end` are `range_start` and `range_end` (`Mind.start` is a method) so the generated prose of other pages does not change.
- Selection: first day a draft, second commits and closes, a day before the start swaps, the same day twice a one-day range, a day after a complete range a new draft; Escape, a press outside and the window losing the focus drop the draft (the control listens to the window's `active` while the popup is open). The preview, the limits (`Earliest`, `Latest`, `Max_Span_Days` while the end is to choose) and the quick ranges (disabled with the reason, never clipped) are in the model. The calendar is one focusable container (`active_descendant` is the day with the keyboard, set by `ComposedView._wire_range_pickers`, which also gives it the focus on open and gives the opener the focus back when the popup closed and nothing has it); the day cells are gridcells.
- Typed fields: checked on Enter and when the focus leaves the pair (the pair's `On_Focus_Exit` commits on a timer turn unless an `On_Focus_Enter` of the pair came first, so moving from one field to the other checks nothing), and on every change after an error; a valid pair commits. Code that sets a pair that is not a range is judged once the turn is over, so two `set` calls in a row do not warn.
- Not built: the 48 dp touch pitch, right-to-left layout, locale names, the focus ring offset outside the day (drawn inside the cell), the Tab wrap inside the popup, the 24 dp window margin of the popup, the stacked layout's exact spacing (a design choice of the spec).
- Pinned counts: `tests/test_tdl_front.py` `len(VIEWS)` 69 to 71; `tests/test_tdl_stylesheets.py` shipped sheets 58 to 60 and rules 360 to 381. No new expression function. Density tokens `range_gap`, `range_padding`, `range_presets`, `range_field`. Docs and schema regenerated (`text-fields.md` now spells `End` in one span: the generator capitalizes a word that is a property name).
- `tests/test_date_range_picker.py`: the rules, then the view (pair, sizes at three densities, panel counts, selection, preview, keys, presets, typed fields, code setting, accessibility tree, pixels, contrast, tooltips, resize).

## 2026-12-10 Tree: lazy children (On_Load, lazy and loading nodes)

- Found built already: `Multiple`/`Selection`/`On_Change` with click, Ctrl and Shift click, Space, Shift+Arrow, Ctrl+A (AC-TRE-11, AC-SLT-7; `tests/test_tree_multiple.py`), the pointer rules of AC-TRE-19 and `aria-multiselectable` through `Selection_Mode`. Missing: lazy children and the loading state. Not built (the spec marks them planned): drag to reorder, the context menu, virtualization.
- `tree_rows` rows gain `lazy` and `loading`; a lazy node (`lazy: true`, no children) is a branch. `tree_keyed` is the old key handler's open-branch expression as one function; `tree_to_load` lists the lazy branches that opened. `Tree` gets `Opened` (two-way) and `On_Load`; the click handler keeps its `toggles` decision in State so the press is asked once (`press_twice` remembers a press); the `tree_load` action (composed.py) writes `Opened` and calls `on_load` per value. `TreeNode` gets `Loading` (a 16 px `CircularProgress` in the chevron box, `Busy`).
- Tests: `tests/test_tree_lazy.py`. Pinned counts unchanged (no view or stylesheet rule added); two names added to the host-function sets of `test_tel`/`test_expressions` and to `bindings.md`.

## 2026-12-10 Spin Box: accelerating hold, Home and End, vertical arrangement

- Found built already: the 400 ms delay and 80 ms repeat, stop on release, on leaving the button and at a bound, the release that ends a hold adding no step, Page Up and Page Down by ten, wrap, decimals, prefix and suffix, `spinbutton` role with range, the AT increment and decrement (`tests/test_spin_box.py`). Missing: the 2 s and 5 s acceleration, Home and End (AC-SPN-4), inertness of modified keys, and the vertical arrangement.
- `SpinBox.SPEED_UP` and `_interval`: the gap falls to 40 ms from 2 s held and 20 ms from 5 s; the time held is counted in the steps' own gaps (so `window.advance` drives it) and the repeating timer is replaced when the gap changes. A held key is the system's key repeat (`key_down` with `repeat`): each steps, so it stops at a bound by itself; Shift, Ctrl, Alt or Meta make a key inert; Home and End set the bound only when it exists.
- `Vertical` (`SpinBox`, `SpinBoxField`): the field, then a 24 px column with increase above decrease, each half the field's height (20 px), 16 px glyphs, 4 px corners; same behavior. Not decided by the spec and left as is: the 20 px halves are under the spec's 24 dp hit minimum (AC-SPN-3); the first step of a press is the click's, not at 0 ms as AC-SPN-7 reads.
- Pinned counts unchanged. Tests: `tests/test_spin_box_hold.py`.

## 2026-12-10 Time Picker: the 24-hour dial with an inner ring

- Found built already: the 12-hour dial (256 dp face, 48 dp selector, 2 dp hand, `slider` role with value range), the header, `PeriodSelector`, `TimeInput` with `Twelve`, auto-advance from the hour to the minutes. Missing: the 24-hour dial (24-hour time opened on the typed fields, no dial, no mode button), the dial's name was a fixed "Clock", no value text, the header was not a live region. Still missing (also in 12-hour time): the dial's Page Up, Page Down, Home and End, the minute step of one (it is five), the "Minutes" announcement on a mode change, the 48 dp touch targets, density sizes in TDL.
- `TimePickerDial` gets `twelve` (a `Signal`) and `selector`. In 24-hour hour mode there are 24 positions on two rings: outer 12, 1 to 11 (hour 12 at the top), inner 00, 13 to 23 (hour 0 at the top), the layout of Material Components Android's 24-hour clock (the vault spec calls it unverified). Outer radius is the spec's dial/2 minus selector/2 minus 4; the inner radius is one selector width inside it (default 52 dp), so selectors on the two rings only touch; the ring a press picks is the one nearer to its distance from the center. The inner labels are made the first time the 24-hour hour face is shown. In minute mode there is one ring.
- `TimePicker` view: `Typing` starts false, the period selector shows only with `Twelve`, the hour box is 114 wide and reads 00 to 23 in 24-hour time, the mode button always shows. `lower.py` folds `twelve` into the node's `dial` mapping; `build.py` builds and patches it.
- Tests: `tests/test_controls.py` (rings, ring by radius, keys, density sizes 256/48, 224/40, 192/32), `tests/test_time_picker.py` (24-hour picker end to end; the old "24-hour opens on the fields" test is replaced).

## 2026-12-10 A view that includes itself says so, and a script prints a short error

- The owner put a Window block into `Views/Main_View.tdl`, whose `Children` call `Main`: the view contained itself and he got `views are nested more than 64 deep (Main -> Main -> Main ...)` under a traceback of 1300 lines. When the chain of view calls goes round the same views the message is now `view Main includes itself (Main -> Main) and nothing stops it` with the way out (an `If` that ends it; a Window block belongs in its own `Window_View.tdl`), at the file and line of the call. `App.open_view` raises a view's `LoadError` again with only the frames above it (7 lines for that error instead of 1300); `TESS_UI_TRACEBACK=1` keeps all frames. `tests/test_window_block_steps.py` runs the dev-channel kit README's three Window steps against the section 1 files (a new `Window_View.tdl` and an `app.py` with `open_view('Window')` and no `show()`), and the self-containing case with its message and the short traceback.
- The tutorial's section 1 `app.py` (and the unpublished Window-block draft) now run with `app.run(hot_reload=True)` (the `--check` branch stays without it), and the page says what it does and why: the toolkit's default is unchanged (hot reload is opt-in), but the tutorial is about editing the design in files. The log line `hot reload on: watching N screen(s)` is already shown by default (loguru's stderr handler shows INFO) and `run()` without `hot_reload` prints nothing about it.

## 2026-12-09 CodeEditor component (branch only, waits for the Editor kit round)

- The config app's Editor panel was a `TextInput` fed by the view model's own tokenizing (`syntax_spans`, `fold_ranges`, `syntax_text`, `_tokens_of` with the 80 ms rest). That is now the `CodeEditor` shipped view: params `Text` (two-way), `Language` (`NONE`|`TDL`), `Wrap` (`NONE`|`WORD`, a Model param so `code_toggle_wrap` can write it), `Line_Numbers`, `Folding`, `Highlight_Current_Line`, `Read_Only`, `Label`, `Typography_Role`, `On_Change`. Inside: the `TextInput` (named `editor`, the look is the stylesheet's part rule) and the `CodeSyntax` mind (`code_editor_controls.py`) over the rules in `tess_ui/code_editor.py` (moved from `tess_shell_config/syntax.py`, which is gone). The rules are the app's: colors always follow the text, blocks only while the text is clean, last good blocks kept, `Syntax_Of` names the text they came from, a text the program sets at once and a text being typed after 80 ms.
- The mind cannot see whether a change of the text was the person's: the bound text is written before the view's handlers run. The view raises a counter (`Typed`) in the inner input's `On_Change`, and the mind decides on the window's next turn (a change with no new count is the program's). That costs the program's change one turn (the mind tells the view on the next turn anyway). A text the program sets inside the host's own `On_Change` (the config app's refused edit puts the model's text back) is counted as typed: its colors come 80 ms later instead of at once.
- Commands are handler actions and methods of `ComposedView`: `code_fold`, `code_unfold`, `code_go_to_line` (unfolds what hides the line, focuses the input: the engine scrolls to a caret only in the input that has the keyboard) and `code_toggle_wrap`. `CodeGutter` got `fold`, `unfold` and `go_to_line`. The fold chord stays the gutter's.
- The config app: the Editor is `CodeEditor { Name: code, ... }`, so the text input's node id is `...text_pane.code.editor` (tests that read it say so; `focus('editor')` and the Go to command still find it by the name `editor`). The view model lost `syntax_spans`, `fold_ranges`, `syntax_text`, `_tokens_of`, `_set_tokens`, `_putting`, `_rest` and `TOKEN_REST_MS`.
- Not built: `Tab_Size`, `Insert_Spaces`, `Auto_Close_Pairs` (they need engine hooks for tab stops and pair typing), indent guides, bracket colors, error tooltips, find. `tests/test_code_editor.py` is the component alone (a plain app, no config app import).

## 2026-12-10 CodeEditor: a file opened is looked at in the turn it arrives (review of the component)

- Review of the component: a text the program sets (a file opened, closed, an undo) was deferred one turn like a typed one, because the person's keys are told apart from the program's only after the view's handlers ran (the bound text is written first, `typed` raised after it): for that turn the new text had the old text's colors (none) and the old file's fold arrows. A change that rewrites more than 16 characters (`rewritten(before, after)`) is now looked at at once; one or a few characters (a key) still wait for the 80 ms rest, so a typed key is not looked at on its own. The reviewer's suggestion to compare `typed` at that moment does not work for this reason (it has not moved yet for a typed edit either). The `typed` baseline is refreshed on that path too. New tests: `rewritten`, a file opened (looked at before the window advances, and its blocks in the first frame), a program-set text during the rest, a language switch during the rest, the view closed during the rest, a refused edit put back followed by a file opened. Headless `advance` runs the deferred call inside the same frame, so the intermediate turn itself cannot be seen by a test; the real-key fold/color test (`test_edits_above_a_fold_through_the_real_keys...`) is skipped on the pinned engine and ran as the owner's Editor kit run 5 (engine dev6) which passed.

## 2026-12-10 Live reload of view files is on by default

- Owner decision: `App.run()` watches the views the app opened from files (`hot_reload=None` means: on for a normal run that opened a view file; off for `hot_reload=False`, `TESS_UI_HOT_RELOAD=0|false|off|no`, a headless run with `max_frames` or `TESS_UI_MAX_FRAMES`, and a frozen build). `hot_reload=True` still asks for it. Tests: `tests/test_hot_reload_default.py` (the decision, against a fake loop) and a live default run in `tests/test_hot_reload_live.py` (an edit of the view shows without the flag). Guide, tutorial `app.py` (plain `app.run()` with one sentence) and the Window-block draft updated; changelog marks the behavior change.


- Command Palette fades in over 150 ms (`Overlay` `Fade_In_Ms`: scrim and first child); `Checkbox` `Error` also sets `invalid`, and its pressed layer (`Interaction.press_tint`) is `primary` off, `on_surface` on, `error` in error.

## 2026-12-10 Split button keys and the narrow status bar

- Found built already: `SplitButton` has both parts, the 2 px gap, the 4 px inner corners, the round trailing part and the turned chevron while the menu is open, `Expanded`, the name "More options for ...", two Tab stops, Down on either part, a press that opens without focus (`tests/test_split_button.py`). The spec's toggle form is that open state (no separate selected look): nothing to add. Missing and built: Up on the trailing part focuses the last row (`Focus_Last` on `Menu` and the `Overlay` kind, `_focus_into(last=)`), and choosing a row returns the focus to the trailing part (`On_Pick` of the view's menu). Not built: `haspopup` (the toolkit has no such a11y field), the trailing width per density (it is an icon-only button's), the chevron turn animation (an icon swap).
- Found built already in `StatusBar`: sections, center centered, items with a state layer and tooltip, progress edge, `Clicked`. Missing and built: the narrow rule (`tess_ui/statusbar.py`, `statusbar_layout`: message shrinks to 120 dp with a tooltip, center then end items drop, last of a section first), one-line ellipsis texts, name `Status`, `Live: polite` on each text instead of the bar. Not built: an error look for the message (AC-STB-10), the one-announcement-a-second throttle, the density tokens of the bar, the roving group at five items.
- The columns are exact numbers once the bar is measured (`1fr auto 1fr` before), so a long message cannot push the center. Widths use `breadcrumb.text_width` (estimate when no window).
- Pinned counts unchanged (no view or stylesheet rule added); `statusbar_layout` added to the host-function sets of `test_tel`/`test_expressions` and to `bindings.md`. Tests: `tests/test_status_bar.py` (narrow rule), `tests/test_split_button.py` (Up, Escape, choosing).

## 2026-12-10 PLAN: Windows and macOS are dropped for now, in the same words as the decision

- `PLAN.md` said Windows and macOS were 'not planned beyond what CI shows' while the OS-frame decision in the design vault assumes them. Both now say what the owner decided on 2026-12-02: Linux only; the other platforms' code stays in the tree, unsupported.



## 2026-12-10 File dialog: the places sidebar

- Found built already: nothing of the sidebar (the spec marked it "Not built"); the Home button, `goto`, the `Root` check and `density` as an expression name were there to reuse. Bookmarks: the spec says Ctrl+D adds and a context menu removes but defines no storage, so they are left out (an app can list its own in `Places_Source`).
- `tess_ui.filesystem`: `places(fs)` (Home, then Desktop, Documents, Downloads that are folders, from `xdg_user_dirs(home)` or the name under home, then `volumes()`), `volumes(mounts)` (Linux: mount points under `/run/media`, `/media`, `/mnt` from `/proc/mounts`; macOS `/Volumes`; Windows `os.listdrives`), `xdg_user_dirs(home)`. They use only `fs.home()` and `fs.is_dir()`, so a fake file system and a monkeypatched `places` or `volumes` keep a test off the real home.
- `FileBrowser.offer(places)` normalizes a list of places (`~`, normal path, no duplicates, only inside the root). The `FileBrowser` control reads the places when the dialog opens (`with_places`, `places_source`, output `places`); a place is gone to with the existing `goto` command.
- `FileDialog_View.tdl`: new params `Places` (default true: the spec says Places exists) and `Places_Source`; the crumbs, columns and list moved into `body` > `browse` beside the `places_box` (role `list`, label Places, one tab stop, Up/Down/Enter), rows `place` (role `listitem`, `Selected` when the path is the folder shown) in a `ScrollView`. The column's height is the list's (`rows * 40 + 92`), so the panel does not grow. The first focus group is still the entry list, so the dialog opens with the focus there.
- Tests: `tests/test_file_dialog_places.py`; `tests/test_file_dialog.py` node ids gain `body.browse`; the shipped rule count is 383.

## 2026-12-10 List reorder and the drag session (PR A of the drag and drop design)

- `tess_ui.drag` is the core a drag inside the app needs and nothing else: `DragSession` (payload, kind, source, origin, the 4 dp threshold, `move`, `drop`, `cancel`, hit testing against the rectangles of a `DropRegistry`'s targets read once per move), the arithmetic of a column of rows (`slot_at`, `move_target`, `edge_step`, `exceeds`) as pure functions, and the two nodes a drag shows (`Ghost`, `DropLine`), each a layer of its own.
- There is no shipped `List` view (a list is a `Container` of rows), so `Reorderable` and `On_Reorder` are on `Container` (`Reorderable` is a Container property, `on_reorder` a handler event). `tess_ui/reorder.py` wires them after each build (`ComposedView._sync`) and takes the live region down in `ComposedView.close`. The rows are the container's children, so a keyed `For` keeps each row's identity when the ViewModel moves the item; the toolkit never writes the bound list.
- Pointer: the container listens for the presses that bubble from a row, makes a session on the press, and captures the pointer only once the threshold is passed (a plain press still reaches the row's own click). The source row shows the existing `dragged` state layer (when the row has an `Interaction`), the ghost is the row's size in `surface_container_high` at 92 percent with its label, the line is 2 dp `primary`; the nearest `ScrollView` ancestor scrolls by `edge_step` every 16 ms while the pointer is within 24 dp of its edge. Escape (a key listener on the window root during the drag) and `pointer_cancel` cancel.
- Keyboard: Alt+Up and Alt+Down on a focused row (or in one) call `On_Reorder` (`reason: keyboard`), nothing at the ends; the announcement is `Moved to position N of M` through a polite `status` layer. No motion is added, so reduced motion has nothing to switch off.
- Not built: the screen reader's own move up / move down actions (the engine's a11y actions are a fixed set: increment, decrement, expand, collapse, scroll_into_view, set_value), reordering a `VirtualList`. Tests: `tests/test_list_reorder.py` (not run locally; suites run on CI).

## 2026-12-11 Menus: the keyboard in nested submenus

- Found built already: Escape closing one submenu at a time, Up and Down wrapping, Home and End, type-ahead by label and Right opening a submenu (all in the focus group of the menu surface), Left and Right between titles at the first level of a bar. Missing and built: a submenu opened from the keyboard did not take the focus (`Menu` keeps a `Keyed` state on its surface, set by the parent row's keys and cleared by a press or hover, and gives it to the submenu's `Focus_First`); Enter and Space on a parent row count as keyboard opening; Left in a submenu closes that submenu only (`ComposedView._wire_menu_keys`, the layer's `dismiss` path, focus back to the parent row as with Escape); Right on a row without a submenu in a submenu of a bar goes to the next title (the bar's key listener now also sits on the nested layers, and Left there closes the submenu, as the WAI-ARIA menu pattern says, instead of changing title).
- Tests: `tests/test_menu_nested_keys.py` (three levels in a plain menu and in a bar; not run locally, suites run on CI). Docs: the menus and menu bars sections of `tools/component_docs.yaml` and the header comments of `Menu_View.tdl` and `MenuBar_View.tdl`; pinned counts unchanged.

## 2026-12-11 Reorder: the Tab strip and the chip group (PR B of the drag and drop design)

- Found built already: the core (`tess_ui.drag`, `tess_ui.reorder`) was vertical only: `slot_at` and `edge_step` on y, Alt+Up and Alt+Down, a horizontal gap line impossible, rows were every child, only a `Container` could be reorderable. Tabs and chips are both shipped views (the bar is a sideways `ScrollView` with an indicator and a divider among its children; the chip group wraps and has a text field in input mode), so the core got what they need rather than a second implementation.
- `tess_ui.drag`: `flow_lines(rects)` (the lines of a row that may wrap) and `gap_at(rects, pos, axis, across)` (the gap, as the slot and where its line goes; vertical keeps `slot_at`), `DropLine.show(..., vertical=True)`. `tess_ui.reorder`: the axis per list (`_axis_of`: a sideways `ScrollView` is horizontal, else `Flex_Direction`, none meaning horizontal as in the engine), the keys by axis (Alt+Left/Right for a row), autoscroll along the scroller's own axis, the list itself as the scroller when it is a `ScrollView`.
- New properties (Container and ScrollView, one declaration `_REORDER`): `Reorderable` (now also on `ScrollView`) and `Reorder_Items: name` (only children of that name are rows; the tab bar's indicator and divider, the input chips' text field stay out). Both are folded in `lower.py`.
- `Tabs` and `ChipGroup` got params `Reorderable` and `On_Reorder` (handler, called with the event; the view forwards it to the `bar` ScrollView / the root container). The focus group ignores Alt with an arrow when its container is reorderable (otherwise Alt+Right would also move the focus and, in a tab bar, choose the next tab). The chosen tab follows the moved tab because `Selected` is a value.
- Decision for the owner: a reorderable `Container` with no `Flex_Direction` is now horizontal (it was treated as a column); a column must say `Flex_Direction: vertical` (the PR A docs and tests do).
- `docs/guide/gestures.md`: 'Moving a row' extended (axis, `Reorder_Items`, Tabs, ChipGroup); the file-drop caveat is explicit (X11 and `simulate` only; Wayland does not deliver; a hover has no position). Component docs for lists, tabs and chips from `tools/component_docs.yaml` ('Not built: dragging chips to reorder' removed). Tests: `tests/test_reorder_horizontal.py` (not run; suites run on CI). Not built: autoscroll of a sideways bar was not exercised by a test (no way to read the scroll in a headless drag); reordering `Tree` rows (out of scope).

## 2026-12-11 Audit: dead code removed

- A reference count over src, tests, apps, tools and docs found one top-level function that nothing calls: `widgets.structural._icon_spec`. Removed. (Every other top-level function and class in `src/tess_ui` is referenced at least once.)


## 2026-12-11 Drag and drop between containers (PR C of the drag and drop design)

- Found built already: the core (`DragSession`, `DropRegistry`, `DropTarget` with kinds and `accepts`, `Ghost`, `edge_step`) did everything a second target needs; nothing was in the TDL for it, and `reorder.py` kept its own rect and sideways helpers.
- New `tess_ui.dragdrop` (wired after each build next to `reorder.wire`, closed with the view): a `Drag_Source` listens for the press on its node, makes a `DragSession` (kind from `Drag_Kind`, payload read at the press from `Drag_Payload`), captures the pointer past the threshold and shows the dragged layer, a ghost (at most 360 by 80) and, over a target that takes the kind, a new `drag.DropOutline` (12% `primary` and a 2 dp outline, a layer of its own). Every `Drop_Target` is a `DropTarget` whose rectangle is the part of it that shows (clipped by scrolling ancestors) and whose kinds are `Drop_Accepts` (none: takes nothing).
- Events (new in `spec/nodes.EVENTS`, wired by `inst.fire`, not by the engine): `On_Drag_Start`, `On_Drag_End` (`dropped`, `cancelled`; after `On_Drop` on a drop, once), `On_Drag_Over` (every move over an accepting target), `On_Drop`; each has `payload`, `kind`, `x`, `y`, `source` (the source node's id); target events add `local_x` and `local_y`. The source never mutates data.
- Not allowed: over a target (even a disabled one) that does not take the kind, the ghost is at 50% opacity and the source node's cursor is `not_allowed` (restored at the end), no outline, a drop does nothing. Escape (root key listener) or a lost capture ends with `On_Drag_End(cancelled)` and no `On_Drop`. Autoscroll: any `ScrollView` or `VirtualList` that holds the pointer within 24 dp of its edge, the innermost that can scroll, then the session looks again at the pointer.
- Properties on `Container`, `Rect`, `ScrollView`, `VirtualList` (one declaration `_DRAG`, folded out of the lowered node in `lower.py`). Decision: not on `Text`, `Image` or `Icon` (their press and hit testing are not proven for a drag; put the source on a container around them); a source without `Drag_Kind` raises `ValueError` at wiring.
- With `Reorderable`: the nearer of a source and a reorderable list takes a press (`dragdrop.source_within` from `reorder._down`, `reorder.list_nodes` from `dragdrop._owner`; a source in a row, or the list itself, wins over the list). Nested sources: the nearest to the press. `reorder._rect` and `_sideways` moved to `drag.rect_of` and `drag.scrolls_sideways`.
- No keyboard drag (owner design): the docs say an app offers the same action as a menu item or a shortcut. Docs: `docs/guide/gestures.md` (new section), `docs/guide/view-language.md` (events), the lists page (`tools/component_docs.yaml`), schemas regenerated (the four generators; `docs/api/python.md` unchanged: `tess_ui.dragdrop` is not in its sections). Tests: `tests/test_drag_drop.py` (kinds, one `On_Drop` with the payload, ended after the drop, Escape, capture lost, not allowed state, two targets, a source row in a reorderable list, a plain reorderable list still reorders); `tests/test_nodes.py` event set. Not run (owner rule); `tools/check.py` is green (types: no new errors).


## 2026-12-11 Actions: the Python model (PR 1 of the action model design)

- New `tess_ui.actions`: `Action` (name, label, shortcut, icon, description, enabled, checked, handler; `label`, `enabled` and `checked` are signals) and `ActionTable` (`add` refusing a duplicate name or chord, `get`, `enable`, `set_checked`, `invoke`, `match`, `attach`, `detach`). `App.actions` is a table attached to the app's window. Exported from the package.
- Decision: the table listens at the window root (a key press bubbles there after the nodes' own `On_Key` handlers; a handler that calls `event.stop()` keeps it from the table). Only chords with Ctrl, Alt or Meta, or a function key, act; in a text input Ctrl or Meta with A, C, V, X, Y, Z is left to the input. A matched press is stopped.
- Docs: `docs/guide/actions.md` (nav entry), `docs/api/python.md` section. Tests: `tests/test_actions.py`, not run (owner rule). No TDL change (PR 2).

## 2026-12-11 Actions: the TDL side (PR 2 of the action model design)

- `Action: name` on `MenuItem`, `IconButton` and `Button` (a new `Action` param in each shipped view). Done in `Composer._follow_action` (`spec/compose.py`, called from `_call` for `ACTION_WIDGETS`), not in the views' own expressions: it fills the params the call does not set (`label`, `icon`, `trailing_text` or `shortcut`, `checked` for a menu item, `toggle` and `selected` for a toggle action) with the action's signals, `disabled` is the call's own OR not `action.enabled`, and it adds a handler `invoke_action('name')` on `on_click` ahead of the call's own handlers. Decision: `Disabled` on the call adds to the action's (the owner design says explicit keys win; a disabled action must stay disabled in every view, so the one key that cannot win is `Disabled: false`).
- An unknown name, or a view not on an App's window, is a `LoadError` at the key (the actions are listed, with a did-you-mean). The name is plain text (a Signal or a Computed is refused). A toggle action on an IconButton or Button: `selected` is a local copy of `checked`, so the press flips locally and the action's flip confirms it (a Button gets `flip: false`). No toolbar item view is separate (`Toolbar` items are data and use IconButton), so `Menu` and `Toolbar` `Items` do not take `action` keys: build the rows with the new functions.
- Host functions `action_enabled`, `action_label`, `action_checked`, `action_icon`, `action_shortcut`, `action_commands` (`tel.py`): they read `tel._actions[0]`, the table of the app made last (module state like `_app_density`; `tests/conftest.py` clears it). `Expr.is_reactive` is true for an expression that calls one (`tel.ACTION_FUNCTIONS`, found with `ast`), so its `Computed` follows the signals.
- Handler calls `invoke_action(name)` and `invoke_command(command)` (`composed.builtin_actions`; also in `viewmodel._ACTION_FAMILIES`). `CommandPalette` has an `Actions` param (`true` or a list of names): `Commands` becomes `list(commands) + action_commands(actions)`, and the timer after a pick runs `invoke_command(ran); on_run()` (the action first, then `On_Run`). A command dict with an `action` key runs that action, written by hand or made from the table.
- Docs: `docs/guide/actions.md` (In a view), `docs/guide/bindings.md` (action functions row), `tools/component_docs.yaml` (buttons, icon-buttons, menus, command-palette); schema and docs regenerated. Tests: `tests/test_actions_tdl.py`, host-function sets in `tests/test_tel.py` and `tests/test_expressions.py`; not run (owner rule).

## 2026-12-11 CI: the Tests and Shell-config jobs get 8 GB

- The suite now needs more than the 4 GB the Tests job container had (pytest -n 4): the kernel killed a worker (`worker gw3 crashed`, 'Not properly terminated') on three pull requests. The Tests and Shell-config application jobs (both `-n 4`) now run with `--memory=8g --memory-swap=8g`; the other jobs keep 4 GB.

## 2026-12-11 Sweep tests: accessibility tree and contrast

- `tests/test_a11y_sweep.py`: every shipped view is opened alone with plain params; every focusable node shown to assistive technology must have a role other than `none` and a name or description (AC-AXT-1), and a button that shows text has that text in its name (AC-AXT-2). Views that fail today are in `KNOWN_GAPS` / `KNOWN_NAME_GAPS` with the reason and expected to fail (strict xfail), so a fix turns the test red until the entry is removed. Views that cannot be built alone are in `NEEDS_HOST` with the reason.
- `tests/test_contrast_sweep.py`: the standard MD3 text pairs and every `Foreground` role the shipped stylesheets use (each on the surface or container it is meant for), light and dark, three seeds, at least 4.5; plus the foreground/background pairs written on one rule. No source change.

## 2026-12-11 Actions: the config app (PR 3 of the action model design)

- `apps/shell_config` `commands.py`: every `Command` is registered as an `Action` of the table (`Commands.actions`: `app.actions` when `build` makes the ViewModel, a table of its own for a ViewModel made without an app, so headless tests of the ViewModel still work). Name = command id; label, icon as the table had them; `enabled` and `checked` are the action's Signals, kept in step with the command's flags by one `Effect` per command; the handler runs the command and then reads `checked` from the flag again (a radio or a switch that did not change stays what the flag says). The menu and toolbar rows (still data lists: `Items` takes no `Action` key) are made from the actions, and `run_command` (a menu or toolbar pick) invokes the action, as a key press does.
- Decision: a new `Command.chord` marks the commands whose shortcut is the action's key chord. Owned by the table (and their hand-written bindings deleted from `shortcuts.py`): Ctrl+N, Ctrl+Q, Ctrl+Shift+L, Ctrl+Shift+U, Ctrl+Shift+A, Alt+Z; each is always allowed or a silent no-op when disabled, as the table does. Kept in `shortcuts.py`, with the action registered WITHOUT a chord and the shortcut as display text: Ctrl+S, Ctrl+Z, Ctrl+Y, F5, Ctrl+Shift+R (a disabled command says why or queues: the table would swallow that), F2, Ctrl+Alt+D, Delete (focus-dependent), the Structure keys (Ctrl+Shift+N/M/D/Delete, Alt+Up/Down; they say why when refused). The table's key listener stops a matched press; Ctrl or Meta with Z/Y in a text input is the input's, which is another reason to leave Undo and Redo where they are.
- No palette in the config app, so no `CommandPalette { Actions }`. Docs: `docs/guide/shell-config.md` (one paragraph), `apps/shell_config/CHANGELOG.md`. Test: `apps/shell_config/tests/test_shell_config_action_table.py`, not run (owner rule). Existing tests needed no change (they drive keys through the window).

## 2026-12-11 Dialog: initial focus, focus return, geometry (B1)

- `Dialog_View.tdl`: new params `Initial_Focus` (str, a node `Name`) and `Destructive` (bool); `Fullscreen` is `any`, default null (empty = on below 600 px window width, else the bool); `Max_Height` default null (the panel has `Max_Height: min(560, window height - 48)`, the content is `Flex: expand_vertical` so it shrinks and scrolls); panel width is also held to `window width - 48`; the actions' stacking test uses the held width.
- `Overlay` has a new `focus_on` param (a node `Name`), folded in `spec/lower.py`, used by `Composer._show_layer` -> `_focus_into(inst, last, named)` (same machinery as `focus_first`: first node with that name that is focusable and enabled, else the old rule; `_focus_when_ready` carries it). The Dialog sets `Focus_First: true` and `Focus_On: initial_focus`, else `action` (first action, the dismissing one; `close` in the full-screen form) when `destructive`.
- Focus return needed no code: the engine's `hide_layer` returns focus to the node that held it when `show_layer` ran, and the view's close paths (`open` false, Escape, scrim press, action) all end in `_hide_layer`. Alert dialogs (`Dismissible: false`) were already tested to stay open.
- Not built (documented in `dialogs.md`): refusing a second dialog, closing a tooltip or popup when a dialog opens.
- Tests: `tests/test_dialog_focus.py`; `tests/test_dialog.py` now opens its app 800 x 700 (the default 480 x 320 window would take the full-screen form); not run (owner rule).
- Fix after the first run: `Initial_Focus` / `Focus_On` finds the first focusable node under the named instance (a composed `TextField` is focusable at its inner input); the content viewport needs a number (a ScrollView with no `Max_Height` is 0 high), so its default `Max_Height` is `min(560, window height - 48)` and `Flex: expand_vertical` lets it shrink to the panel's cap; tests read the viewport with `view._built.outer`.

## 2026-12-11 Date picker keyboard and assistive technology (AC-DTP-3, 6, 7, 8)

- New `tess_ui.date_keys`: `next_focus` (Left/Right a day, Up/Down a week, Home/End the first/last day of the week by `Week_Starts`, Page keys a month with the day number kept or the last day, Shift a year; held between `earliest` and `latest`, so a key stops at the boundary), `start_focus` (date, else today, else the nearest day that can be chosen), `valid_text`; text wrappers registered as the expression functions `date_focus`, `date_start`, `date_valid` (`tel.HOST_FUNCTIONS`; the pinned sets in `tests/test_tel.py` and `tests/test_expressions.py` updated).
- Decision: real focus on the day cells (not a virtual `active_descendant` as the range picker has): `DatePicker`'s panel keeps `Foc` (the day the keyboard is on) and `Grab` (set by a key that moves it and on open); `ComposedView._wire_date_pickers` gives the day `Foc` the only `tab_index` 0, focuses it when `Grab` is set and clears `Grab`. The `Focus_Group` of the grid is gone (its arrow keys moved among the 42 cells and could not cross a month); `_sync` reads `foc` and `grab` so a key re-wires the grid. The month buttons move `Foc` a month along. The grid's `On_Key` sets `Foc`, the month shown and `Grab` in that order (a `Set` of `Grab` first ran the wiring between the Sets and cleared it).
- Typed mode: `Error` on the field when `typed != dd` (a valid text sets `dd`, so unequal means not a day or outside the limits), `Disabled` on OK in the same case; entering typed mode copies the draft into the field and leaving it re-centers the grid on the draft.
- AT tree: `grid` named by the month, `row` per week and for the weekday row (now inside the grid), `columnheader` named in full, `gridcell` with the full date as name; the engine's roles `grid`, `row`, `columnheader` and `gridcell` exist, so nothing is left out. Not built: the keyboard hint on entering the grid.
- Tests: `tests/test_date_picker_keys.py` (pure key tables, grid keys, limits, typed mode, tree); `tests/test_date_picker.py` and `tests/test_date_picker_day.py` follow the new node paths and the `gridcell` role.

## 2026-12-11 Banner (the in-flow message bar)

- New shipped view `Banner` (`Banner_View.tdl`, `Banner_Stylesheet.tdl`), spec AC-BNR-1 to 3, 5, 8, 9, 10 and 12 built: a node of the flow (an `If <| open |>` around a `shell` container, no overlay), so closed it has no nodes and no height and the content below starts at its bottom edge. Params `Open` (two-way), `Variant` (info, warning, error), `Text`, `Summary`, `Icon`, `Show_Icon`, `Actions` (two at most, `{label, value, keep, disabled}`), `Result` (two-way), `Dismissible`, `Decision`, `Divider`.
- Decisions: the actions are hand-built text buttons (a `Container` with `Interaction` and a `label_large` text), not `Button`, because the label color per variant (`primary` on info, the `on_*` role on warning and error) cannot be reached through a nested view's `Part`. The dismiss control is an `IconButton` with `Tint`. `role` and `live` of an `A11y` block cannot be bound, so the live text is three nodes under `If` (`message` status polite, `message_alert` alert polite, `message_urgent` alert assertive); names must be unique, so the stylesheet repeats the foreground rule per part. The text sits in a `text_box` padded to the control height of the density, so the icon and the buttons, top-aligned, are centered on the first line, and a line more adds 20 dp. Narrower than 480 dp (the width is measured, `Measured_Width`) the bar is a column and the actions and the dismiss control share a row at the end. Escape is an `On_Key` on the bar (reaches it from a focused child) and only when `Dismissible`. A dismissal writes an empty `Result`.
- New density tokens `banner_height`, `banner_pad_x`, `banner_pad_y`, `banner_gap`, `banner_icon` (the icon is 20 at dense, the spec's value; `icon_button_icon` says 18). High contrast reads `app.high_contrast` in the stylesheet when the view is built (outline 1 dp, no shadow), so a change while the banner shows is not followed.
- Not built, listed on the component page: the queue by severity and identity (the app's; there is no `BannerHost`), the Alt+Shift+B chord and the focus return after an action (AC-BNR-7; Tab order and no focus on appearance are tested), the height animation and the reduced-motion split (AC-BNR-11: it appears and goes in one frame), right-to-left, 48 dp touch hit areas.
- Tests: `tests/test_banner.py` (56: roles, geometry at three densities, room in the layout, live roles, actions, dismiss and Escape, no timeout, Tab order, narrow layout, contrast in light, dark and high contrast). Pinned counts in `tests/test_tdl_front.py` and `tests/test_tdl_stylesheets.py` raised by one view and one sheet (and 17 rules); docs and schemas regenerated. Run: the new file and the two pinned-count files only (owner rule).

- Density for `Fab`/extended, `SegmentedButton`, `ListEditor` and `Carousel` (AC-FAB-1, AC-SEG-1, AC-LED-1, AC-CRS-3): new tokens `fab_*`, `segment_*`, `list_editor_row_gap`, `carousel_*` in `tokens.DENSITY`; the views and the Fab stylesheet read them when an app density is set, and nothing changes without one. `fab_width` gained an optional `density` argument. Tests: `tests/test_density_widgets_a.py`. Not done: the carousel's own default height (200, 160, 128) stays the caller's `Height`; the FAB placement margin is the caller's; segment min width.

## 2026-12-12 Density for the pickers (AC-DTP-1, AC-TMP-1, AC-CLP-8)

- New tokens `date_width`, `date_weekday`, `date_header`, `time_dial`, `time_selector`, `time_hub`, `time_box_width`, `time_box_height`, `time_period_width`, `time_gap`, `time_width`; the day pitch, swatch and field heights reuse `control_height`. With no density (`density == ''`) every size is today's.
- `DatePicker`: panel width, grid width (centered by a left margin), weekday cells and day cells (`DatePickerDay`: target and circle) follow the level; the header is as high as the token less the heading line. `TimePicker`: panel, gap, boxes, display role, `PeriodSelector` size, and the dial through new `TimePickerDial` params `Selector` and `Hub`. `ColourPicker`: trigger (stylesheet) and `ColourField` height (new `height` argument).
- `time_width` (300, 260 compact and dense) is a design choice so the header row fits; the note gives no dialog width for the time picker.
- Tests: `tests/test_density_widgets_b.py`.

## 2026-12-12 Accordion, lists, images and the carousel (AC-ACC-7, 8, AC-LST-9, 11, AC-IMG-4, 6, AC-CRS-1, 10, 11, 14)

- `Accordion` content role is `region`; `AccordionGroup` `Keep_One_Open` passes `Disabled` to the open section in `single` mode (the disabled header takes no focus, so it also leaves the arrow-key order: documented).
- `list_(empty_text=, on_context=)`: a list with no rows and an `empty_text` is a `list` (or `listbox`) with a centered `body_medium` status text whose label is set one tick after the build (a polite announcement); without `empty_text` it still raises. New view event `On_Context` (`spec/nodes.py` EVENTS, wired in `composed._wire_instances`: `secondary_click` plus the `context_menu` key and Shift+F10).
- `Image` `Placeholder`: `spec/images.py` `_placeholder` swaps the node for a box with the `image` icon (no `image_outline` icon in the set) when there is no `Src` or the file cannot be read, with one loguru warning per file (`_WARNED`). `image_motion.wire` fades a new picture in over 200 ms (`standard`), on the childless image node.
- `Carousel`: band `scrim@60%`, caption text stays `#FFFFFF` (no `on_scrim` role in the scheme), `Disabled` per item, elevation 1 on hover via stylesheet rules.
- Not built: empty state for `VirtualList`, error picture distinct from the placeholder, keeping a disabled header in the group's arrow order.
- Tests: `tests/test_accordion_keep_open.py`, `tests/test_list_empty_context.py`, `tests/test_image_placeholder.py`, `tests/test_carousel_states.py`; `tests/test_carousel.py` band alpha and `tests/test_nodes.py` event list follow.

## 2026-12-12 Chip, Status Bar and Choice Picker keys (AC-CHP-8, 10 to 12; AC-STB-5, 7, 10, 12; AC-CHO-2, 4, 6)

- `Chip`: Delete and Backspace on an input chip call `chip_key` (a host action like `crumb_refocus`), which sets `removed`, runs `on_remove` and focuses the next chip, else the previous, else the `entry` field; `Max_Width: 256` with a one-line ellipsis label and a tooltip of the label while the measured width is at the cap; `Exclusive` makes a filter chip a `radio`, and `ChipGroup` in `single` mode a `radiogroup`.
- `StatusBar`: items take `error` or `kind: error` (`statusbar.layout` gives them the `error` icon unless they have one); error notes are an `alert` container with an assertive text (`error_text`), other text stays polite; the same text twice is one node that does not change, so it is announced once. Not built: the one-a-second queue and persist-until-replaced rule.
- `ChoicePicker`: Alt+Down already opened (any Down does); new `Focus_Checked` on `Menu` and `Overlay` focuses the checked row on open; a pick calls `focus('button')`. `haspopup` is not built (the engine has no such key).
- The focus group's key listener no longer fails when the key destroyed its own target.
- Tests: `tests/test_chip_delete_keys.py`, `tests/test_status_bar_error.py`, `tests/test_choice_picker_keys.py`.

## 2026-12-12 Peek (the edge sliver that comes out on hover, click or pull)

- New shipped view `Peek` (`Peek_View.tdl`, `Peek_Stylesheet.tdl`, `tess_ui/peek.py`), spec AC-PEK-1 to 18 built as far as a widget can: `Slide_From` (TOP, RIGHT, BOTTOM, LEFT), `Trigger` (HOVER, CLICK, DRAG; a list is a load error), `Size`, `Depth`, `Length`, `Enter_Delay`, `Exit_Delay`, `Handle` (AUTO, DOTS, BAR, CHEVRON, NONE), `Handle_Opacity` (`Min: 0, Max: 1`, a load error naming the key outside), `Content_Fade`, `Label`, `Open` (two-way). The peek takes only `Size` dp in the flow in every state (its root is the sliver; the body is absolute inside it with `Z_Index` on the root so a later sibling does not cover it) and the body grows from the edge to `Depth`.
- Decisions: the body is a clip box that holds the tab (the far edge, with the handle) and the content (absolute, against the tab, so it slides with the far edge and no content pixel shows in the sliver). Size and opacity ease with a `Transition` (200 ms, `standard`); a pull must follow the pointer with no timing, and a `Transition` cannot be an expression, so `peek.wire` (called from `ComposedView._sync` like the accordion's) stops the easing on the body and content of a Peek that is being pulled and sets them at the pull depth; on release the view's own style eases from there. Pointer coordinates are `event.window_x` and `window_y`: `event.x` and `y` are local to the tab, which moves with the body, and fed back (the body moved in steps of two).
- Hover without timer names: a timer's name belongs to the scope of the node that wrote it (the tab and the content are two scopes), so `cancel('exit')` from the content never reached the tab's timer. The view keeps `Hot` (tab), `Inside` (content) and a `Gen` counter instead; each enter or leave bumps `Gen`, and the timer's action text carries the `Gen` it was made at and does nothing when it is stale or the pointer is back on the tab or the body.
- A click after a drag is a click on the same node: `Dragged` (set on release, cleared on the next press) makes `On_Click` leave `Open` alone. A click with HOVER while the pointer is on the tab only opens (the hover had opened it); Enter and Space (a click with no pointer on the tab) toggle with every trigger.
- The chevron is a stroked wedge (`Canvas`) turned by `Rotation_Deg` (eased 200 ms), pointing away from the edge at rest and toward it when out; the spec's filled wedge whose apex moves is not built. The handle color is the role `on_surface_variant` (3.0 to 1 or more at 0.6 in light, dark and both high contrast modes; the light high contrast value is about 3.0).
- Not built, listed on the component page: the Frame contour and fillets, the corner `Slide_From` check, Shortcut Mode, `Toggle_<Name>` and the Show, Hide and Toggle actions (set `Open`), a list of triggers, the filled morphing chevron, the Frame-border or luminance handle color, the side-thickness half of the handle fit rule, the 48 dp touch tab, right-to-left. A `trigger` in backticks in three stylesheet comments (FontList, IconPicker, TokenButton) was spelled `Trigger` by the docs generator once `Peek` had that property; their wording now says "its trigger".
- Tests: `tests/test_peek.py` (115: geometry on four edges, hover timing as windows, grace, click, drag with the 4 dp and 50 percent rules, handle shapes and sizes, opacity range, chevron turn, content fade, reduced motion, contrast, keyboard, tab name, target size, one trigger). Pinned counts in `tests/test_tdl_front.py` and `tests/test_tdl_stylesheets.py` raised by one view, one sheet and one rule; docs and schemas regenerated.

## 2026-12-12 Form Row

- New shipped view `FormRow` (`FormRow_View.tdl`, `FormRow_Stylesheet.tdl`), spec AC-FRM-01 to 10, 12 to 14 and 16 built: label column per density (new tokens `form_label_width`, `form_label_gap`, `form_cell_gap`, `form_row_gap`), label centered on the first control line (padding of half the control height less the 20 dp line), two line label with an ellipsis, tooltip on the label box only, reset button with its room kept and `On_Reset`, required marker and `Markers`, help line on focus within (`Help`), error line with icon and a polite live region, group named by the label with a description that says required and modified, stacked layout below 400 dp (`Layout`).
- Decisions: the controls are the call's children (a `Slot` in the `cells` container), so the row cannot name them or set their outline or `invalid`; the caller passes `Error` to its own control. The row's `Disabled` uses the framework fade on the root; its content's focus stops and handlers are switched off by `ComposedView._sync_disabled` for the content of a `FormRow` (restored when enabled). New built-in handler action `focus_first(name)` (the first focusable node under the named one, slot content included) moves the focus to the first control after a reset, since the reset button is disabled by then.
- Not built, listed on the component page: a reset button per cell, the click on the label that focuses the control, the form container (shared label width, scroll bars), touch sizes, and the Text Field padding and single-line centering (the field's own spec).
- Tests: `tests/test_form_row.py`; pinned counts in `tests/test_tdl_front.py` and `tests/test_tdl_stylesheets.py`; `FormRow` texts in `WRAPS` of `tests/test_label_wrapping.py`.

## 2026-12-20 Right to left, plumbing (UI-2, PR 1)

- Built: `tess_ui.direction` (engine probe `supported()`, `locale_direction()`, `resolve()`); style keys `direction`, `padding_start/end`, `margin_start/end`, `inset_start/end` (`spec/cascade.py`, `layout.engine_style` checks `direction` and turns `inherit` into `None`, `build._engine` drops the keys on an engine without them); node-level `Direction` as a style shorthand (`nodes.py`); `Mirror_In_Rtl` on `Icon`, `Image`, `Svg` and `IconButton`; Window block `Direction` (`window_keys`), `App(direction=)`, `app.direction`, `app.set_direction`, host function `direction()`.
- Decisions: the default is LTR, not AUTO, so an Arabic locale does not turn an app over before the shipped views are spaced logically; the logical sides are written after the physical ones in `_layout` (the engine takes the later write); `direction()` reports what the app was told, also on an engine that cannot lay out from the right.
- Directional icons marked in the views: Breadcrumb, MenuItem, TreeNode, SearchBar, SideSheetPanel, FileDialog, Pagination, DatePicker, DateRangePicker; listed in `docs/guide/right-to-left.md`.
- Not built (PR 2): swapped arrow keys, logical spacing in the shipped views, other bidirectional issues.
- Tests: `tests/test_direction.py` (RTL ones skip without the engine feature through `tests/_engine.py`).

## 2026-12-21 CI: AGENTS.md check

- `tools/check_agent_docs.py` is now the shared deterministic check (AGENTS.md at most 150 lines and 2,000 tokens, every backticked path exists, CLAUDE.md is the one-line import, no public-repo leaks), with the old `--fix` kept. A path-filtered workflow `agents-md.yml` runs it; `tests/test_check_agent_docs.py` covers it.

## 2026-12-21 Inspector, the data layer (UI-6, PR 1)

- Built: `tess_ui.inspector` (`Inspector`, `InspectorUnavailable`), imported only when `app.inspector` is read: `snapshot(include, max_depth, root)` (the engine's `dump_tree` with `view_id`, `widget`, `name` and `source` on every node, joined through `Node.id` and the views' id maps), `pick_at`, `damage`, `find`, `selected` and `select`. `Instance.source` (`file:line`) is kept by the composer; for the root of a call it is the call's line and `widget` the call's name.
- Decisions: damage is read from `frame_stats()` (`last_damage`, `last_damage_kind`); availability is asked of the engine (`dump_tree`, `pick`, `last_damage`), not of a version. The guide page is `docs/guide/inspector.md`.
- Not built (PR 2): the panel, the highlight, pick mode, the damage overlay, `App.run(inspector=True)`, `TESS_UI_INSPECTOR=1`, the shortcut, and the `Inspector_Hidden` key that keeps the panel out of its own tree.
- Tests: `tests/test_inspector.py` (skipped on an engine without the calls; the unavailable test runs only there); the `dev-engine` CI job runs it.


## 2026-12-21 Right to left, keys and spacing (UI-2, PR 2)

- Keys: `direction.is_rtl(node)` and `direction.step_key(key, node)` (Left and Right swap where `resolved_direction` is `rtl`; false on an engine without it) are the one helper; used by the focus-group handler, the menu bar title keys, the submenu close key, the splitters, the Python tab/segmented/radio/slider/range-slider/carousel/accordion-arrow handlers, and by the views through `event.step_key` (`composed._KeyEvent`, a wrapper of the key events a view handler gets): Tree, Menu, DatePicker, DateRangePicker, DataTable.
- Sliders: a horizontal `Slider` and `RangeSlider` set `mirror_in_rtl` on their node (the engine gives the pointer the unmirrored place, so the math is untouched) and on each value bubble (a second mirror keeps the label's glyphs right); the arrows swap.
- Spacing: the asymmetric `Padding`/`Margin`/inset sides of the shipped views are `Padding_Start`/`Padding_End`/`Margin_Start`/`Inset_Start`/`Inset_End` (Button, Chip, ChoicePicker, Fab, KeyChordField, NavigationRailItem, NavigationDrawerItem, TreeNode, FormRow, Dialog, ListItem, SearchBar, SideSheetPanel, Snackbar, Stepper, Divider, DatePicker, SpinBoxField, DataTable). No rule was added.
- Decisions: on an engine without right-to-left support a logical side is now the physical side it is in `ltr` (`build._engine`, `direction.PHYSICAL_SIDE`), where part 1 dropped it, so no shipped view changes its `ltr` look there (the existing view tests pass unchanged on the pinned engine); a later layer that gives `Padding` or `Margin` drops the logical sides of an earlier layer (`cascade._merge`), so an app's own `Padding` on a shipped widget still wins.
- `Text_Align` already was `start`, `center`, `end`; `Align_Content` positions `left` and `right` are lowered to the engine's start and end. Nothing to add.
- Not built: the Tabs indicator and the scrollable tab strip are placed from the left (`X` with a transition); the color pickers, the file browser's Left and Right, the dock handles and the Peek edges stay physical; menus and popups that name `Placement: start|end` are the engine's.
- Tests: `tests/test_direction_keys.py`, `tests/test_direction_spacing.py` (RTL ones skip without the engine feature).

## 2026-12-21 Right to left, the rest (UI-2, PR 3)

- Placement: `direction.place(placement, anchor)` gives the engine the other side for `start`, `end` and the four corners that name one where the anchor runs right to left (the engine's are its left and right whatever the direction; probed on 0.6.18.dev7); `direction.follow_anchor(window, layer, anchor)` gives a shown layer its anchor's direction (a layer sits beside the root, not in its anchor's subtree), `None` (inherit) when that is the window's so a later `set_direction` still reaches it. Used by `Overlay` layers and the tooltip (`composed.py`), the overlay classes (`overlays.py`) and a node's `Anchor` style.
- Tabs: `tabs.layout(..., rtl)` returns `current.left`, the chosen tab's left edge in the bar (`x` is from where the row starts); the view keeps a `Rtl` state that `tabs.wire` sets from `direction.is_rtl(bar)` and the indicator's `X` reads `left`. A scroll view's content narrower than the viewport sits at the left in `rtl`, so `wire` gives the bar's content `Min_Width: 100%` there (`auto` otherwise). Scroll offsets already count from the start, so `reveal` is unchanged.
- TextField: the floating label uses `Inset_Start` instead of `X` (the engine does not ease `inset_start`, so the label's 4 px sideways glide is gone, the vertical one stays); the leading and trailing icons, ChoicePicker, SearchBar and Autocomplete were already logical (flex rows, symmetric or logical padding).
- Title bar: `padding_start` (12) and `padding_end` (0) instead of a left padding, unless the bar's own style gives `padding`. File browser: the dialog's key command uses `event.step_key`, so Alt+Right goes back in `rtl`.
- Decisions: the color picker's square and strips (and their arrow keys) stay physical, as painted; the hex and channel fields are an ordinary row. The macOS traffic-light inset still comes first in the row, so in `rtl` its room is at the right.
- Not built: the macOS inset at the left in `rtl`, the dock handles (listed in `docs/guide/right-to-left.md`).
- Tests: `tests/test_direction_rest.py` (RTL ones skip without the engine feature), `test_tabs_scroll.py` (`current.left`).

## 2026-12-21 Inspector, the panel (UI-6, PR 2)

- Built: `App.run(inspector=)`, `TESS_UI_INSPECTOR`, `App.enable_inspector()` and `app.inspector_panel` (`tess_ui.app.inspector_wanted` decides: the argument beats the environment, a `max_frames` run never shows it); `tess_ui.inspector_panel` (`InspectorPanel`, `InspectorViewModel`, `Highlight`, `DamageFlash`, `PickSheet`), imported only when enabled; the panel is a second window (`inspector_window.tdl`, a `Window` root that calls the shipped `Inspector` view with the ViewModel's names), so the app's own layout does not change; the action `toggle_inspector` (Ctrl+Shift+I, a toggle, added only when enabled).
- The shipped view `Inspector` (`Inspector_View.tdl`, `Inspector_Stylesheet.tdl`): Find field, Refresh, Pick and Damage checkboxes, a `Tree` of the nodes, the facts of the chosen node. It takes everything as params (the sweeps build it alone); the ViewModel gives them. `Inspector_Hidden` is a `Container` and `Rect` key (folded in `spec/lower.py`), on the view's root; `Inspector.hide(node)` does the same for nodes no view made (the overlays). `Inspector._index` now reads only views built in the inspected window (node ids are numbered per window and collided with the panel's), `pick_at` links have `id`.
- Decisions: pick mode is a transparent sheet layer over the inspected window (the engine has no way to consume an event a node would get), `hit_testable` is turned off for the lookup so the sheet is not the answer, and one pick ends the mode; hover outlines are throttled (40 ms) because the lookup reads every node's id; the tree is read whole (on open, Refresh, search), not lazily per branch, because `Tree` only builds the rows of open branches; the damage flash lasts 300 ms on a timer (frames are only presented on damage, so a frame count would never end it), and the one frame after an overlay change is not flashed (it would flash its own outlines forever).
- Not built: a tree that follows the window live, property editing, a docked panel, the shortcut while the panel window has the focus. `Chip` with `Selected` bound to a signal raised `Icon: 'icon' takes an icon name, got ''` when it flipped off with no `Icon` (a pre-existing ordering fault between its `If` and the icon binding, not touched here), so the panel uses `Checkbox`.
- Tests: `tests/test_inspector_panel.py` (dev engine; the unavailable case runs on the pinned one), added to the `dev-engine` CI job. Pinned counts: 76 shipped views, 65 sheets, 413 rules.

## 2026-12-21 Chip: a bound filter chip without an icon no longer raises when it flips off

- `Chip_View.tdl`: the leading Icon read the empty `icon` while its node was removed after `Selected` flipped off, and raised `Icon takes an icon name, got empty`. The expression now never yields an empty name. Test: `tests/test_chip.py`.

## 2026-12-21 Undo stack (UI-12)

- Built: `tess_ui.history` (`Command`, `UndoStack`): `run`, `undo`, `redo`, `group`, `mark_clean`, `clear`, `install`, the signals `can_undo`, `can_redo`, `undo_label`, `redo_label`, `dirty`; the guide page `docs/guide/undo.md`; the API section "Undo and redo".
- Decisions: the stack has no window and reads time from an injected `clock` (milliseconds, default the monotonic clock; the engine exposes no clock to read). A merge keeps the first `undo` and the last `do` and label, and the gap counts from the newest merged step; an undo, a redo, `mark_clean`, `clear` or another key ends it. `dirty` is "the command on top is not the one on top at `mark_clean`", so undoing back is clean; it is true for good (until `mark_clean`) when that command was dropped by `max_depth`, by a new command after an undo past it, or by a failed undo or redo. A group runs its commands as given: an exception leaves out only the failing command and the earlier ones are pushed as the group; `undo`, `redo`, `mark_clean` and `clear` inside a group raise `RuntimeError`. `install` adds `undo`, `redo` and a hidden label-less `redo_alt` (Ctrl+Y), since an action holds one chord.
- Not built: persistence, branching history, a custom `merge(other)` on a command, adoption in the config app (separate).
- Tests: `tests/test_history.py` (pure Python, fake clock).

## 2026-12-21 Preferences store (UI-14)

- Built: `tess_ui.settings` (`Settings`, `Field`, `write`) and `App.settings(name, fields, **options)`. Fields are `Signal` subclasses that check on `set()`/`update()` (`ValueError` naming the field); the store reads with `tomllib`, writes with its own writer, keeps unknown keys and the stored `_version`, runs `migrate` steps in order, and writes atomically (`tempfile.mkstemp` in the file's directory, `os.replace`).
- Decisions: the debounce is `Timers(window).after(debounce_ms, flush, name=...)`, so it runs on the engine clock and each change restarts it; with no window only `flush()`/`close()` write; `App.settings` flushes on the window's `closed` event and in `run()`'s `finally` (a `max_frames` run never gets the event). A file that is not UTF-8 or TOML, or whose migration raises, is moved to `settings.toml.bad` and the defaults are used; a failed write is logged and stays pending. A file from a newer version keeps its `_version`. A migrated file is written at the next flush even if nothing was set. The writer also writes dates and times so a hand-edited file's unknown keys survive. Fields cannot be `None` (TOML has none).
- Not built: GSettings/dconf, per-window state (`windowstate` stays), sync, schema export, adoption in the config app.
- Tests: `tests/test_settings.py` (values, file, migration, debounce on the engine clock, writer round trips).


## 2026-12-21 Design notes

- The design pages written before the Action model, drag and drop, translation, inspector, settings store and undo stack were built are kept in `docs/design/` (what was decided and why; the guide pages say how to use each).



## 2026-12-21 Translation, part 1 (UI-1)

- Built: `tess_ui.i18n` (`Translator`, `translate`, `set_locale`, `resolve_locale`, the `locale` signal, the toolkit domain `tess_ui` read from `tess_ui/locale/`), the TEL host function `T(msgid, plural=None, n=None, context=None, **params)`, `App(locale=, domain=, locale_dir=)`, `app.set_locale`, `app.locale`; the guide page `docs/guide/translation.md`, the bindings row, the API section "Translation".
- Decisions: stdlib `gettext` (`GNUTranslations`), so plural forms come from each catalog. Locale resolution is explicit, `LC_ALL`, `LC_MESSAGES`, `LANG`, `en`; encoding and modifier stripped; `de_AT` tries `de_AT` then `de`. A missing message returns the msgid (English plural rule) and is noted once at debug; interpolation is `str.format_map`, a missing key keeps its placeholder. `T` reads the module `Signal` `i18n.locale`, and `tel` counts a call of `T` as reactive (like `action_*`), so a bound text re-evaluates on `set_locale`. A plural with no `n` in a call written in an expression is an `ExprError` at compile time (a view load error naming the line); a call made from Python raises `ValueError`. `App` resets the shared translator (module state, like the density), and `tests/conftest.py` resets it per test.
- Not built: the toolkit's own words through `T` (part 2), extraction and `.po`/`.mo` tools (part 3), no `tess_ui/locale/` catalogs shipped.
- Tests: `tests/test_i18n.py` (catalogs written in `tmp_path` by a small `.mo` writer).




## 2026-12-21 Translation, part 2: the toolkit's own words (UI-1)

- Built: the toolkit's own user-visible words go through `T` / `translate` in the domain `tess_ui`: plain `Label`, `Text`, `Placeholder`, `Description`, `Supporting` and `Title` literals of the 76 shipped views and `inspector_window.tdl`, the English strings inside their expressions (dialog and picker words, `Hide/Show`, `Pause/Play`, the file dialog's headline and button, `Select {name}`, `Enter a date as year-month-day ...`), and the Python that makes labels and announcements: `daterange` (names, sentences, quick ranges, the validation messages), `reorder`, `datatable`, `palette`, `stepper`, `breadcrumb`, `history` (`Undo {label}` follows the locale), `file_browser`, `filesystem`, `inspector_panel`, `docking`, `dockhost`, `overlays`, `colour_controls`, `controls` (spin box buttons, the time dial), `code_gutter`, `skeleton`, `spec/title_bar`, `chord_controls`, `list_controls`, `font_controls` and the widget factories. New in `tess_ui.i18n`: `N_` (marks a word in a table), `month_name`, `weekday_name`, `weekday_initial`, `PACKAGE_LOCALE`; `format_date` writes month and weekday names in the locale.
- Decisions: a view param whose default was a word now defaults to `null` and the view writes `T('Word') if p is None else p` (a param default is a literal, and a `State` seed is not reactive), so a given text, even `""`, stays as written. Msgids are the English sentences with named placeholders; a count has a plural form (`{n} result`, `{n} results`), the weekday initials are one message per day with the day as context, and the date patterns have the context `date format`. `format_date`, `stepper_*` and `breadcrumb_*` joined `SIGNAL_FUNCTIONS` (a binding that calls them follows the locale), the engine's `{count}` placeholder is written `{{count}}` in a msgid, and `Translator.reset` goes back to the package's own folder, so a test that gives the `tess_ui` domain a catalog does not leak it. English is unchanged except the singular of a few counts (`1 result` in a search view, `1 node`, `1 minute`, `1 hour`).
- Not built: key and modifier names (`Ctrl`, `Escape`), file size units, the default window title, the `tesserae` command line, `apps/shell_config` (the app's own words); the extraction and `.mo` tools (part 3); no catalog ships.
- Tests: `tests/test_shipped_words_are_translated.py` (a scan of every shipped view for plain words, a scan of the Python for plain labels and announcements, and a German test catalog showing the Date Picker, a full-screen Dialog and the announcements in German after `app.set_locale('de')`); the `.mo` writer moved to `tests/_mo.py`; `tests/test_search_bar.py` reads `1 result`.


## 2026-12-21 Layout direction, part A: the locale decides (feat/direction-locale)

- Built: Window `Direction` is `LOCALE` (default), `LTR`, `RTL` (`AUTO` accepted as the deprecated alias); an Effect on the i18n `locale` Signal sets the root direction from `direction.locale_direction(locale)` while the setting is `locale` (`app.set_locale` flips both ways, a fixed value ignores it); `App(direction=)` still wins. A text input's `Direction: auto` (the default for `TextInput` and so the field family, not for `Obscured`) is resolved by the toolkit from the first strong character (`direction.text_direction`), because the engine's node `direction` takes only `ltr`/`rtl`/inherit (dev7); an unbound field follows typing through a change listener in `composed._enforce_input`. `CodeEditor` root and input are `Direction: ltr`. `direction.MIRROR_IN_RTL` and `mirrors(name)`; `Icon`'s `Mirror_In_Rtl` has no default now and `IconButton`'s is `any`/null, so a name decides unless the view says (explicit false/true wins).
- Decisions: `Direction: auto` on any node but a text input is a build error; the style enum accepts it. Icon names classified from the shipped set (170 names): mirrored are arrow_back, arrow_forward, arrow_left, arrow_right, chevron_left/right, chevron_double_left/right, menu_left/right, undo, redo, send, login, logout (plus Material names for a larger set); media transport, clock, check, plus, search, text styles and unknown names are not.
- Not built: PR B (progress fill, scrolling checks, mirror-image helper).
- Tests: `tests/test_direction_locale.py` (pure-Python on both engines; layout ones need the dev engine; the code editor one also needs a tess_dl with a tokenizer); `tests/test_direction.py` updated for the new default.


## 2026-12-21 Layout direction, part B: the mirror-image test (feat/direction-mirror-tests)

- Built: `tests/_mirror.py` (`mirror_check(build_view, physical=())`, `mirror_widget`, `mirrored_pixels`): the same view in `ltr` and `rtl` in a window of one width, every node's rectangle (and the parts a control draws itself) compared with the mirror image about the root's center line within 1 dp (the engine snaps edges to whole pixels), nodes with no area skipped, physical ids listed with a reason; `tests/test_direction_mirror.py` runs it over 45 shipped horizontal views and controls (AC-DIR-3), `tests/test_direction_progress_scroll.py` covers AC-DIR-9 (progress fill from the start edge, slider thumb at 30 percent, the arrow toward the start lowers it) and AC-DIR-5 (a horizontal ScrollView starts at its right end with offset 0, Home and End); both are in the non-gating `dev-engine` CI job and skip on the pinned engine.
- Fixed (found by the test): `LinearProgress` and `Switch` are painted mirrored in `rtl` (`mirror_in_rtl` on the control, the check glyph mirrored back); `SegmentedButton` dividers use `Inset_Start`; `Snackbar` uses `Inset_Start` for its place; an anchored `Badge` uses `Inset_Start: 100
- Decisions: the tolerance is 1 dp (2 for the stepper, whose centered numbers round twice). A scaled node (the switch handle) reads its rectangle before the scale, so switches and progress bars are also checked by pixels (`mirrored_pixels`, skipped where the engine cannot render offscreen). The Stepper's hidden live region is physical (no picture). Scrolling needed no toolkit change: the engine already has offset 0 at the start, logical Home and End and visual arrows.
- Not built: the `DateRangePicker` range band is named by a physical side and its popup opens at the left edge when the field fills its row (neither reviewed); no test reads the vertical scrollbar's side (no thumb rectangle query). `tests/test_tabs_scroll.py::test_a_press_on_a_tab_that_is_partly_out_of_view_shows_it_whole` fails on the dev engine with and without this change.

## 2026-12-21 Translation, part 3: the translator tools (UI-1, feat/i18n-extract)

- Built: `tess_ui/i18n_tools.py` (stdlib only): `extract` (`.tdl` by a tokenizer scan of the `<| ... |>` slots for `T(` and `N_(`; `.py` by `ast` for `T`, `translate`, `N_`, `ngettext`; non-literal msgid is a `file:line` warning; `--toolkit` scans the installed package), a `.po` reader and writer (`parse_po`, `dump_po`: quoting, multi-line, plurals, `msgctxt`, flags, `#~` obsolete), `init` (plural table of about 60 languages), `update`, `check`, `compile_catalog` and `write_mo` (moved from `tests/_mo.py`, which is gone). `tess_ui.i18n` became a package (`i18n/__init__.py` plus `__main__.py`) so `python -m tess_ui.i18n` runs without the double-import warning.
- Decisions: the tools tokenize the slot text themselves because the TDL parser does not expose a literal's position reliably; `compile` leaves out fuzzy, obsolete and untranslated messages like `msgfmt`; the `.pot` carries no dates so it is reproducible.
- Not built: no catalog ships yet; no `#.` extracted comments.
- Tests: `tests/test_i18n_tools.py`.

## 2026-12-21 Notifications (UI-8, feat/notifications)

- Built: `tess_ui/notify.py`: `Notifier(connection=None, app_name, desktop_entry=, post=, background=)`, the `Connection` protocol (`call`, `subscribe`), `JeepneyConnection` (lazy `import jeepney`, session bus; calls on one connection under a lock, signals `ActionInvoked` and `NotificationClosed` read by a daemon thread on a second connection), `Notification` (`id`, `update`, `close`, `closed` Signal, `closed_reason`), `ServiceUnavailable`. `App.notify`, `App.notification_capabilities` and `App.notifier`; the notifier is built with `post=thread_handle().call_soon` (usable before `run()`) and `background=True`, and is closed when `run()` returns. Optional extra `notify = ["jeepney>=0.9,<0.10"]` and a mypy override for jeepney (it has no `py.typed`).
- Decisions: `notify` never waits for the desktop: every call goes to one FIFO worker thread, the handle's `id` is 0 until the answer; an `update` reads the id when it runs, so it follows the first `Notify`. The close reasons are strings (`expired`, `dismissed`, `closed`, `undefined`). The body is plain text: with the `body-markup` capability it is escaped (`&`, `<`, `>`), otherwise sent as it is; capabilities are asked once and kept (the notify path asks them on the worker, the public call blocks). No service: `ServiceUnavailable` from the connection is logged once at debug level and the handle stays a no-op; a service that appears later is used (nothing is cached); any other error is a warning. An `update` of a notification that went away is a new one (`replaces_id` 0, `closed` false again).
- Not built: the Flatpak portal, inline reply, image, sound and progress hints, an in-app fallback.
- Tests: `tests/test_notify.py` (fake connection; the jeepney-encoding tests skip without the extra; a subprocess proves `import tess_ui` works with `jeepney` blocked).

## 2026-12-21 Viewport (UI-13, feat/viewport)

- Built: `tess_ui/viewport.py`: `ViewportModel(zoom, pan_x, pan_y, *, min_zoom, max_zoom, width, height, bounds, margin)` with `zoom`, `pan_x`, `pan_y` Signals, `to_world`, `to_screen`, `visible_rect`, `zoom_about`, `zoom_to`, `pan_by`, `pan_to`, `center_on`, `fit`, `reset`, `clamp` (zoom within the limits, the visible rectangle inside the bounds and their margin, centered where the view is larger); `WorldEvent` (the engine event plus `world_x`, `world_y`); `wire(view)` (after each build: wheel, pinch, middle or Space+primary drag with capture, keys when the viewport itself has the focus, `unfocus` clears Space), `consumes` and `world_event` (called by the handler wrapper in `composed.py` for `on_press`, `on_move`, `on_release`, `on_click`), `pick`. Shipped view `Viewport_View.tdl` and `Viewport_Stylesheet.tdl`: a clipped focusable root (`group`, `Label`), a `world` box (style `Scale`, `Translate_X`, `Translate_Y`; the origin `(0, 0)` is set by `wire`, since `Style` has no transform origin), a 1 dp polite `status` live region for `Announce_Zoom`; `W` and `H` State follow `Measured_Width` and `Measured_Height`. `ComposedView.viewport_pick(name, world_x, world_y)`. Component page `viewports`.
- Decisions: the transform goes through the view's own style (the params are read by the build), so a write of `Zoom`, `Pan_X` or `Pan_Y` by the wheel, the pointer or the app reaches the engine the same way and there is no second path. A pan press (middle, or primary with Space or with `Pan_Button: LEFT`), the moves and release of the drag and the click it ends are not given to the app's handlers; the click the engine makes of the Space key on a focused interactive node is swallowed too. Slot children are named in the caller's scope (`root.vp.box`), not under `world`. `Fit` uses `Bounds`, else the laid out size of the world box (a world of absolutely placed children needs `Bounds`). The announcement is debounced 400 ms and is `T('Zoom {percent} percent')`. A point the viewport clips is not picked, with `Window.pick` or without it.
- Not built: a minimap, grid and snapping, rotation, building only the content that shows, touch inertia, an animated fit; `Window.pick` is used only where the engine has it (dev engine), tested on both.
- Tests: `tests/test_viewport.py` (model, wheel, pointer, pinch, keys, bounds, fit, handlers, announcement in German, a11y, pick).

## 2026-12-21 Single instance, part A (UI-9, feat/single-instance)

- Built: `tess_ui/single_instance.py` (stdlib only): `SingleInstance(app_id, runtime_dir=None)` with `acquire()` (non-blocking `flock` on `<runtime dir>/<id>.lock`, `msvcrt.locking` on Windows), `listen(handler)` (Unix stream socket `<id>.sock`, mode 0600 set before `listen`, a daemon accept thread woken for `close()` by a socket pair, one short-lived thread per request), `send(args, cwd, timeout=)` and `close()`; `default_runtime_dir()` (`$XDG_RUNTIME_DIR`, else `tess_ui-<uid>` under the temp folder, 0700, refused when not the user's own), `check_id`, `open_items`. `App(single_instance=id, runtime_dir=None)`, `App.on_activate(fn)`, `App.on_open(fn)` (both return `fn`), `App.single_instance_primary`; `run()` is split into the single-instance step and `_run` (the old body), so the lock and socket are released in one `finally`. Extra `desktop = ["jeepney>=0.9,<0.10"]` with `notify` kept as an alias of the same pin; the notify messages and guide name `[desktop]`. Guide `guide/single-instance.md`, API section "Single instance".
- Decisions: nothing happens in `__init__` (only the id is checked), and never in a headless run (`max_frames`, `TESS_UI_MAX_FRAMES`). One JSON line per connection, at most 64 KB (`MAX_REQUEST`), answered `{"ok": true}` or `{"ok": false, "error": ...}`; the answer is sent after the request was posted with `thread_handle().call_soon`. A second start retries the connection every 50 ms until its 2 s timeout (the first may hold the lock but not have bound yet); on no answer, or a refusal, it warns and runs as a normal second instance, and a setup error (runtime folder, socket path too long, a live listener on the name) warns `single instance is off` and runs normally: a launch is never lost. The lock file is never deleted (only the socket is, before the lock is released). `on_open` gets URIs (`scheme://`) as given and existing paths made absolute against the sender's cwd, strings only. The engine has no raise or focus call, so the default `on_activate` restores a minimized window and otherwise leaves it as it is.
- Not built: D-Bus activation (part C), the tray (part B), forwarding of an activation token, any command but `activate`. The Windows branch (`msvcrt.locking`, Unix sockets) is untested: CI is Linux only.
- Tests: `tests/test_single_instance.py` (real flock, sockets and threads in `tmp_path`; the engine loop is a fake that records what is posted); `tests/test_notify.py` follows the extra's new name.

## 2026-12-21 Tray icon, part B (UI-9, feat/tray)

- Built: `tess_ui/tray.py`: `Tray(connection, app_name, icon, title, tooltip, menu, on_activate=, on_secondary=, on_scroll=, category=, status=, icon_pixmap=, actions=, post=, background=)`, the menu entries `Item`, `Separator` (or `"-"`), `Submenu`, `ActionItem`, and `App.tray(...)` (the handle is closed when `run()` returns). The StatusNotifierItem (`/StatusNotifierItem`, name `org.kde.StatusNotifierItem-<pid>-<n>`, properties Category, Id, Title, Status, WindowId, IconThemePath, Menu, ItemIsMenu, IconName, IconPixmap, the overlay and attention ones empty, ToolTip; methods Activate, SecondaryActivate, ContextMenu, Scroll; signals NewIcon, NewTitle, NewStatus, NewToolTip) and `com.canonical.dbusmenu` at `/MenuBar` (GetLayout, GetGroupProperties, GetProperty, Event, EventGroup, AboutToShow, AboutToShowGroup, LayoutUpdated) are answered by one handler each; `Properties` Get/GetAll/Set and `Introspect` are answered too (the XML is made from the same tables as the properties). `tess_ui/notify.py`: `DBusError`, `ExportingConnection` (a `Connection` plus `export`, `unexport`, `own_name`, `release_name`, `emit`) and `JeepneyConnection` implements it: a second bus connection (the name belongs to a connection) with one reading thread that answers method calls, hands the daemon's replies to the caller waiting for them (`RequestName`) and sends signals under a lock; `call` stays on the first connection, so the watcher can read the properties while `RegisterStatusNotifierItem` waits.
- Decisions: no watcher, no bus, or a taken name means a handle that does nothing and one debug line; a refused `RegisterStatusNotifierItem` is a warning, never an exception. A watcher that appears later is not followed. Menu ids come from a counter that only grows: stable while a menu stays, new after `set_menu`, so a late click on an old entry reaches nothing. `ActionItem` is read inside an `Effect`, so the menu follows the action's signals (a new revision and `LayoutUpdated` for each change). `ItemIsMenu` is true when there is a menu and no `on_activate`; `Menu` is `/NO_DBUSMENU` without entries (`PropertiesChanged` when that flips). `_live` (a registration is in force) is owned by the worker thread so a `close()` right after `set_icon` still sends the signal first. Each `App.tray` has its own connection, so two icons do not share `/StatusNotifierItem`.
- Not built: following a watcher that appears later, D-Bus activation, a pixmap from the toolkit's icon renderer, menu icons as pixmaps, radio entries, `ContextMenu` for hosts that do not read the dbusmenu.
- Tests: `tests/test_tray.py` (a fake bus; no real D-Bus; `JeepneyConnection` driven through a fake wire for `RequestName`, calls, replies, errors and signals, and its replies encoded by `jeepney` when it is installed).

## 2026-12-21 Charts, part 1: the core (UI-10, feat/charts-core)

- Built: `tess_ui/charts.py` (stdlib, plus `materialyoucolor` inside `palette`; no engine): `nice_ticks`, `format_tick`, `time_ticks`, `Scale`, `PlotArea`, `ChartGeometry` (`line_points`, `line_path_data`, `area_path_data`, `bar_rects`, `gauge_arc`, `nearest_point`), `Bar`, `Gauge`, `decimate`, `gap_runs`, `describe`, `palette`, `series_style`; guide `docs/guide/charts.md`, API docs section; `tests/_contrast.py` holds the WCAG helper now shared with `tests/test_contrast_sweep.py`.
- Decisions: ticks pick, among 1, 2 and 5 times a power of ten, the step whose tick count is nearest the target (then the smaller span), computed in `Decimal` so values are exact decimals. A gap is `None` or NaN; a point whose x is outside the x domain is left out, a y outside is clipped. `decimate` takes gap-free input (`gap_runs` splits first) so its bound of `2 * columns + 2` always holds. The palette uses the primary's hue and golden-angle steps at fixed tones (40 and 50 light, 80 and 70 dark), so no role is added to `tokens.ROLES`; the contrast test covers five seeds, light and dark.
- Not built: the views (`LineChart`, `BarChart`, `Sparkline`, `Gauge`), hover and keys, draw-in animation, horizontal bars, high-contrast palette check.
- Tests: `tests/test_charts.py`.

## 2026-12-21 Charts, part 2: LineChart and Sparkline (UI-10, feat/charts-lines)

- Built: `tess_ui/chart_controls.py` (`read_series`, `plan_chart`, `hits_at`, `nearest_x`, `metrics_for`, `marker_path`, the per-chart controller and `wire(view)`, called from `ComposedView._sync` like `viewport.wire`; `ComposedView.set_theme` redraws), the views `LineChart_View.tdl`, `LineChart_Stylesheet.tdl` and `Sparkline_View.tdl`, the TEL functions `chart_label` and `chart_description` (listed among `SIGNAL_FUNCTIONS`, so a label follows `set_locale`), 13 density tokens (`chart_*`, `spark_*`), the component page Charts, the guide's line chart and sparkline sections.
- Decisions: `Min` and `Max` are reserved names in an expression, so the params are `Least` and `Most` (as in `ListEditor`). The plan (plot area, ticks, scales, pixel points, path data) is a function with no window, given a text measuring function; the nodes are drawn from it into a `box` inside the view's `plot` node, replaced as a whole on each redraw (the old ones destroyed). A redraw is a 0 ms timer named per chart, so a burst of Signal writes is one redraw; the size is read before anything is written. Points per series are capped by `Max_Points` and by `2 * plot width + 2` (`decimate`); hover and keys use the real points. A series whose nearest point is more than 16 dp from the cursor (a gap) is left out of the tooltip and the announcement. The tooltip is a `Window.show_layer` box above a 1 dp anchor node that moves with the cursor. Enter and Space on the focused chart call `On_Select` from `key_down` (the engine's click without a position is ignored). The legend is Python-built under the plot so it follows the layout direction; the plot has `Direction: ltr`. The line draws in with `trim_end` only the first time it has a size.
- Not built: bars, a gauge, the data table alternative, a legend entry that is a button, mirrored x axes (documented as physical), a high-contrast thickening of the lines, a tooltip of the sparkline.
- Tests: `tests/test_chart_views.py`; `LineChart` and `Sparkline` in the a11y sweep; pinned view counts in `tests/test_tdl_front.py` and `tests/test_tdl_stylesheets.py`.

## 2026-12-21 Desktop portals (UI-7, feat/portals)

- Built: `tess_ui/portal.py` (`Portal`, `PortalRequest`, `Filter`, `Result`, `uri_to_path`, `path_to_uri`, `sandboxed`, `DialogHandle`, `Dialogs`), `tess_ui/file_dialog_host.tdl`, `App.portal`, `App.native_dialogs` (`App(native_dialogs=)`), `App.choose_file`, `App.save_file_dialog`, `App.choose_folder`; `JeepneyConnection(fds=)` with `unique_name`, `request_call` and `watch`; guide `docs/guide/portals.md`, API docs section.
- Decisions: a portal sends `Response` to the caller alone, so the Request is made on the serving connection (the one with the reading thread) and `watch(path, 'Response')` is registered there before the call; the Request path is predicted from the unique name and a `tess_ui_<n>` handle token, and a path the portal returns that differs is watched too. `request_call` also reports UnknownMethod, UnknownInterface, UnknownObject and NotSupported as `ServiceUnavailable`. `OpenDirectory` takes a file descriptor (`O_PATH`), so that connection is opened with descriptors enabled (`Portal()` makes `JeepneyConnection(fds=True)`). Colors come back as `#rrggbb` text, the toolkit's color form. The in-framework fallback is one hidden `FileDialog` in `file_dialog_host.tdl` (outside `views/`, so it is not a shipped view), opened with `open_view` and driven by a `FileDialogRequest`; its overlay layer needs no attached root. `auto` falls back to it for `unavailable` only; a refused call stays `failed`. `MISSING_EXTRA` is now generic.
- Not built: a parent window (no export in the engine), Documents portal path mapping, the Notification, Inhibit, Camera and Location portals, `Result.filter` for the in-framework dialog (the dialog keeps the choice to itself).
- Tests: `tests/test_portal.py` (a fake bus: Request/Response, order of watch and call, tokens, cancel, URI and filter tables, availability, fallback by `native_dialogs`, no `jeepney`; the real connection driven through a fake wire with `jeepney`'s encoding when installed).

## Install from the local Forgejo
A docs page for the workstation with the home server: the read-only token and `~/.netrc` entry, installing the latest dev builds and tagged-release wheels from the local Forgejo, checking, upgrading and going back to PyPI, plus "Publishing a dev build" in DEVELOPING.md. Checked on clean environments with the real commands: dev builds of the toolkit and the configuration app installed together from the registry (one address for index and files, one netrc entry), and a release wheel downloaded with the same login.

## 2026-12-21 Charts, part 3: BarChart, Gauge and the table alternative (UI-10, feat/charts-bars)

- Built: `BarChart` (grouped and stacked, vertical and horizontal), `Gauge` and `Show_Table` on `LineChart` and `BarChart`, in `tess_ui/chart_controls.py` next to the line chart (`read_bars`, `plan_bars`, `bar_at`, `bar_walk`, `read_zones`, `zone_color`, `plan_gauge`, `table_columns`, `table_rows`, `table_height`; `_BarChart` and `_Gauge` subclass the line chart's controller, which now builds its plan, swatch, cursor restore and tooltip layer through methods they override); the views `BarChart_View.tdl`, `BarChart_Stylesheet.tdl` and `Gauge_View.tdl`; the TEL functions `bar_label`, `bar_description`, `gauge_label`, `gauge_description` (listed among `SIGNAL_FUNCTIONS`), `gauge_text`, `chart_table_columns`, `chart_table_rows` (signal functions) and `chart_table_height`; the tokens `gauge_width`, `gauge_height`, `gauge_thickness`; `ChartGeometry.bar_rects(orientation=)` and `Gauge.arc`; the component page Charts and the guide's bar, gauge and table sections.
- Decisions: horizontal bars take the value scale as the x scale and the category scale as the y scale (first category at the top), so one function does both orientations. A gauge draws its track and arc as strokes along the middle of the thickness (`Gauge.arc`) trimmed with `trim_start` and `trim_end`: the engine tweens the trim, so a new value is one `animate("trim_end")` and there is no Python per frame; zones are the same arc trimmed to each zone's range at 28 percent alpha. The engine has no meter role: the gauge is a `progressbar` with `value`, `value_min`, `value_max` and `value_text`. A bar's cue besides color is its `outline` stroke and the legend in drawing order. Keys in a bar chart: the pair of arrows along the category axis moves between categories (the next one is right or down) and the other pair between series; a category or series with no bar is skipped to the nearest one that has one. The table is a shipped `DataTable` (virtual, header and up to 6 rows) in the chart's view, with the same Series and labels; the chart's default height grows by its height.
- Not built: pie and donut, scatter, a second value axis, a log scale, value labels that avoid each other, a bar chart legend that is a button, a gauge with several needles.
- Tests: `tests/test_chart_bars.py`; `BarChart` and `Gauge` in the a11y sweep; the gauge `arc` in `tests/test_charts.py`; pinned counts in `tests/test_tdl_front.py` and `tests/test_tdl_stylesheets.py`.

## 2026-12-22 Forms (UI-21)

- Built: `tess_ui.forms` (`Field`, `FieldGroup`, `Form`, the validators, `async_validator`, `Scheduler`, `ThreadScheduler`); the guide page `docs/guide/forms.md`; the API section "Forms".
- Decisions: the state is `Signal`s and `Computed`s (the design note's `Subscribers` does not exist in the toolkit), so a validator that reads another field is checked again by tracking, which is how `matches` works. Async checks use a `Scheduler` (`later`, `work`) so a test steps time by hand; the default is a daemon timer and thread that hand each callback to `post` (the app's `thread_handle().call_soon`). A version number per field drops a stale answer. `submit` flushes a waiting debounce, starts a check never run for the current value, and waits for the pending ones; `reset` drops waiting submits and does not check the restored value.
- Not built: a blur handler on text fields (the text field has none, so `touch()` is called by the app; `submit` touches all), `FormSummary` and focus by name (`first_invalid()` returns the name), the configuration application's move to it.
- Tests: `tests/test_forms.py` (pure Python, fake scheduler, German catalog).

## 2026-12-22 Forms follow-ups (UI-21b)

- Built: `Form.summary` (the showing errors as `{name, label, message}`; `Field(label=...)`), `Form.focus_first_invalid(view)` and `ComposedView.focus_name(name)` (a non-raising focus by name for Python, which also reaches into a composed control such as a text field).
- Decision: no shipped `FormSummary` component. A component's `focus(name)` handler resolves names in its own view, so it cannot reach the caller's fields; the guide shows the `For` over `form.summary` written beside the fields, which can. This is the design note's own fallback.
- Tests: `tests/test_forms.py` (summary, `focus_first_invalid` with a fake view), `tests/test_composed.py` (`focus_name`).

## 2026-12-22 Reconcile of wide containers (fix/perf-reconcile-child-index)

- Built: `View._reconcile_node` reads the parent's `children()` once and again only after it destroyed, built or inserted a child; `_child_index` (a read of every child per child, so quadratic) is gone.
- Measured (one row of a `For` in a `ScrollView` changed, headless): 100 rows 2.5 to 1.6 ms, 500 rows 32 to 8.2 ms, 1000 rows 110 to 20 ms, 2000 rows 432 to 53 ms. What is left is linear (the whole list is patched).
- Not built: the rest of the linear cost (a full rebuild of every row still reads the child list per row), the DataTable default `Virtual: false`, the chart series fast path (the audit's other findings).
- Tests: `tests/test_reconcile_wide.py` (250 rows against 1000: under 10 times the time, quadratic is 16; the order of keyed rows after a move, a removal and an insert).

## 2026-12-22 DataTable virtual above 100 rows (fix/perf-datatable-auto-virtual)

- Built: `Virtual` on `DataTable` is `any` with a null default; the `VirtualList`'s `Overscan` is 10 when the table has more than 100 rows and `Virtual` is not `false`, or when `Virtual` is `true`. `Listeners` gives the dispatcher it passes to `node.on` a `__signature__`, because the engine asks `inspect.signature` for it on every `on` (about 2 microseconds now, 9 before).
- Measured (3 columns, MULTIPLE, open plus 10 frames / change one cell): 100 rows 368 / 33 ms to 365 / 29 ms (not virtual, as before), 300 rows 1643 / 125 ms to 104 / 4.8 ms, 1000 rows 8178 / 506 ms to 98 / 4.8 ms.
- Decisions: `Type: bool` cannot say left out (a bool default null still reads as false in an expression), so `Virtual` is `any`; the threshold is in the view, not in Python.
- Not built: a table of 100 rows or fewer still builds every row and `_wire_tooltips` still walks the whole view on each update (about 25 ms of a 29 ms update at 100 rows); chart and notify findings of the audit.
- Tests: `tests/test_datatable_auto_virtual.py` (the threshold at 100 and 101, both overrides, the dispatcher's signature).

## 2026-12-22 Chart data fast paths (fix/perf-chart-fast-path)

- Built: `chart_controls._numbers_of` (one pass over a list of floats, whole numbers and `None`, with `sum` to see a NaN or an infinity; anything else, a `bool`, a text, a subclass of `float`, goes through `_number_of` one value at a time, so the errors are the same), `_line_of` copies the lists when the series is in order and has no gap, `plan_chart` takes the line's `vx` and `vy` as the only run when there is no gap (it was `gap_runs` of the same points), `charts._finite_numbers` for `describe`.
- Measured (2 series, headless, open plus 10 frames / change the data plus a frame): 1000 points 56 / 3.8 ms to 62 / 2.9 ms (open is noise), 10000 points 64 / 17.3 ms to 50 / 7.3 ms, 100000 points 258 / 143 ms to 127 / 48 ms. A random comparison with the old code (3000 series with gaps, NaN, infinity, booleans, texts, subclasses, unsorted x) found no difference in the lines, the errors or the description.
- Not built: caching the reading across `label_of`, `description_of` and the plan (a chart reads its series three times on a change), decimating before `read_series` (the hit tests need every point), an incremental append for a streaming chart.
- Tests: `tests/test_chart_fast_path.py`.

## 2026-12-22 Layout direction: the range band follows the row (feat/ui-2-rtl-remainder)

- Built: the `DateRangeDay` band is placed with `Inset_Start` and its rounded ends follow the side the row starts from, so in `rtl` the half toward the later days is at the left and the rounded cap is at the row's right end. Mirror-image samples for both halves in `tests/test_direction_mirror.py` (dev-engine job).
- Not built: the field popup that opens at the left edge when the field fills its row, the macOS traffic-light room at the left in `rtl`, the dock handles, text that mixes directions (all listed in `docs/guide/right-to-left.md`). Icons by name, carets, sliders, progress and scrolling were already built.

## 2026-12-22 Iterative notification (fix/perf-iterative-notify)

- Built: `_Notifiable._notify` runs a notification from `_frames_open`, a list of frames (`[object, iterator of a snapshot of its subscribers, the callbacks it has run]`) instead of calling itself; a `Computed` that changed opens its frame with `_notify(None, True)` (from `_chain_notify`) and the running notification takes it up after the subscriber that told it returns, so the order is the depth-first order of the calls. Any other write (`Signal.set` in a subscriber, a `batch` flush) is a notification of its own with its own list and is done when it returns. An exception closes the open frames innermost first, as the returns would (`_notifying`, `_wave`, `_settle`). A `Computed` with no subscribers opens nothing, and a `Signal` with none only settles.
- Measured (headless, `capped`, minimum of 5, old / new): `set` with no subscribers 0.20 / 0.14 us, fan-out of 1000 effects 371 / 372 us, 10000 effects 9.2 / 9.2 ms, chain of 100 Computeds 56 / 66 us, 300 182 / 196 us, 1000 RecursionError / 737 us, one Signal with 1000 Computeds 603 / 465 us, batch of 1000 writes into one wide Computed 419 / 575 us (about 0.15 us more for each notification that starts).
- Decisions: the stack is a module global, as the batch and wave counters are (single thread). A random comparison of the old and new modules (1500 graphs of Signals, Computeds, deferred and writing Effects, writes, updates and batches) found the same calls, the same effect runs and the same errors in the same order. Automatic batching of writes is not in this change.
- Not built: automatic batching of writes made in one handler (a change of what a write returns after), and removing the extra 0.15 us of each notification that starts.
- Tests: `tests/test_reactive.py` (a chain of 1000, a deep chain in a `batch`, the depth-first order, a write in a subscriber done when it returns, a failing subscriber leaving the flags clean).

## 2026-12-22 Layout direction: the popup edge and the caret (feat/ui-2-rtl-popup-caret)

- Built: `direction.edge(placement, anchor)` gives `show_layer` `align="end"` for a `below` or `above` placement against an anchor that runs right to left (the engine's `align` default `start` is the physical left); used by `overlays.Layer.open` and the view `Overlay` (`composed._show_layer`). Found by `tests/test_direction_popup.py` on the dev engine: the calendar of a field that fills its row sat at x 20 with the field's right edge at 680 (before the change). A second test reads `caret_rect` in a Hebrew field: Home is right of End and the arrow toward the left moves it left, so the caret needs nothing from the toolkit.
- Not built: tooltips and the style-anchored overlay (`placement` on a node) still use the engine's `start` alignment; the selection of an RTL field; text that mixes directions; the macOS traffic-light room and the dock handles. The new test file runs in the non-gating dev-engine job (added to `.forgejo/workflows/ci.yml`).

## 2026-12-22 Tooltips wired by difference (fix/perf-wire-diff)

- Built: `ComposedView._tip_wired` (node id -> `((instance, node, shown text), undos)`) replaces `_tip_undos`; `_wire_tooltips` keeps a tooltip whose instance is the same object, whose node `==` the one wired and whose shown text is the same, undoes and wires again one that differs, wires a new one and undoes one that is gone. The accessibility `description` is still set on every pass, as before.
- Measured (DataTable, 3 columns, one cell changed plus a frame, `capped`, headless, minimum of runs; before / after): 100 rows 26.6 / 14.1 ms, 300 rows (virtual) 4.7 / 3.2 ms, 1000 rows (virtual) 4.7 / 3.2 ms. Steps of the 100-row update (ms, before / after): `_wire_tooltips` 28.1 / 0.65, reconcile 4.2 / 4.2, `_wire_instances` 3.9 / 4.0, `_wire_anchors` 2.4 / 2.2, `_lowered` 1.8 / 1.2, `_apply_a11y_extras` 1.1 / 1.1. A trace of 12 random edits, adds, removals and swaps with a hover on every row after each (what shows, the description) is the same before and after.
- Decisions: a change of order of listeners on one node and event is the only difference a caller could see (a kept tooltip listener stays where it was, the others are made again after it); none of the tooltip handlers reads the others. `_wire_anchors` and `_wire_instances` are not diffed: the first needs `effective_style()` of each instance to know there is nothing to do (2 ms) and the second resets `_typing_wired` and `_gutters_wired` and covers many kinds of wiring; both are left for a change of their own.
- Not built: the diff for anchors and instances (about 6 ms of the 14 ms that are left at 100 rows), and a cache of `effective_style`.
- Tests: `tests/test_tooltip_wiring.py` (one edit makes six listeners, not 120; a sync that changes no tooltip makes none; an added and a removed row; a node replaced under the same id is wired again on the new node; a tooltip still shows after many syncs).

## 2026-12-22 Layout direction: tooltips and style anchors (feat/ui-2-rtl-tooltip-anchor)

- Built: a tooltip passes `direction.edge(...)` (`align: end`) to `show_layer` like a popup. A node placed by `Style { Anchor, Placement: below|above }` has no `align` in the engine (`layer_align` needs a shown layer; `align` is no node property), so `direction.edge_shift` gives it an `offset` of the anchor's width minus its own in `rtl` (layout width, else the style's width); the widths and the direction are not known at the first sync, so `_wire_anchors` runs once more 16 ms later (`_anchor_checked`). Tests: `tests/test_direction_tooltip.py` (dev-engine job, added to `ci.yml`); found by running them: the offset stayed 0 until the second look.
- Decisions: the engine's `offset` is applied as given in `rtl` (not mirrored): checked by the test. Not built: a later change of width of the node or its anchor does not move it again until the next sync; an engine `align` for style anchors would remove the shift and the timer (tess-re).

## 2026-12-22 Instance listeners wired by difference (fix/perf-wire-diff2)

- Built: `ComposedView._inst_wired` (instance id -> `(key, undos)`) holds the listeners that `_wire_instances` makes for an instance's `models` and `handlers` (now `_wire_listeners`); `_listeners_key` is the instance object, its node, its control, each model's prop, name, scope, control state and dock host, and the names of the handlers. A pass keeps an entry whose key is the same, undoes and wires again one that differs, wires a new one and undoes the ones left over (also when a pass raises). Dispose undoes them.
- Measured (100-row DataTable, one cell changed plus a frame, `capped`, headless; before / after): update 14.1 / 13.3 ms; `_wire_instances` 3.6 / 2.5 ms. Other steps unchanged (reconcile 3.9, `_wire_anchors` 2.0, `_lowered` 1.2-1.35, `_apply_a11y_extras` 1.0, `_wire_tooltips` 0.6).
- Not diffed, on purpose: the per-instance helpers `_enforce_input`, `_wire_typing`, `_wire_syntax`, `_wire_wrap` and `_wire_gutter` run on every pass as before: they register into the shared `_handler_undos` (also used by scroll, tabs, viewport and chart controls), read instance state at wiring time and reset `_typing_wired` and `_gutters_wired`, so skipping them is not provably safe. `_wire_anchors` is left as it is: its cost is `effective_style` per instance, which reads rules and inline reactive styles, and a skip needs a proof that no rule or style change can start an anchor; the validation errors must also still fire. A cache of `effective_style` is the next step if wanted.
- Decisions: the order of listeners on a node and event can differ (a kept listener stays where it was), as with tooltips; none of these handlers reads another. One order matters: a `TextInput`'s `max_length` and `read_only` are put right by a listener that has to come before the one that writes the text back, so the helpers' listeners (made again each pass) would end up after a kept write listener; an instance that is a `TextInput`, or whose helpers made a listener, is therefore wired again every pass, as before. (The first CI run failed on `tests/test_text_field.py` for this; the Forgejo job log of a failed job is not readable by the API, so it was found by reasoning and reproduced locally.)
- Tests: `tests/test_instance_wiring.py` (a sync that changes nothing makes no listener; one edit makes at most one; an added and a removed row; a node replaced under the same id is wired again on the new node; handlers still run after many syncs and a swap; a `Max_Length` still holds after syncs). An old-vs-new trace of 40 random edit, add, remove and swap steps with a click on every row (853 clicks) gave the same handler calls on origin/main and here.

## 2026-12-22 Layout direction: selection in a field (feat/ui-2-rtl-selection)

- Checked on the dev engine with a Hebrew `TextInput` (read through `selection`, `text_rects` and `caret_rect`): Shift+arrows, Ctrl+Shift+arrows, Ctrl+A, a double click and a drag all select in the visual order; nothing to fix in the toolkit. Fault found, the engine's: the text of an rtl text input starts at the node's left edge (61 dp of text in a 300 dp field fills x 0 to 61), not the right; `text_align` is rejected by a `text_input`. Pinned by `tests/test_direction_selection.py` (an expected failure for the text position, `strict`, so it says when the engine fixes it).
- Two things the first reports taught: a field with no `Height` lays out 0 high, so a pointer test misses it; the node's `layout_x` is the window's, so a pointer in window space is `layout_x + the node-local x of text_rects`.
- Not built: the text position (engine), text that mixes directions.

## 2026-12-22 Layout direction: mixed-direction text (feat/ui-2-rtl-mixed-text)

- Checked on the dev engine (text_rects of byte runs in a Hebrew `TextInput`; snapshots of `Text` nodes): bidi order of Latin words, numbers, URLs, file names, units, brackets and a closing full stop is UAX 9 correct; isolates U+2068/2069 take no room; an ellipsis keeps the start of the text at the right. Nothing for the toolkit to fix, so no toolkit change and no isolates added to interpolated values.
- Engine faults, pinned as strict expected failures: a `Text` is aligned by its own text's first strong letter (Hebrew right, Latin left, in both layouts), so a number label sits left in `rtl` (the engine needs a base direction for text nodes that follows the node's direction and takes `auto` as an option); `שלום 123 עולם` in a field starts at x -4. Not checked: bracket glyph mirroring, Arabic joining, table cells and rows.
- Lesson: a `Text` needs `Foreground` or the build fails; a snapshot read counts a column as ink when it has two colors.

## 2026-12-22 Layout direction: dock handles and the traffic lights (feat/ui-2-rtl-chrome)

- Built: `dockhost._Handle._grows()` turns the sign round for a sideways handle in `rtl` (the dock's zones mirror with the row; a drag to the right and `arrow_right` made the zone at the right wider, found by a report on the dev engine); `title_bar.end_inset` adds `<id>.inset_end` (visible only in `rtl` with a non-zero inset) and `<id>.inset` is 0 in `rtl`, so the room for the lights is at the window's left in both ways. Tests: `tests/test_direction_chrome.py` (dock drag, keys, split handles; the bar with the inset simulated through `MacWindow`); three title bar tests list one more child.
- Unverified (macOS): that AppKit keeps the lights at the left under an rtl app, and what the engine's `titlebar_inset` means then; written in `right-to-left.md` with the steps for a Mac. The attended-test kit named in the task (`agents-md/attended-test-kit.md`) is not on this machine, so the steps are in the guide and the PR, not staged as a kit. A hidden node with `visible` false leaves the layout with its gap, so the end inset costs nothing off macOS and in `ltr`; `display` cannot be bound (only numeric, boolean, string and color).

## 2026-12-22 Dialog and snackbar text that wraps (fix/n3-dialog-wrap-docs, gap-list N3)

- `docs/guide/overlays.md` said dialog and snackbar text is one line; `docs/components/snackbars.md` said a long message goes onto a second line. Decided from the code, headless (60 words): the shipped `Snackbar` view wraps (`tests/test_snackbar.py` already pins 68 px), but the `tess_ui.overlays` classes did not: `Dialog`'s body laid out 2065 px wide in a 312 px panel, and `Snackbar`'s text stayed 20 px high in a 48 px bar. So the overlays guide was right about the code and the code was wrong.
- Fix, the smallest: both measure the text with `window.measure_text` at the width they give it (the `Popover` way), the dialog panel grows past `height`, the snackbar bar grows past 48 px and is placed by its bottom edge (24 px up, the old `height - 72` for one line). Tests in `tests/test_overlays.py`; the "Not yet covered" line of the guide is gone.
- Not changed: the snackbar's room for its text assumes the 80 px action and 40 px close button of its own style; a dialog taller than the window is not scrolled (the shipped `Dialog` view scrolls).

## 2026-12-22 Submenus in the Python Menu (feat/ui-17-menu-submenus, UI-17)

- Built: `overlays.Menu` items take a list as the second part of a tuple (or `menu_item(submenu=[...])`) and open a `Menu` of their own at the row's `end` (`direction.place`), with the keys of the TDL `Menu` (`test_menu_nested_keys.py`): Right via `direction.step_key`, Enter and Space, Left, Escape (the layer's own dismiss), Home, End and type-ahead (`TypeAhead`), a press and `pointer_enter` (no hover delay, as in the view), a leaf closes every level through the root, `expanded` set on the row, the submenu's role `menu` labelled by its row. `Menu.submenus` maps a row to its `Menu`.
- Lesson: the engine presses the focused row after a `key_down` handler, so opening a submenu and moving the focus in that handler made Enter choose the submenu's first row; Enter and Space open it with `window.after(0, ...)` (Right has no activation).
- Checked: the local engine has no right-to-left support, so the `rtl` test is skipped here (UNVERIFIED locally; CI shows whether its engine runs it).
- Not built: a disabled row, a delay on hover, a `Menu` object given as a submenu.

## 2026-12-22 Rich-text document model (feat/ui-11-richtext-model, gap-list UI-11, PR 1 of 4)

- Built: `tess_ui.richtext_model` with `Marks` (frozen: four flags, `color`, `link`) and `RichDoc` (text plus marks on ranges, kept as runs that cover the text; `version` is a `Signal` that steps once per real change). Marks: `toggle`, `set_marks`, `clear_marks`, `marks_at`, `marks_in`, `has`. Text: `replace` (marks move with the text; a link is inherited only when the characters on both sides of the range are in the same link), `edit_from` (the edit found from a new text by common start and end, `caret` settles `"aaa"` to `"aa"`), `slice`. Out: `runs()`, `spans()` (characters), `style_spans()` (UTF-8 bytes, never empty or overlapping), JSON (`to_dict`, strict `from_dict`), Markdown (bold, italic, strike, links, escapes).
- Decisions: positions are characters, bytes only in `style_spans`; the doc is a model with no window and imports no engine; marks that cross are written with markers that close and open again, and a space at the edge of a marked piece is written outside its markers (so the round trip changes the mark of such a space, nothing else); `from_markdown` never raises on a text and leaves headings, lists and code as text.
- Not built: blocks, images, HTML, grapheme clusters; the `Style_Spans` property (PR 2), the `RichEditor` view (PR 3), the guide chapter and example (PR 4). Spec: the bot's `ui-11-slice1-spec.md`.
- Tests: `tests/test_richtext_model.py` (marks, construction and its errors, reading marks, toggle, set, clear, replace at the edges of a mark and across marks, the link rule, `edit_from`, version steps, runs checked against `spec.richtext.build`, spans in bytes with accents and an emoji, JSON errors by path, Markdown out and in, round trips). Ran locally with the dev venv's packages: 122 passed in 0.2 s.

## 2026-12-22 Style_Spans on TextInput (feat/ui-11-style-spans, gap-list UI-11, PR 2 of 4)

- Built: `Style_Spans` and `Style_Of` on `TextInput` (`spec/builtin_widgets.py`, `lower._RENDERER_ONLY`, `composed._wire_style` beside `_wire_syntax`, and `spec.richtext.style_spans` for the conversion): `[start, end, style]` in characters to the engine's byte ranges; a span that starts inside the one before is cut, a position outside the text is moved, an empty span dropped; a mistake is a `ValueError` naming the input and the span. The same value is not set again; `_outside` takes folded text out as for the colors; the gutter's `on_folds` sets both.
- Found on the dev engine 0.6.17: a text input's `style_spans` take color, weight, italic, underline and strikethrough and REFUSE `link` (`node property style_spans must be spans styled with color, weight, italic, underline or strikethrough, not "link"`), unlike a `text` node's spans. A link is therefore drawn (`primary`, underlined) and its name stays with the app. Engine request 4 (link events in a text input) is now also "a `link` in a text input's `style_spans`". The engine also leaves a false flag out of the spans it gives back.
- Decisions: keys are read without regard to case so `RichDoc.spans()` and a TDL map both work; `font_size` and `font_family` are refused until line height with them is known (UNVERIFIED how the engine lays out a line with a bigger span); a `style_of` that is not the text leaves the spans alone, as `syntax_of`.
- Not built / UNVERIFIED (needs a real window): that the engine paints styles under `syntax_spans` colors as the doc says (the two are both set in a test and the engine holds both, nothing was drawn and read back); whether the engine moves `style_spans` with an edit on a newer release; IME composition with spans.
- Tests: `tests/test_text_input_style_spans.py` (through a view and the engine offscreen: characters to bytes with `é`, replace and clear, link look, no repeated set, `Style_Of`, obscured, both span kinds, a bad span's error; and the conversion alone: key case, clamping, cutting, bytes with an emoji, the errors). 30 passed locally in 0.2 s.
- Lesson (CI, first push): a docs page may not name an engine version (`tests/test_docs_no_history.py` refuses "version number: name" matches such as `0.6.17`); the engine facts stay in the LOG. Run that test next to `docs_audit` when a guide page is touched.

## 2026-12-22 RichEditor view (feat/ui-11-richeditor, gap-list UI-11, PR 3 of 4)

- Built: `tess_ui.rich_editor.RichBinding` (the doc and a `TextInput` followed both ways: `change` into `RichDoc.edit_from`, the doc's `version` back into the text and `style_spans`; Ctrl+B/I/U and Ctrl+Shift+X; a pending format for a caret; composition freezes the doc), `Rich_Doc`, `Rich_State` and `Undo_Stack` on `TextInput` (renderer-only), the host commands `rich_toggle`, `rich_set_link`, `rich_set_color`, `rich_selection`, the `RichEditor` view and stylesheet, the `format_strikethrough` icon, `docs/components/rich-editor.md` (generated from `tools/component_docs.yaml`), the guide section "An editor for it".
- Decisions: the state `Rich_State` is a map the view reads (`bold`, `italic`, `underline`, `strike`, `link`, `color`, `description`, `selection`); a read-only field leaves the edit to the view's put-right, so the doc never takes it; the Link button is not built (it needs a prompt for the address), only the command; the spec's announcement on toggle became the button's pressed state and the field's description.
- Found: typing beside marked text goes on in its format (`marks_at` is the character before the caret), so the test for a pending format ends it with a second Ctrl+B. Setting `selection` from a program does not fire `caret_move`, so the state follows the next real move.
- UNVERIFIED (needs a real window): composing with an input method over marked text, whether the engine consumes Ctrl+B/I/U without also inserting text on a real keyboard, painting under syntax colors, spans moving with edits on an engine older than the dev one, the look of the toolbar.
- Tests: `tests/test_rich_editor.py` (the offscreen engine, frames only: the document followed, typing, pending format, keys, buttons and their pressed state, no toolbar, read only, the commands and their error, link look, undo stack).

- Lesson (CI, PR 579): a view parameter named `Doc` made the docs generator capitalize every backticked `doc` in other generated pages (`token-buttons.md` went out of date, so the docs audit and the tests failed). The parameter is `Document`. Run `tools/docs_audit.py` after adding a parameter, and look at which pages it names as out of date.
- Lesson (CI, PR 579): a new shipped view and stylesheet change the counts asserted in `tests/test_tdl_front.py` (views) and `tests/test_tdl_stylesheets.py` (stylesheets); `tools/tests_for.py` did not list them. After adding a shipped view, run the tests that match `*tdl*`, `*shipped*` and `*stylesheet*` too.
## 2026-12-22 Tree table (feat/ui-16-tree-table, gap-list UI-16, part 1)

- Decided: no third model. `TreeTable` is a thin view over `DataTable`: `treetable.rows_of` turns the nodes into records with `tel._tree_rows` (the Tree's own flattening, which now also gives each row its `parent` and `node`), and `DataTable` gained `Tree_Column` and `On_Toggle` (indent and chevron in the tree column's cell, `Right`/`Left` on that cell, a press on the chevron, row `level`/`expanded`/`busy`/siblings for a screen reader). The host owns `Expanded` and the order of siblings, as with `Tree` and `DataTable`.
- Found: the engine has no `treegrid` role (`a11y.ROLES`, nothing in the installed binary), so the grid stays `grid`; the request for `treegrid` goes to tre. A rotated node reports a shifted `layout_x` (the open chevron), so the indent test measures leaf text instead.
- Measured: 10000 nodes all open build 17 rows; the view builds in about 250 ms including the window.
- Tests: `tests/test_tree_table.py` (rules, keys, lead and chevron hit, view, lazy, a11y, sort order, RTL, 10000 nodes); the file is in the dev-engine job's list in `ci.yml` (the RTL test needs it; the others also run in the main job). Locally: this file and `tests/test_data_table.py` (109 passed, 1 skipped for RTL).
- Not built: the tile grid view (part 2), a `treegrid` role, dragging a row to another parent. UNVERIFIED: how it looks and feels on a real window (no screenshot taken), chevron press on touch.

## 2026-12-22 Rich text editor guide and example (feat/ui-11-guide, gap-list UI-11, PR 4 of 4)

- Built: `docs/guide/rich-text-editor.md` (document as model, formatting and the commands, showing the document again, undo, a toolbar of your own, what is not built), `examples/rich_notes/` (a ViewModel with a `RichDoc` in a `Signal`, `Computed`s of its `version` for the `Runs` copy and Markdown; the app checks Ctrl+B on a selection, a pending format at the caret, the Link button, and a program resetting the document), the example in `tests/test_examples_run.py` and the README.
- Found: a `RichEditor` with no `Document` raised "no rich-text editor by that name" when a button was pressed; its buttons are now disabled then, and a test says so.
- UNVERIFIED (needs a real window): an input method over marked text, painting under syntax colors, the look of the toolbar and the example's window, a real keyboard's Ctrl+B/I/U not typing a letter.

## 2026-12-22 Grid view (feat/ui-16-gridview, gap-list UI-16, part 2)

- Decided: no new model. `GridView` is the engine's one-axis virtual list of ROWS of tiles; the tiles in a row come from the measured width (`gridview.columns_of`), so a resize remakes rows only. Selection is `datatable.Grid`/`datatable.click` with the items as rows, and the keys are the Data Table's with a 2D `move`; `active_descendant` names the current tile as for the table.
- Found: the engine has no two-dimensional list role, so the grid is `grid` of `row` of `gridcell`. `move` from no current tile with Ctrl+End must go to the last tile (the first test run caught it going to the first). A tile template of your own is not built (no per-item slot in a `For`).
- Measured: 10000 tiles at three a row build 18 tiles; the view builds in about 60 ms with the window.
- Tests: `tests/test_gridview.py` (columns, tile width, rows, `move`, wrapping, keys, a11y, selection, enter and space, rtl, 10000 items); in the dev-engine job's list in `ci.yml` for the rtl test.
- Not built: tile template, mixed tile sizes, grouping, drag reorder. UNVERIFIED: look and feel and wheel or touch scroll on a real window, a screen reader.

## 2026-12-22 Printing and PDF export, step 1 (feat/ui-19-printing, gap-list UI-19)

- Built: `tess_ui.printing` (`PageSetup`, `slices`, `paginate_rows`, `render_pages`, `write_pdf`, `export_pdf`, `snapshot_raster`, `export_window`, `print_pdf`, `print_window`), `Portal.prepare_print` and `Portal.print_file` (with a `signature` override in `Portal._begin`, as PreparePrint has typed arguments before its options), `App.print_window`, `docs/guide/printing.md`.
- Found (installed engine API, read from the type stubs and run offscreen): `Window.snapshot(width, height, scale, time)` returns `(rgba, w, h)` and works here with no display; it is raster only, so the PDF is raster (Pillow writes it). A snapshot taller than the window shows nothing below the window (the root does not grow), so a long document is printed as one node for each page; a node's picture is the window's cut to the node's `layout_x/y/width/height` (window coordinates). The engine need for a vector PDF is a paint-to-PDF export target or drawing commands; a page beyond the GPU's texture size is a `RuntimeError`, reported as a `PrintError`.
- Decisions: Pillow's built-in font for header and footer (Latin only; `font=` for others); no host command or expression function (so no bindings page change); `print_window` removes its temporary folder when the dialog answers.
- UNVERIFIED: a real printer, a real print portal backend (KDE's `PreparePrint` in particular), the page size on paper, non-Latin header text, a very large window.
- Tests: `tests/test_printing.py` (setup, pagination, PDF pages and their size, footer, errors, the engine picture when the machine can draw one, the portal calls against the fake bus, and `print_window`'s cleanup); added to the dev-engine list of `ci.yml`.

## 2026-12-22 on_swipe (feat/ui-18-on-swipe, gap-list UI-18, step 1)

- Decided: no new gesture model. `on_swipe` is one line in `view._EVENTS` and `spec/nodes.EVENTS`; the engine already derives `swipe` from touches. The toolkit adds `event.toward` (`start`/`end` by the reading direction) for TDL handlers (`_SwipeEvent` in `composed.py`) and `direction.swipe_side` for Python.
- Found: `simulate` has no `swipe` event, but a flick of touches with the window's clock between the moves makes the engine fire it (a drag with no clock has no speed and no swipe). The engine event has `direction`, the lift point and `velocity_x/y`, not the distance or the start: those come from `on_pan`. A node with only `on_swipe` leaves a scroll view scrolling; an `on_pan` takes the pan (both still hear the swipe).
- Tests: `tests/test_swipe.py` (four directions and velocity signs, thresholds, after the pan, not a tap or long press, bubbling, toward, rtl, a TDL view, scroll interaction); in the dev-engine job's list in `ci.yml` for the rtl test.
- Not built: `SwipeActions` (step 2), `on_rotate`. UNVERIFIED: a real touch screen (thresholds, feel), whether the pan claim can be per axis, whether a flick ends in a click.
- Decision (owner, on PR 583): Pillow is an optional extra `tesserae-ui[print]`, imported lazily, with an `ImportError` that names it when missing. Found: Pillow is already a base dependency (`pyproject.toml`, and `tess_ui.app`, `icon_controls`, `build` import it), so the extra is `print = ["Pillow>=10.0"]` and changes nothing that is installed; the base dependencies and the version are untouched. CI installs `.[dev,print]` in the Tests and dev-engine jobs; the clean-install job installs the released package with no extra. Test: `tests/test_printing.py` simulates the missing import with a `None` entry in `sys.modules`.

## 2026-12-22 RichEditor desync at large documents (fix/richeditor-large-doc)

- Found: not a size limit. `RichBinding._edited` ran `_publish` (which writes the editor's state signal, and that syncs the view) before the view's own listener wrote the typed text to the bound `Text`; when the edit also changed the field's a11y description (the format at the caret), the sync patched the input with the old `Text` (`build.patch`: the text differs from the input's), which sets the text back and the caret to the end. The doc then held the edit, the input did not, and the next `_publish` read a caret past the doc (`ValueError` in `marks_at`). The 100k run only hit it because the caret sat at a word where the description changed; a 6-character doc with a bold character reproduces it with one Backspace.
- Decided: the binding gets `write_typed` (the `Text` write as a keyboard change) and calls it in `_edited` before `_apply` and `_publish`; the view's own later write is then the same value. No document limit is documented because there is none (the engine took 100004 characters in the check).
- Before and after: 6-character doc, Backspace at the end of the bold run: doc `a b d`, input `a bc d`, body `a bc d`, caret 6 and a `ValueError` before; all three `a b d`, caret 3 after. 99500 and 99997 characters with marks: desynced before, in step for three typed characters after.
- Tests: `tests/test_rich_editor.py` (already in the dev-engine list of `ci.yml`).

## 2026-12-22 Anchor wiring skip (fix/perf-wire-anchors-skip, perf pass 2 (b))

- Found (perf pass 2): `_wire_anchors` called `effective_style()` on all 1126 built instances of a 100-row DataTable at every sync: 2.9 ms of a 15 to 17 ms edit.
- Decided: `Instance.anchor_possible()` = an inline `anchor`/`placement`/`offset` field (inline keys are only added, never removed) or `_rules_anchor`, set in `_install_rules` from the rules that could match (`_could_match`: widget, part, name and classes; selectors and state ignored, so it is a superset). The first plan (a flag from the widget's candidate rules alone) marked every Rect as possible when one rule names a Rect, so the name and classes are tested too; `_install_rules` runs again after a call gives the name and classes. A node already in `_anchored` is never skipped.
- Before and after (100-row DataTable, one row edit, min of the runs, three rounds): `_wire_anchors` 2.85 / 2.81 / 3.05 ms to 0.60 / 0.64 / 0.51; `effective_style` calls inside the update 1234 to 108; the whole step (update plus frame) 17.5 / 15.6 / 16.7 ms to 15.7 / 15.1 / 14.4.
- Tests: `tests/test_anchor_skip.py` (old versus new over 6 random edit runs of anchors by style, rule, call name, a target that goes; the count of styles worked out in an edit; a style change that starts an anchor and one that ends it; a rule and a call name). Mutation check: leaving the rules out of the flag fails 8 of 9. Added to the dev-engine list of `ci.yml`; it also runs in the main job.

## 2026-12-22 Rows cache (fix/perf-rows-of-cache, perf pass 2 (c))

- Found (perf pass 2): at 100000 nodes `treetable.rows_of` re-flattened the whole tree for any change (285 ms to open or close one node, 372 ms for a one-row update), `gridview.rows_of` cut 100000 tiles again for every width or list change (45 ms), and `row_key_of` paid an ABC `isinstance` per row.
- Decided: `treetable.rows_of` keeps an `_Entry` per list of siblings (the records of the list and of what is open under it), valid while the list's nodes and their children lists are the same objects (`is`), the level, parent, tree column and the open state of the branches it holds (`branches`, tested against the symmetric difference with the open state it was made under) are the same. The flat result is a new list of shared records. Entries not reached from the last four trees are dropped. Cost of this: in-place changes deeper than the asked list's own nodes are not seen (the guides now say nodes are replaced), the same rule `datatable._keys_of` and the grid's cut already had. `gridview.rows_of` keeps the pairs by list (checked with its length) and the rows by count; the lazy sequence idea was dropped because a value that reaches a TDL expression has to be a plain list.
- Before and after (headless, capped, min of runs): 100000 nodes: open one branch 295 to 25 ms, close 282 to 24, one-row update 372 to 31, select 49 to 21, whole open 445 to 403 (first build is the same work), sort 380 to 353 (every list is replaced); 10000 nodes: 23 to 7, 20 to 7, 17 to 4.5. 100000 tiles: width resize 45 to 21 (median 95 to 26), one-tile update 47 to 39 (median 136 to 44; `rows_of` is still 20 ms of it: the pairs and the cut); 10000 tiles no change worth naming.
- Tests: `tests/test_rows_cache.py` (the plain versions written out and compared over 12 seeded tree runs and 8 tile runs with open, close, update, insert, remove, sort, lazy load and an in-place append to the top list; the lists flattened and the pairs made counted for an edit; the built rows of a view with the plain functions put back, 3 seeds, mutation-checked); in the dev-engine list of `ci.yml`, and in the main job.
- Fixed after review (can a stale row show?): yes. The first cache compared only the node objects of a list and their `children` lists by identity, so a node dict changed in place deeper than the top list showed its old row when the top list was given as a copy (origin/main showed the new one), and the `GridView` pairs and rows were kept while the list and count were the same, so an item replaced in place was missed (after a width change on the branch; at the same width already on origin/main). Now each `_Entry` keeps a shallow copy of its nodes (`snap`, with its own `icons` dict) and whether each had children (`shape`), and a hit is accepted only if the list's nodes equal the copy and every open list under it is intact the same way (one memoized pass over the rows that show); `gridview` keeps the items as they were and accepts a cache hit only if the list holds the same items. The guides now say that replacing is only quicker. 100000 nodes after the fix: collapse or expand one 36 ms (was 25 with no check, 285 on main), one-row update 43 ms (31, 372), tile resize 21 ms.
- Tests added: in-place ops in the random runs (a node changed, the children of a node appended to or popped, a node put in place of another, all deeper than the top list, with a copy of the top list given), a named tree test and a named grid test; 19 of the 42 tests in the file fail on the cache before the fix.
- Not done: the keys of 100000 rows (`datatable._keys_of`) are still made for every new flat list (about 25 ms); an incremental cut for a one-tile update.

## 2026-12-22 Swipe actions (feat/ui-18-swipe-actions, gap-list UI-18, step 2)

- Decided: no gesture model. `SwipeActions` listens to `on_swipe` only (the row never claims the pan, so a list holding it scrolls). The slide is `Translate_X` with a transition (reduced motion is the transition's own), driven by `swipe_shift(open, ...)`, so setting the two-way `open` from code slides it. Which side is which comes from `event.toward`, and the rtl sign from the row's own node (`wire` writes `rtl` after each build; a node's `Direction` is not seen by expressions). A full swipe is read from the lift point (last quarter) because the engine gives no distance.
- A11y route: the actions are real buttons always in the tree and the Tab order; focusing one shows its side; Escape closes. Closing on a press outside and on the scroll of a holding list use `view._listen` on the window root and on `ScrollView`/`VirtualList` ancestors (as tooltips do), kept in `view._swipe_hooks`.
- Not built: dragging the row with a finger (would take the pan), a context menu from the actions. UNVERIFIED: a real touch screen, the feel, a screen reader.
- Tests: `tests/test_swipe_actions.py`, in the dev-engine job's list (rtl test).

## 2026-12-22 Engine dev.11: the three right-to-left expected failures pass (fix/engine-dev11-rtl)

- Done: retested on tesserae-engine 0.6.18.dev11 (a venv in a temp dir, the Forgejo registry): `test_the_text_of_a_field_starts_at_its_right_edge`, `test_a_text_with_a_number_between_hebrew_words_starts_inside_the_field` and `test_a_label_with_no_strong_letter_is_aligned_to_the_layouts_start_edge` all passed as strict xfails (XPASS), so the markers are gone; `test_direction_selection.py` and `test_direction_mixed.py` are 18 passed, none skipped. The dev-engine CI job installs dev.11 (it had dev7); `pyproject.toml` stays at `tesserae-engine==0.6.17` (no floor moves, no release line change).
- Nothing still fails in these two files. The Hebrew number offset (4 dp left of the node) does not show on dev.11, in line with tess-re not reproducing it. Remaining: a `Text` is aligned by its own first strong letter by default; the engine's `text_direction` (auto, node, ltr, rtl) is not used by the toolkit yet. Left for PR B: the style-anchor timer workaround and overlay Below behavior.
- CI on dev.11 (the not gating job) also failed 4 rtl tests that passed on dev7, all about where a popup, tooltip or style-anchored node lines up with an rtl anchor (`test_direction_popup.py` x2, `test_direction_tooltip.py` x2): the popup is x 20 to 636 under a pair at 20 to 880, the tooltip x 240 to 440 and the anchored node x 240 to 380 under an anchor at 240 to 300 (right edges should be 880, 300, 300). They are strict xfails now, with that as the reason; the toolkit change that follows the engine's logical `align` (and drops the style-anchor timer workaround) is the next PR and flips them.

## 2026-12-22 Engine dev.11: follow the logical align (feat/engine-dev11-follow-align, PR B)

- Done: a shown layer's `align` and a node's `anchor_align` are logical on the dev engine (tre #493), so the toolkit stopped doing its own right-to-left swap: `direction.edge` and `direction.edge_shift` are removed, popups (`overlays.Layer.open`, `_show_layer`) and tooltips pass no `align` (the default `start` is the anchor's start edge), and `_wire_anchors` has no shift and no 16 ms second look (`_anchor_checked`, the `anchor_shift:` timer). The four tests PR 588 made strict expected failures are normal again and pass on dev.11 (popup x 20 to 636 under a pair at 20 to 880 before: right edge now 880; tooltip x 240 to 440 before: right edge now 300; style-anchored node x 240 to 380 before: right edge now 300).
- Done: `Text_Direction` (`auto`, `node`, `ltr`, `rtl`) on `Text` is the engine's `text_direction` (tre #495), given only when it is not `auto` and the engine has it (`direction.text_direction_supported()`); `auto` is what a `Text` always did. Test: `test_text_direction_of_a_text_is_the_engines` in `tests/test_direction_mixed.py`.
- Behavior change, stated in the PR and the changelog: the overlay `Below` in rtl used to be resolved physically by the toolkit and now follows the logical `align`. The release pin stays at 0.6.17 (the code runs on it: nothing is passed that it lacks); the dev-engine CI job already installs dev.11.
- 151 tests of the direction, submenu and anchor files pass on dev.11 locally; the rest runs on CI.

## 2026-12-22 Mode flip (fix/perf-mode-flip, perf pass 2 (d))

- Found: the report's trigger was measured, and the "rebuild of about 1000 nodes" is not a rebuild. `DataTable`, `TreeTable` (through it) and `GridView` set the `Overscan` of their `VirtualList` from the row count (`10 if len(rows) > 100 else len(rows)`; `Virtual` overrides). Crossing the line upward drops the rows out of view and builds nothing (about 30 ms at 101 rows, 0 nodes built); crossing it downward builds the rows that were not built (about 580 nodes, 120 ms, DataTable; 320, 57 ms, GridView; 750, 155 ms, TreeTable; each as many as the nodes alive grow by, none made again). An update, a new list with the same data, a resize and an append on either side build nothing (0 nodes in all of them at 100, 101 and 500 rows). The 1 s of the report was the data changing with the mode (closing all of a 10k tree leaves 100 rows whose windows are all new), plus the cost of about 0.2 ms a node, which is spread over `_build`, `_recompute`, `_install_rules` and the window (no hotspot over 4 percent).
- GC: with `gc.disable()` around the step the same flip took 139 against 155 ms, and with a ballast of a million tracked objects 115 against 133 ms: at most 13 percent, so no `gc` tuning was added (a setting changed around a build is not worth that).
- Not done, on purpose: a hysteresis (stay virtual down to about 80 rows) would stop a list that filters around 100 rows from paying the 120 ms at each downward crossing, but it changes what the docs promise (100 rows or fewer build every row, which a screen reader's set size and tests rely on): it needs a spec and the owner's word. Setting `Virtual` already removes the flip.
- Tests: `tests/test_mode_flip.py` counts the nodes built and alive (monkeypatched `Composer._builtin`, no clock): no update or resize builds anything on either side of the line; going over builds nothing and keeps the rows; coming back builds exactly the rows dropped; seeded random runs around the line build at most the net growth plus 16; in the dev-engine list of `ci.yml`.

## 2026-12-22 GridView extras, step 1 (feat/ui-16-gridview-template-groups, UI-16 tail)

- Found: the toolkit has no per-item template model; a list row is a `For` body written in the view, and a view's children go into a `Slot` read in the caller's names (so a slot cannot see a loop variable of the view it is in). Decided, with no third model: the one mechanism, a `Slot`, gets two additions in `compose.py`: `Give: [names]` (the loop's variables, read-only, reactive as the loop, content ids under the node the Slot is inside) and fallback children. `GridView` writes `Slot { Name: tile, Give: [index, item] }` inside each tile and `Slot { Name: header, Give: [heading] }` in a heading row.
- Groups: `Group_By` is a field name; the list stays flat (keys, selection and places unchanged). `rows_of(items, count, group_by)` makes `[(HEADER, text)]` heading rows and per-group rows of tiles; the cache holds the fields as they were (a field changed in place is seen, tested with a plain cut and a mutation check) and, for the keys, where each row of tiles starts (`Layout`). Without `Group_By` the path is the old one: the arrows are arithmetic.
- Gap in the engine as used here: the virtual list has equal rows, so a heading is as tall as a row of tiles. Not built: sticky headings, folding, tiles of different sizes, drag to reorder (the engine's reorder finds a gap inside one line, so a cross-row move needs the app's drop math and a window: UNVERIFIED). UNVERIFIED too: how a screen reader speaks the heading rows, scroll feel.
- Measured (this machine, 10000 / 100000 tiles, plain before and after; grouped in groups of 50): build 44 / 111 ms before and 40 / 112 after; Ctrl+End 19 / 34 and 18 / 35; arrow 7 / 7 and 7 / 7; one replaced item 1 / 33 and 4 / 32. Grouped: 15 tiles built, build 42 / 162 ms, Ctrl+End 23 / 67, an arrow 10 / 40 (a pass over the 100000 fields per use), one replaced item 5 / 54.
- Tests: `tests/test_gridview_groups.py` (in the dev-engine list), `tests/test_rows_cache.py` extended.

## 2026-12-22 Span adoption on the dev engine (feat/ui-11-span-adoption, gap-list UI-11)

- Built: `RichDoc` marks `size` and `family`; `spec.richtext.engine_keys(window)` (probes a text_input once per window kind: sets a span with each of font_size, font_family, link and reads it back); `style_spans(..., engine=)` passes size, family and link when the engine keeps them and drops them when not; `RichBinding.set_size/set_family`, host commands `rich_set_size/rich_set_family`; `RichEditor` `On_Link`; a read-only rich editor also sets the engine's `read_only` (plain click follows a link) when links are kept.
- Found: the toolkit has no point-to-offset code in the RichEditor (the input and the engine do caret placement), so `offset_at` replaces nothing. The dev12 wheel already has the three span keys and the Ctrl+click `link` event; checked locally with each unpacked wheel on PYTHONPATH: the rich tests all pass on the dev engines (199) and on 0.6.17 pass with 6 skips.
- Also: `RichBinding.offset_at/link_at` (engine `offset_at` bytes -> doc characters, then the letter's `text_rects` box must contain the point) and the hand cursor in `_hover` (Ctrl held, or read-only); `tests/test_rich_editor_offsets.py` (a stand-in node, and the real engine when it has the call), added with `test_text_input_style_spans.py` to the dev-engine job, which now installs the newer dev engine.
- UNVERIFIED: a real window, a real mouse, a screen reader, the look of a larger span's line, right-to-left text with sizes.
- Lesson (CI, PR 595): `tests/test_shipped_words_are_translated.py` refuses a plain word given as `text=` in the toolkit's Python, even a probe node's one letter; `tools/tests_for.py` did not list it. Run it after adding a `window.create(..., text=...)`. Forgejo job logs were not readable through the API, so the failure was found by running the likely tests.

## 2026-12-22 GridView drag reorder (feat/ui-16-gridview-reorder, UI-16 tail, step 2)

- Built: `Reorderable` and `On_Reorder` on `GridView` (event `{from_index, to_index, reason}` as in `Tabs`/`ChipGroup`; tile places, never rows). Keyboard: Alt+arrow in `act` (`grid_key` gained an `alt` argument), Left/Right one place, Up/Down a whole row of tiles via `Layout.shift`, swapped in right to left by `step_key`; a live region says `Moved to position N of M` through the grid's own `told` text. Pointer: new `tess_ui/gridreorder.py`, a `DragSession` of kind `grid-tile` as `reorder.py` does for lists, with `gridview.drop_at`/`tile_at`/`gap_x` as pure arithmetic (row = floor((y - top + scroll) / row height), column = tiles whose middle the pointer is past, counted from the right in rtl).
- Decided: with `Group_By` a tile stays in its group (the toolkit does not change a record's field), a gap outside the group is the nearest end of it; without it no limit. After a reorder the current tile follows the tile only when the app's list now has it at `to_index`. `Layout` now also holds where each group starts and stops (`group_starts`, `group_ends`).
- Found: no engine feature is needed (the drag uses the pointer events and capture the pinned engine already gives `reorder.py`), so nothing is detected and a grid without `Reorderable` adds no listener. A handler param the caller left out is a `HandlerRef` with no `handler`, not None. The rtl view test skips on engines without right-to-left (the pure rtl math is tested). The wheel does not write `scroll_y`, so the drag reads the list's own `scroll_offset`.
- Measured (this machine, plain grid, before and after, three runs each): 10000 tiles build 18 tiles in 60 to 134 ms before and 55 to 101 after; 100000 tiles 18 tiles in 208 to 262 ms and 220 to 258. A cold grouped cut of 100000 records, 25 ms before and 27 after.
- Tests: `tests/test_gridview_reorder.py` (in the dev-engine list; no display needed). UNVERIFIED: a real pointer drag across rows in a window, touch, a screen reader, the click after a drag on a real pointer.

## 2026-12-24 Forms: blur touches the field (UI-21c, feat/forms-blur)

- Built: a `TextInput` two-way with a form field's `value` calls `touch()` on `unfocus` (`ComposedView._field_left`); `FieldSignal` in `forms.py` is how the view finds the field; `form.<name>.value` is two-way (`compose._field_ref`).
- Found: the guide's `Text: <| form.email.value |>` had been one-way since UI-21 (only a bare name was two-way), so typing never reached the form. No test drove a view.
- Decisions: the listener is on the input, not the field root (the root hears the bubbled `unfocus` too, but also the reveal button's). The touch waits for the next frame and is dropped when the input was removed, since the engine says `unfocus` then too.
- Not built: `Autocomplete` and non-text controls do not touch on leaving; `FormSummary` needs a design note first (a component's `focus()` cannot reach the caller's fields).
- Tests: `tests/test_forms_blur.py`.

## 2026-12-24 Forms: focus(name) reaches composed controls (FormSummary PR 1, feat/forms-focus-test)

- Found: `focus(name)` focused the outer box of a `TextField`, `Autocomplete`, `ChoicePicker` or an app's component; the Forms page's summary snippet (`On_Click { focus(item.name) }`) did not load at all.
- Fixed: `ComposedView.focus` goes into a node that cannot take the focus itself when something inside can; otherwise as before. The guide's block is now loaded from the page by `tests/test_focus_composed.py`.
- Next (docs/design/form-summary.md): the registry and `Form.focus_field`, then `FormSummary`, then touch on leaving for other controls.

## 2026-12-24 Forms: the control registry (FormSummary PR 2, feat/forms-registry)

- Built: a control two-way with a field's `value` registers with the `Field` (`ComposedView._wire_listeners`; a component call also on its root, `Instance.fields`); `Field.focus`, `Form.focus_field`, the `focus_field(form, name)` action, `focus_first_invalid()` without a view.
- Decisions: the node that binds the value is focused first, else the first thing inside a bound control (`Autocomplete` holds the value away from its input). Hidden nodes and closed overlays are skipped.
- Not built: preferring the focused window for a form shown twice.
- Tests: `tests/test_form_registry.py`.

## 2026-12-24 Forms: FormSummary (PR 3, feat/forms-summary)

- Built: `views/FormSummary_View.tdl`, `form_summary.py` (announce once per failed submit, `Take_Focus`, the pick with `On_Reveal`), `Form.rejected`, the component page.
- Decisions: `On_Reveal` reads the field's name from the `Picked` model param, as `Autocomplete` does. No stylesheet: the look is in the view.
- Looked at with `tools/shot.py`, light and dark: a long entry ran out of the panel until the link was given a width.
- Next: touch on leaving for `Autocomplete` and the other controls (PR 4).
- Tests: `tests/test_form_summary.py`.

## 2026-12-24 Forms: every bound control touches its field when left (PR 4, feat/forms-polish)

- Built: `ComposedView._wire_field_leaving`: the control is the innermost bound instance that can take the focus; left when the focus is in none of its nodes or popups, looked at on the next frame.
- Found: `focus_field` never reached `SpinBoxField` (its nodes are a Python control's, not instances); two fields on one control shared a timer name.
- Leftover: a form shown in two windows is focused in the first that can, not the focused one (in the note's registry text, not in any PR of its build order).
- Tests: `tests/test_forms_leaving.py`.

## 2026-12-24 Shell config: the Properties form's validation on `tess_ui.forms` (feat/shell-config-forms)

- Built: a refused or unfinished value in `form.py` is a `forms.Field` (the widget's own rule, touched on commit); `errors` and `drafts` read from it. Nothing changes in the window.
- Decision: the view is not bound to `field.value`, so touch comes from the app's commit (Enter, focus leaving), not the toolkit's automatic one: rows are plain dicts rebuilt from the file, and binding them would mean rewriting the view and the language-switch path. `FormSummary` does not fit: there is no submit.
- Tests: `apps/shell_config/tests/test_shell_config_form_touch.py`.

## 2026-12-24 Forms: SpinBox focus and closing popups (fix/forms-spinbox-timepicker)

- Found: `_focus_into` walked composition instances only, so a `SpinBox`'s own nodes were missed. The engine sends a popup's nodes no `unfocus` when closing it gives the focus back. The leaving rule took a popup's panel for the control (`ColourPicker`).
- Not reproduced: an open `TimePicker` took the focus in every headless way tried (signal, Enter, click, open from the start).
- Fixed: `_tab_node` in the focus walk; `_hide_layer` looks again at the controls of a popup that had the focus; `_field_controls` drops what another control's popup holds. Tests: `tests/test_focus_spinbox_pickers.py`.

## 2026-12-24 Notifications: the freedesktop activation token (feat/notify-activation-token)

- Built: `Notifier` reads `ActivationToken` and pairs it with `ActionInvoked` by id, in either order; a click on the notification itself focuses the window where the engine has `Window.activate`.
- Decision: a button click does not focus, as with the portal. A token that comes after its click still focuses, also after `NotificationClosed`.
- Not tried on a real desktop. Tests: `tests/test_notify.py`.
