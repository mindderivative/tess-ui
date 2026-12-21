# Viewports

*Beyond MD3*

## In Material Design 3

Material Design 3 has no pan and zoom surface. The nearest are the scrolling containers (a list, a carousel) that move content along one axis, and the image zoom of the photo apps. A viewport here is a clipped place that
shows a world of its own, drawn at a zoom with its origin panned, for custom drawing, diagrams, maps and node editors. Use a scroll view for content that only scrolls, and a viewport for content a person must be able to
zoom into and move about freely.

## In Tesserae

`Viewport` is a view Tesserae ships (`Viewport_View.tdl`, `Viewport_Stylesheet.tdl`; the wheel, pointer and keys are in `tess_ui/viewport.py`). Its children are the world. They sit in one box drawn with the engine's own transform
(`scale` `Zoom`, `translate` `Pan_X` and `Pan_Y`, about the box's top left corner), and the viewport clips them, so paint, pointer hits, hover and focus follow the transform and no toolkit code maps a point for the world's own nodes.
Size the viewport with its `Style` (it is 100% by 100% by default); the world box is as large as its content, and a world drawn with absolutely positioned children should say its extent with `Bounds`.

`Zoom` (1), `Pan_X` and `Pan_Y` (0) are two-way: the viewport writes them when the wheel, a drag, a pinch or a key changes the view, and an app sets them to move it without a pointer. A zoom the viewport makes is held within `Min_Zoom`
(0.1) and `Max_Zoom` (16). `Bounds` (`{x, y, w, h}`, in world units) keeps the visible rectangle inside it, grown by `Bounds_Margin` on each side; where the view is larger than the bounds on an axis, they are centered. `On_Change` is called after each
change the viewport itself makes, with `event.zoom`, `event.pan_x`, `event.pan_y` and `event.source` (`wheel`, `pinch`, `drag`, `key` or `fit`); a change the app makes is not an interaction and calls nothing.

The wheel zooms about the pointer, so the world point under it stays put (`exp(-delta_y * 0.0015)` for a wheel delta in pixels: about 15 percent for one notch of 100); `Wheel: PAN` moves the world with it instead (Shift turns a vertical wheel
sideways) and Ctrl with the wheel zooms in both. `Pan_Button` says which drag pans: `MIDDLE` (the default) takes the middle button, or the primary button while Space is held; `LEFT` takes the primary button as well, so the content gets no left drag;
`SPACE` takes only Space with the primary button and leaves the middle button to the app. A drag captures the pointer, so it goes on outside the viewport. A pinch zooms about its center. A pan gesture, and the click Space makes of a focused viewport,
are not given to the app's handlers.

A viewport is focusable. While it has the focus itself (not a node inside it) the arrows pan 40 dp, with Shift 160; `+` and `-` zoom by 25 percent about the middle; `0` sets zoom 1 with the origin at the top left corner; `F` fits the content
(`Bounds`, else the world box as laid out) with `Fit_Padding` dp (16) round it; Home puts the center of the content in the middle. A chord with Ctrl, Alt or Meta is the app's. `Fit_On_Open` fits once, as soon as the viewport and its content have a
size. Nothing animates: a fit, a reset and a recenter jump, under reduced motion and without it.

The world's pointer events come to the app as the viewport's own: `On_Press`, `On_Move`, `On_Release` and `On_Click`, written in the call's `Handlers`, have `event.world_x` and `event.world_y` besides the window point (`None` for a click
with no position, such as Enter). In Python, `tess_ui.viewport.ViewportModel` is the same mapping with no window: `to_world`, `to_screen`, `zoom_about`, `zoom_to`, `pan_by`, `center_on`, `fit`, `reset`, `visible_rect`, with `zoom`, `pan_x` and `pan_y` as Signals.
`view.viewport_pick(name, world_x, world_y)` gives the deepest node at a world point (`Window.pick` where the engine has it, else the rectangles of the world's nodes; a point the viewport clips is `None`).

The viewport is a `group` named by `Label` (`Viewport` unless given, in the app's language). `Announce_Zoom` says the zoom, "Zoom 150 percent", through a polite live region 400 ms after the last change, so a turning wheel makes one announcement.
Every pointer action has a key. The world is physical: the viewport is left to right whatever the layout direction, and a drawing is not mirrored. The `surface` ground under the world is the viewport's only look.

Not built: a minimap, a grid or snapping, rotation, building only the content that shows (children are built as given), the inertia of a touch, and animating a fit.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Viewport { ... }`. A file of the same name in your project replaces it.

### `Viewport`

A viewport (a Tesserae component, not Material 3): a pan and zoom surface for custom drawing and node editors. Its children are the world; they sit in a box drawn at `Zoom` with the world's origin at `Pan_X`, `Pan_Y` from the top left corner of the viewport, and the viewport clips them. `Zoom`, `Pan_X` and `Pan_Y` are two-way, so the app can read and set the view; the engine paints, hits and reports the world's nodes through that transform, and `tess_ui.viewport.ViewportModel` does the same sums in Python (`to_world`, `to_screen`, `zoom_about`, `Fit`, `center_on`, `visible_rect`). The wheel zooms about the pointer (`Wheel: PAN` pans with it, and Ctrl with the wheel zooms), a drag with the middle button or with Space held pans (`Pan_Button` says which), a pinch zooms about its center, and while the viewport has the focus the arrows pan 40 dp (Shift 160), `+` and `-` zoom by 25 percent about the center, `0` resets, `F` fits the content and Home centers it. `On_Press`, `On_Move`, `On_Release` and `On_Click` written on the call read `event.world_x` and `event.world_y` besides the window point; a pan gesture is not given to them. The zoom is held within `Min_Zoom` and `Max_Zoom`, and the pan within `Bounds` when it is set. The viewport is a focusable `Group` named by `Label`; `Announce_Zoom` says the zoom politely once it rests. Nothing animates: a fit, a reset and a recenter jump. The world is physical: it is not mirrored in a right-to-left layout.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Zoom` | `float` | `1` | How many dp one world unit is drawn as. The viewport writes it when the wheel, a pinch or a key changes it; set it to zoom without a pointer. It is held within `Min_Zoom` and `Max_Zoom` by the viewport's own changes. Two-way: give it a bare reference and the view writes it back. |
| `Pan_X` | `float` | `0` | Where the world's origin is drawn, dp from the left edge of the viewport. Written by a pan; set it to move the world. Two-way: give it a bare reference and the view writes it back. |
| `Pan_Y` | `float` | `0` | Where the world's origin is drawn, dp from the top edge of the viewport. Two-way: give it a bare reference and the view writes it back. |
| `Min_Zoom` | `float`, 0.001 or more | `0.1` | The least the viewport zooms out to. |
| `Max_Zoom` | `float`, 0.001 or more | `16` | The most the viewport zooms in to. |
| `Wheel` | `ZOOM` or `PAN` | `ZOOM` | What the wheel does: ZOOM zooms about the pointer; PAN moves the world (Shift turns a vertical wheel sideways). Ctrl with the wheel zooms in both. |
| `Pan_Button` | `MIDDLE` or `LEFT` or `SPACE` | `MIDDLE` | Which drag pans: MIDDLE takes the middle button, or the primary button with Space held; LEFT takes the primary button alone as well (the content then gets no left drag); SPACE takes only Space with the primary button. |
| `Fit_On_Open` | `bool` | `false` | Fit the content to the viewport once, as soon as the viewport and the content have a size. |
| `Fit_Padding` | `float`, 0 or more | `16` | How many dp a fit leaves round the content. |
| `Bounds` | `any` |  | The world rectangle the view must stay in, {x, y, w, h}; also what a fit and Home use as the content. Left out, the pan is free and the content is the world box as laid out. |
| `Bounds_Margin` | `float`, 0 or more | `0` | How many world units past `Bounds` the view may go on each side. |
| `Label` | `str` |  | What the viewport shows, for its accessible name. Left out, it reads Viewport, in the app's language. |
| `Disabled` | `bool` | `false` | Dimmed to the disabled look and out of the Tab order: the wheel, the pointer and the keys no longer change the view, and the world's own nodes are disabled too. |
| `Announce_Zoom` | `bool` | `false` | Say the zoom (Zoom 150 percent) politely once it has rested for a moment, for a screen reader. |
| `On_Change` | `handler` |  | Called after the wheel, a pinch, a drag or a key changed the zoom or the pan, with `event.zoom`, `event.pan_x`, `event.pan_y` and `event.source` (wheel, pinch, drag, key or fit). |

Children go in the default slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `world` (Container), `status` (Container).

Its look is in [`Viewport_Stylesheet.tdl`](../stylesheets/viewports/viewport.md).

## Using it

```tdl
Container {
  Name: editor
  Style { Flex_Direction: vertical, Width: 640, Height: 400 }
  Children {
    Viewport {
      Name: canvas
      Label: Floor plan
      Zoom: <| zoom |>
      Pan_X: <| pan_x |>
      Pan_Y: <| pan_y |>
      Max_Zoom: 8
      Bounds: <| {'x': 0, 'y': 0, 'w': 1200, 'h': 800} |>
      Announce_Zoom: true
      On_Change: "zoomed(event.zoom)"
      Handlers {
        On_Press { Call { Action: "place", Args: [<| event.world_x |>, <| event.world_y |>] } }
      }
      Children {
        Container { Name: room, Style { Position: absolute, Left: 100, Top: 100, Width: 400, Height: 300, Background: surface_container } }
      }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Viewport_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Viewport
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Gestures](../guide/gestures.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
