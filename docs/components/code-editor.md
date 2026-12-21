# Code editor

*Beyond MD3*

## In Material Design 3

Material Design 3 has no code editor. This is a multi-line editor for source text: a gutter of line numbers and fold arrows, a band behind the caret's line, the colors of a language and, for TDL, folding of
the `Name { }` blocks. It is a component to be hosted, so an application can edit text of its own (the configuration application's Editor tab, a standalone editor): the text and its language go in, `On_Change` says
the person changed it, and the commands are named actions. Nothing in it knows what the text is for.

## In Tesserae

`CodeEditor` is a view Tesserae ships (`CodeEditor_View.tdl`, `CodeEditor_Stylesheet.tdl`): a `TextInput` (`Multiline`, with the gutter, the band and the folds of `tess_ui.code_gutter`) over a mind, the `CodeSyntax` widget
(`code_editor_controls.py`), which finds the colors and the foldable blocks with the rules of `tess_ui.code_editor` (what `tess_dl` tokenizes). The look is the `surface` color with 8 pixel corners and 8 pixels of padding.

The contract is its parameters. `Text` is two-way: the person's edits are written to the name it is bound to, and a text the host sets shows. `On_Change` is called after each edit the person makes, with `Text` already holding it; a
text the host sets calls nothing. `Language` is `NONE` (the default: no colors, no folds) or `TDL`. `Wrap` is `NONE` (the default, with a bar sideways) or `WORD`. `Line_Numbers`, `Folding` (it needs Language `TDL`) and
`Highlight_Current_Line` are true by default; `Read_Only` allows selecting and copying but no edit, and the gutter works; `Label` (default `Editor`) is the accessible name; `Typography_Role` (default `body_medium`) is the text's type role.
The text input inside is named `editor`, so `focus('editor')` in the view that holds the component gives it the keyboard.

The colors always follow the text. The blocks that can fold follow it only while it is read without a mistake, so a text with an unclosed brace in it, as while a person types, keeps the blocks of the last text that had none. A text
the host sets is looked at at once; a text being typed is looked at 80 ms after the last key, each key restarting the wait, so a key costs the edit and not the tokenizer. What is folded is the engine's own state (a fold moves with the
edits above it, and is never written to the text): the editor only says which blocks can fold. Ctrl+Shift+[ folds the block the caret is in and Ctrl+Shift+] unfolds it; a press on a fold arrow toggles it.

The commands are handler actions, each taking the `Name` the component has where it is used, and methods of the view: `code_fold(name, line)` and `code_unfold(name, line)` (the block that starts on a line, counted from 1; true when they
did), `code_go_to_line(name, line)` (the caret at the start of the line, the editor scrolled to it and focused, the folds that hide the line unfolded; a line past the end is the last) and `code_toggle_wrap(name)` (it writes the name
`Wrap` is bound to, and returns the new wrap).

Not built: `Tab_Size`, `Insert_Spaces`, `Auto_Close_Pairs`, indent guides, bracket colors, error tooltips and a wavy underline, and the caret and selection as properties (the engine hooks for tab stops and auto-closing pairs are
missing), a find command, the density-dependent type role of the spec (the role is a parameter), and the outlined container of the spec (the look is the surface the configuration application had).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `CodeEditor { ... }`. A file of the same name in your project replaces it.

### `CodeEditor`

The code editor (ux spec Code Editor): a multi-line text editor for source text with a gutter of line numbers and fold arrows, a band behind the caret's line, the colors of a language and, for TDL, folding of the `Name { }` blocks. It is a component to be hosted: the text goes in (`Text`, two-way) with its `Language`, and `On_Change` says the person changed it; nothing in it knows what the text is for. The colors and the foldable blocks are found by the view's mind (`tess_ui.code_editor`): the colors always follow the text, the blocks only while it is read without a mistake (the blocks of the last text that was keep the folds while a brace is open), a text the program sets at once and a text being typed 80 ms after the last key. What is folded is the engine's own state: the editor only says which blocks can fold. Ctrl+Shift+[ folds the block the caret is in and Ctrl+Shift+] unfolds it. Commands for the host to call from a handler: `code_fold(name, line)`, `code_unfold(name, line)`, `code_go_to_line(name, line)` and `code_toggle_wrap(name)`, with `Name` the name this view has where it is used. Not built: `Tab_Size`, `Insert_Spaces`, `Auto_Close_Pairs`, indent guides, bracket colors, error tooltips.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Text` | `str` |  | The text: the person's edits are written to it, and a text the program sets shows. Two-way: give it a bare reference and the view writes it back. |
| `Language` | `NONE` or `TDL` | `NONE` | TDL colors the text and lets its blocks fold; NONE has neither. |
| `Wrap` | `NONE` or `WORD` | `NONE` | WORD wraps a long line at the width of the editor; NONE scrolls sideways. `code_toggle_wrap` writes the name it is bound to. Two-way: give it a bare reference and the view writes it back. |
| `Line_Numbers` | `bool` | `true` | The gutter with the number of each line. |
| `Folding` | `bool` | `true` | An arrow in the gutter on the first line of each block that can fold, and the fold keys; it needs Language TDL. |
| `Highlight_Current_Line` | `bool` | `true` | A band behind the line the caret is on, while the editor has the focus. |
| `Read_Only` | `bool` | `false` | The text can be selected and copied but not changed; the gutter works. |
| `Label` | `str` |  | The editor's accessible name. Left out, it reads Editor, in the app's language. |
| `Typography_Role` | `str` | `body_medium` | The type role of the text and the gutter. |
| `On_Change` | `handler` |  | Called after the person has changed the text, with `Text` already holding it (a text the program sets calls nothing). |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `mind` (CodeSyntax), `editor` (TextInput).

Its look is in [`CodeEditor_Stylesheet.tdl`](../stylesheets/code-editor/code-editor.md).

### `CodeSyntax`

The code editor's mind: it draws nothing. It finds the colors and the foldable blocks of the text and tells the view through the names it is bound to.

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Text` | `str` |  | The text to look at: a change is looked at at once when the program made it, and 80 ms after the last key when the person typed it (`Typed` says which). |
| `Language` | `NONE` or `TDL` | `NONE` | What the text is: `TDL` has colors and blocks that can fold, `NONE` has neither. |
| `Typed` | `int` |  | A number the view raises at each edit the person makes: a change of `Text` with no new number is the program's. |
| `Spans` | `list` |  | Output: written to the name it is bound to. The colors of the text, each `[Start, End, Role]` in characters, found from `Of`. Two-way. |
| `Folds` | `list` |  | Output: written to the name it is bound to. The blocks that can fold, each `[first line, last line]` from 1: those of the last text read without a mistake. Two-way. |
| `Of` | `str` |  | Output: written to the name it is bound to. The text `Spans` and `Folds` were found from. Two-way. |

## Using it

```tdl
Container {
  Name: panel
  Style { Flex_Direction: vertical, Gap: 8, Width: 480, Height: 240, Padding: 16 }
  Children {
    CodeEditor {
      Name: code
      Text: <| source |>
      Language: TDL
      Wrap: <| wrap |>
      On_Change: edited
      Style { Flex: expand_vertical, Width: 100% }
    }
    Button {
      Label: "Go to line 10"
      Handlers { On_Click: "code_go_to_line('code', 10)" }
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# CodeEditor_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: CodeEditor
    Part: editor
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [View Language](../guide/view-language.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
