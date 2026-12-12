# Extended FABs

*Actions*

## In Material Design 3

An extended FAB is a FAB with a text label, for a main action that an icon alone wouldn't explain.

## In Tesserae

It is the same `Fab` (see Floating action buttons) given a `Label`: 56 tall, as wide as its label, with 16 pixels before the icon and 20
after the text (12 and 16 at compact density, 8 and 12 at dense; 40 and 32 tall). Give no `Icon` for a text-only one.

## How it is built

It is the same view as the [fabs](../components/fabs.md): see there for what it takes and how it looks.

## Using it

```tdl
Container {
  Name: inbox
  Style { Width: 240, Height: 120 }
  Children {
    Fab {
      Label: New
      Icon: add
      Variant: secondary
      Handlers {
        On_Click: create
      }
    }
  }
}
```

## Using it in Python

```python
from tess_ui.widgets import extended_fab

new = extended_fab(app.window, "New", 120, icon="add", variant="primary")
```

## See also

- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
