# Banners

*Communication*

## In Material Design 3

Material Design 3 no longer lists a banner (Material Web keeps tokens for one). A banner is a persistent message in the layout flow at the top of a window or a pane about a condition
that stays true until the user acts: a file changed on disk, the connection is lost. Unlike a snackbar it never goes by itself and it takes room; unlike a dialog it lets the user keep working.

## In Tesserae

`Banner` is a view Tesserae ships (`Banner_View.tdl`, `Banner_Stylesheet.tdl`). It is an ordinary node of the layout, not an overlay: it is as wide as the place it heads, pushes the content below it down
and shrinks it, and takes no room at all while `Open` is false. `Open` is two-way: an action, the dismiss control or Escape writes `false`. It has no timeout.

`Variant` is `info` (`surface_container_low`, `on_surface_variant` text, `primary` actions), `warning` (`tertiary_container`) or `error` (`error_container`); the last two draw text, icon and action labels in their `on_*` role.
The container has square corners and rests at level 1. Severity is never color alone: each variant has its own leading icon (24 dp at default, 20 at compact and dense; `Icon` replaces it, `Show_Icon: false` drops it).
The icon of a warning or an error is named "Warning" or "Error" for a screen reader; the info icon is decorative. `Divider` adds a 1 dp `outline_variant` rule along the bottom edge. In high contrast the container
has a 1 dp `outline` stroke and no shadow (read when the view is built).

`Actions` are at most two text buttons at the end (a third is ignored), each `{Label, Value}` and optionally `{Keep, Disabled}`: the first is the main resolution, the second the alternative. Pressing one writes its
`Value` to `Result` and closes the banner, unless `Keep` is true (a retry that leaves the banner up). `Dismissible` adds an icon button named "Dismiss" and lets Escape close the banner while the focus is inside it;
a dismissed banner sets `Result` to empty, so the caller can tell it from an action. A banner that is not dismissible has no dismiss control and ignores Escape: give it an action that resolves the condition.

The geometry follows the density: a single line is 52, 44 and 36 dp high, with 16, 12 and 8 dp at the sides, 6, 6 and 4 dp above and below, 8, 8 and 4 dp between the parts and buttons of 40, 32 and 28 dp.
The text is `body_medium`, one to three lines (then an ellipsis); every line after the first adds 20 dp. The icon, the actions and the dismiss control sit at the top, centered on the first line. Narrower than 480 dp the
actions (and the dismiss control) move to their own row below the text, at the end; the width is measured. Actions never wrap.

The text is the live region and is in the tree only while the banner shows, so it is announced once when it appears: `info` is a polite `status`; `warning` and `error` are an `alert`, polite. `Decision: true`
says the banner asks for a decision that cannot wait and makes it an assertive `alert` on any variant (the three live settings are three nodes of the view, so changing `Decision` while open announces again).
The container is a `group` named by `Summary` (the text when empty). The banner never takes the focus when it appears and sits in the Tab order at its place in the layout, so Tab from the content above
reaches the first action.

One banner at a time and a queue by severity are the app's: keep the list, show the most severe first (error, then warning, then info, then by age), replace an entry with the same identity, and set the next one when `Open`
goes false (`SnackbarHost` does this for snackbars; there is no `BannerHost`). Not built: that queue, the Alt+Shift+B chord that moves focus to the first action and the return of focus to where it was
after an action (AC-BNR-7; the Tab order is built), the height animation on appear and dismiss (AC-BNR-11: the banner appears and goes in one frame, which is also the reduced-motion behavior), a right-to-left layout
(the toolkit has none yet), the 48 dp touch hit areas, and a high contrast change while the banner is already showing.

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `Banner { ... }`. A file of the same name in your project replaces it.

### `Banner`

A banner (a Tesserae component built on Material 3 roles; Material 3 itself no longer lists one): a persistent message in the layout flow at the top of a window or a pane, about a condition that stays true until the user acts. It is not an overlay: it takes room, the content below moves down and shrinks, and closed it takes none. It never times out. `Variant` is `info` (`surface_container_low`), `warning` (`tertiary_container`) or `Error` (`error_container`); each has an icon that says the severity without color (`Icon` replaces it, `Show_Icon` off drops it). `Actions` are at most two text buttons at the end, each {label, value} and optionally {keep, disabled}: pressing one writes its value to `Result` and closes the banner unless `keep` is true. `Dismissible` adds a close button named "Dismiss" and lets Escape close it from inside; closing by dismissal sets `Result` to empty. `Open` is two-way. The text is the live region: `info` is a polite `status`; `warning` and `Error` are an `alert`, polite unless `Decision` says the banner asks for a decision that cannot wait (then assertive, on any variant). The container is a `Group` named by `Summary` (the text when empty). The banner never takes the focus when it appears. Heights follow the density: 52, 44 and 36 dp for one line, one more line adds 20 dp, three lines at most. Narrower than 480 dp the actions move to their own row below the text, at the end. One banner at a time and a queue by severity are the app's: show the next one when `Open` goes false.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Open` | `bool` | `true` | Whether it is showing; it writes false when an action (without keep) or the dismiss control or Escape closes it. Closed, it takes no room. Two-way: give it a bare reference and the view writes it back. |
| `Variant` | `info` or `warning` or `error` | `info` | The severity: info (a state worth knowing), warning (something may be lost) or error (an operation failed). |
| `Text` | `str` |  | The message, one to three lines. |
| `Summary` | `str` |  | The name of the banner for a screen reader (a short heading such as File changed on disk); the text when empty. |
| `Icon` | `str` |  | A leading icon in place of the variant's (information, alert or error). |
| `Show_Icon` | `bool` | `true` | Whether the leading icon shows. Severity then rests on the text alone: keep it on for a warning or an error. |
| `Actions` | `list` | `[]` | Up to two text buttons, each {label, value} and optionally {keep, disabled}. The first is the main resolution, the second the alternative; more than two are ignored. |
| `Result` | `any` |  | The value of the action last pressed; empty when the banner was dismissed. Two-way: give it a bare reference and the view writes it back. |
| `Dismissible` | `bool` | `false` | A close button named Dismiss at the end, and Escape closes the banner while the focus is in it. |
| `Decision` | `bool` | `false` | The banner asks for a decision that cannot wait (a file changed on disk): an alert that is announced assertively, once. |
| `Divider` | `bool` | `false` | A 1 dp outline_variant rule along the bottom edge. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `shell` (Container), `bar` (Container), `lead` (Container), `icon_box` (Container), `icon` (Icon), `text_box` (Container), `message_urgent` (Text), `message_alert` (Text), `message` (Text), `end` (Container), `action` (Container), `action_text` (Text), `dismiss` (IconButton), `divider` (Container).

Its look is in [`Banner_Stylesheet.tdl`](../stylesheets/banners/banner.md).

## Using it

```tdl
Container {
  Name: editor
  Style { Flex_Direction: vertical, Width: 640, Height: 320 }
  Children {
    Banner {
      Variant: warning
      Summary: File changed on disk
      Text: "settings.tdl was changed by another program."
      Decision: true
      Dismissible: true
      Open: <| changed |>
      Result: <| choice |>
      Actions {
        Item { Label: Reload, Value: reload }
        Item { Label: "Keep mine", Value: keep }
      }
    }
    Container { Name: content, Style { Flex: fill } }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# Banner_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: Banner
    Part: message
    Style { Foreground: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Layout](../guide/layout.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
