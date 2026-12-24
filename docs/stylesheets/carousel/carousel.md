# Carousel_Stylesheet.tdl

The look of Carousel: the item captions in white over a band of the scrim color at 60 percent (white, because no `on_scrim` color role exists yet).

The look of [`Carousel`](../../components/carousel.md) (in [Carousel](../../components/carousel.md)). [How component stylesheets work](../index.md).

## The stylesheet

```tdl
---
TDL: 0.2
Name: Carousel
Tesserae: "0.6"
---
# The look of Carousel: the item captions in white over a band of the scrim color at 60 percent (white, because no `on_scrim` color role exists yet).
Styles {
  Rule { Widget: Carousel, Part: title, Style { Foreground: "#FFFFFF" } }
  Rule { Widget: Carousel, Part: supporting, Style { Foreground: "#FFFFFFCC" } }
}
```

## How it reaches the view

Each rule names `Widget: Carousel` and may add the properties the view declares (a `Variant`, a `Size`, a `Shape`), `Classes`, a node `Name`, a `Part` (one of the view's named nodes) and a `State` (`hovered`, `focused`, `pressed`, `disabled`, `selected`, ...). A rule's values may be expressions over the view's parameters. The most specific rule wins: a `Name`, then the number of properties matched (all the `Classes` count as one more), then a `State`, then the widget alone; a later rule wins a tie. These rules are the lowest layer: your app's stylesheet goes over them, and a node's own `Style` beats every rule for the fields it sets.

## The rules

### `title` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `"#FFFFFF"` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

### `supporting` (Text)

| When | Field | Value | What it does |
| --- | --- | --- | --- |
| always | `Foreground` | `"#FFFFFFCC"` | Its text or glyph color: a theme role, `#RRGGBB`, any CSS color, or a gradient. |

## Changing it

Write a rule of your own; it goes over this file's, field by field:

```tdl
Styles {
  Rule {
    Widget: Carousel
    Part: title
    Style { Foreground: tertiary }
  }
}
```
