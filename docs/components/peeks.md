# Peeks

*Beyond MD3*

## In Material Design 3

Material Design 3 has no peek; the nearest pattern is the bottom sheet with a peek height (a collapsed state that shows only a strip, and a handle that takes a tap or a drag). A peek here is a panel that rests
as a thin tab or sliver at one edge of its place and comes out when the user hovers, clicks or pulls it, without moving what is beside it. Use it for a dock or a drawer that should stay out of the way
and not hide the way back; use a banner or a side sheet for something the user must see, and a menu for a list of choices.

## In Tesserae

`Peek` is a view Tesserae ships (`Peek_View.tdl`, `Peek_Stylesheet.tdl`; the pull is in `tess_ui/peek.py`). Its children are the content of the body. `Slide_From` (`TOP`, `RIGHT`, `BOTTOM`, `LEFT`; `BOTTOM` by default) is the edge of
its place the peek sits on, and the body grows away from that edge to `Depth` dp (240 by default). At rest `Size` dp of the body show (24 by default; at least 1 and below `Depth`) and no content. The peek takes only that sliver in the flow, in
every state: the body is out of the flow and above its siblings (`Z_Index`), so it covers what is beside it and never pushes it. `Length` is how long the peek is along its edge (`100%` by default). The tab with the handle is the far edge of
the body and moves with it; the content sits against the tab and is cut by the body, so no content pixel shows in the sliver.

`Trigger` is one of `HOVER` (the default), `CLICK` and `DRAG`; a list of triggers is a load error. `HOVER`: the pointer resting on the tab for `Enter_Delay` ms (150) opens it, and the pointer off the tab and off the body for `Exit_Delay` ms (300)
closes it; the body stays out while the pointer is on it, and moving back before the delay ends keeps it out. `CLICK`: a click on the tab opens it and the next click closes it; hovering does nothing. `DRAG`: pressing the tab and
moving pulls the body along its axis with no easing and fades the content with it; released with the body at half of `Depth` or more it opens, below that it returns; a press that moves under 4 dp is a click and toggles. A click with `HOVER`
while the pointer is on the tab only opens it (the hover has opened it already).

`Open` is two-way: the peek writes it when a trigger opens or closes the body, and an app, a shortcut or an action sets it to do the same with no pointer. The tab is a `button` named "Expand <Label>" while the peek rests and "Collapse <Label>" while it
is out (`Label` is `panel` unless given), takes the focus in the Tab order, and Enter or Space toggles it with every trigger. The body is a `group` named by `Label`; the content is hidden from assistive technology and takes no pointer while the peek rests.
The handle is hidden from assistive technology and takes no pointer.

`Handle` is `AUTO` (dots for `HOVER`, a bar for `DRAG`, a chevron for `CLICK`), `DOTS`, `BAR`, `CHEVRON` or `NONE`. Dots are a 24 by 8 dp box with three circles of 6 dp at 4, 12 and 20; the bar is 22 by 4 dp; the chevron is 24 by 8 dp, a stroked
wedge that points away from the edge at rest and turns to point at it while the peek is out, on the slide's clock. A handle on a left or right edge is turned upright. It is drawn only when `Size` is 8 dp or more, and nothing is logged when it is not.
It is `on_surface_variant` at `Handle_Opacity` (0.6; a value outside 0 to 1 is a load error naming the key) and 1 while the pointer is on the tab; the opacity does not change while the handle travels. At 0.6 it has at least 3 to 1 against the body
in light, dark and high contrast (the least, light high contrast, is about 3.0: re-check below 0.6).

The body is `surface_container` with square corners and no shadow; high contrast adds a 1 dp `outline` stroke. Slide and content fade run 200 ms on the `standard` easing; `Content_Fade: false` draws the content fully whenever the body is wide
enough to show it. Under reduced motion the end state is there on the next frame. The geometry does not follow the density (the spec gives one value for all three).

Not built: the Frame itself (the ring and body drawn as one contour with fillets, a body that slides out of outside the window, the corner `Slide_From` check that an edge a panel does not touch is an error), `Enter_Shortcut_Mode`, the `Toggle_<Name>` shortcuts and the
`Show`, `Hide` and `Toggle` actions (set `Open` instead), a list of triggers, a chevron that is a filled wedge whose apex moves with the progress (it is a stroked wedge turned by rotation: the apex is on the middle line of the box at the half-way point,
3 dp to the side of it), the handle color from the Frame's border or its fill luminance (it is the role), the "side thickness" half of the handle fit rule, a 48 dp tab for touch, and a right-to-left layout (the toolkit has none yet).
A tab under 24 dp is what `Size` says: keep the keyboard way in (`Open` or the focused tab).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Peek { ... }`. A file of the same name in your project replaces it.

### `Peek`

A peek (a Tesserae component, not Material 3; the nearest pattern is the bottom sheet with a peek height): a panel that rests as a thin tab or sliver at one edge of its place and comes out on hover, click or drag. Rest is `Size` dp of the body (24 by default) with the handle on it and no content; out is `Depth` dp. The reserved space is the sliver in every state: the body is out of the flow, so it covers what is beside it and never pushes it (put the peek last in a container that clips, or over the edge of the content it serves). `Slide_From` is the edge it sits on (TOP, RIGHT, BOTTOM, LEFT) and the body grows away from it; the tab with the handle is the far edge of the body and moves with it. `Trigger` HOVER opens after `Enter_Delay` ms on the tab and closes `Exit_Delay` ms after the pointer has left the tab and the body (the revealed content stays hoverable); CLICK opens on a click on the tab and closes on the next one; DRAG pulls the body along its axis (a press that moves under 4 dp is a click and toggles; released at half the depth or more it opens, below it returns). The tab is a `button` named "Expand <label>" while it rests and "Collapse <label>" while out, so Tab, Enter and Space reach it; the keyboard toggles in every trigger, and a click with the HOVER trigger only opens. `Open` is two-way, so a shortcut or an action opens and closes it without a pointer. The content fades with the slide (`Content_Fade`) and is hidden from assistive technology while the peek rests. `Handle` AUTO draws dots for HOVER, a bar for DRAG and a chevron for CLICK (DOTS, BAR, CHEVRON force one, NONE draws none) in `Handle_Opacity` (0.6), 1 while the pointer is on the tab. Slide, fade and the chevron turn run 200 ms on the `standard` easing; reduced motion puts the body in its end state at once.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Open` | `bool` | `false` | Whether the body is out. The peek writes it when a trigger opens or closes it; set it to open or close the peek without a pointer. Two-way: give it a bare reference and the view writes it back. |
| `Slide_From` | `TOP` or `RIGHT` or `BOTTOM` or `LEFT` | `BOTTOM` | The edge of its place the peek sits on and slides out of; the body grows away from it. |
| `Trigger` | `HOVER` or `CLICK` or `DRAG` | `HOVER` | What brings the body out: the pointer resting on the tab (HOVER), a click on it (CLICK) or pulling it (DRAG). |
| `Size` | `float` | `24` | How many dp of the body show at rest, the tab (at least 1, and below `Depth`). Below 24 dp the tab is below the target size: keep the keyboard way in. |
| `Depth` | `float` | `240` | How many dp of the body show when it is out, along its slide axis (more than `Size`). |
| `Length` | `any` | `100%` | How long the peek is along its edge: dp or a percentage of its place. |
| `Enter_Delay` | `int`, 0 or more | `150` | HOVER: milliseconds the pointer rests on the tab before the body comes out. |
| `Exit_Delay` | `int`, 0 or more | `300` | HOVER: milliseconds the pointer is off the tab and the body before the body goes back. |
| `Handle` | `AUTO` or `DOTS` or `BAR` or `CHEVRON` or `NONE` | `AUTO` | The mark on the tab: AUTO takes dots for HOVER, a bar for DRAG and a chevron for CLICK; NONE draws none. It is drawn only when `Size` is 8 dp or more. |
| `Handle_Opacity` | `float`, 0 to 1 | `0.6` | How strong the handle is at rest, from 0 to 1; the pointer on the tab raises it to 1. Below 0.5 re-check the 3 to 1 contrast. |
| `Content_Fade` | `bool` | `true` | Whether the content fades in and out with the slide; off, the content is fully drawn whenever the body is wide enough to show it. |
| `Label` | `str` |  | What the peek holds, for the name of the tab: Expand <label> while it rests, Collapse <label> while it is out. Left out, it reads panel, in the app's language. |

Children go in the default slot.

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `body` (Container), `content` (Container), `tab` (Container), `handle` (Canvas).

Its look is in [`Peek_Stylesheet.tdl`](../stylesheets/peeks/peek.md).

## Using it

```tdl
Container {
  Name: editor
  Style { Flex_Direction: vertical, Width: 640, Height: 360 }
  Children {
    Container { Name: content, Style { Flex: fill } }
    Peek {
      Name: console
      Label: console
      Slide_From: BOTTOM
      Trigger: CLICK
      Depth: 160
      Open: <| console_open |>
      Children {
        Text { Text: <| output |>, Typography_Role: body_medium }
      }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Peek_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Peek
    Part: body
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Layout](../guide/layout.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
