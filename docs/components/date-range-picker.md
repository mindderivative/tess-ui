# Date range picker

*Selection and input*

## In Material Design 3

Material Design 3 has a date range picker as a modal dialog with the range as a band between two filled circles. This is the docked form for a desktop form: a pair of date fields and a popup calendar with one or
two months, the range band, an optional column of quick ranges and a typed mode, built on the same rules as the [date picker](date-pickers.md).

## In Tesserae

`DateRangePicker` is a view Tesserae ships (`DateRangePicker_View.tdl`, `DateRangePicker_Stylesheet.tdl`) with a day view, `DateRangeDay` (`DateRangeDay_View.tdl`), and a mind, the `DateRange` widget
(`daterange_controls.py`), over the rules in `tess_ui/daterange.py`, which hold the selection, the limits, the keys and the typed checks with no window. `Start` and `End` are text, `year-month-day` ("2026-03-05",
or empty for none), two-way, both set or both empty; code that sets only one of them, or an end before the start, is ignored with one warning. `Earliest` and `Latest` (the spec's `Min` and `Max`, which TDL reserves
as names) are the first and last day that can be chosen, `Max_Span_Days` the most days a range may hold (both ends counted: 3 March to 9 March is 7), `Presets` a comma separated list of `TODAY`, `LAST_7_DAYS`,
`LAST_30_DAYS` and `THIS_MONTH` in the order written (an unknown name is ignored with one warning), `First_Day_Of_Week` is `MONDAY` (the default), `SUNDAY` or `SATURDAY`, `Required` makes two empty fields an error, `Label`
names the pair and `On_Change` is called once for each completed change.

The pair is a Start field, an en dash, an End field and a calendar button; the fields take `####-##-##` and are as high as the control height of the density (40, 32 and 28 dp), and stack with no dash when the
room is narrower than two fields. Alt+Down in a field, or the button, opens the popup under the pair, above it when there is no room. It is a flyout of `surface_container_high` with 16 dp corners at elevation 3, with the
day pitch equal to the control height: two months of 7 pitches side by side (616, 488 and 420 dp wide at default, compact and dense, 352, 280 and 240 high) when the window less 24 dp on each side holds them
(664 dp at default; 816 with presets), else one (312, 248 and 212 dp). Days of the neighboring month are blank cells, so a day is never drawn twice; the previous and next buttons move both months by one. The presets are a
column of text buttons before the months (above them, wrapping, in one panel), each described by its range, and disabled, with the reason, when it breaks a limit.

The first day chosen is a draft: it sets the start and clears the end; the second sets the end, commits and closes; a second day before the start swaps them; the same day twice is a one-day range; a day after a complete range starts a
new draft. Opened from the End field with a start, the end is chosen next. Escape, a press outside and the window losing the focus close without writing and drop the draft. While the end is to choose the band previews up to
the day under the pointer, else the day the keyboard is on, with a dashed bar and an outline on the day it ends on. A range is a `primary` circle on the start and the end day, a `surface_container_highest` band between with a 2 dp
`primary` bar along its bottom edge (rounded at the first and last day of a row and of a month), so it is never carried by color alone; a one-day range is the circle only. Days outside `Earliest` and `Latest`, and while the end is
to choose those more than `Max_Span_Days` from the start, are disabled and skipped by the keys.

The calendar is one Tab stop for both months and keeps the keyboard focus: Left and Right (a day), Up and Down (a week), Home and End (the first and last day of the week), Page Up and Page Down (a month, with
Shift a year, the same day number else the last day) move across the border between the months and shift both when they leave the outer one; Enter and Space choose. The day with the keyboard is the calendar's active descendant and
has a 3 dp `secondary` ring over the band. The initial focus is the start day, else today, else the nearest enabled day.

The typed fields are checked when Enter is pressed or the keyboard leaves the pair (not while it moves from one field to the other), and on every change after an error: the message is one line under the pair and only the field
changed last is in error ("End date must be on or after the start date 2026-03-05", "The period is at most 7 days", "Enter a date as year-month-day between 2026-03-01 and 2026-03-31", "Enter an end date, or clear both dates",
"Enter a start and an end date"); a valid pair commits. Both fields empty is a valid empty range unless `Required`.

For assistive technology the pair is a `group`, the fields are `textbox` named "Start date" and "End date" described by "Year-month-day, for example 2026-03-03", the button is "Choose dates", the popup is a non-modal
`dialog` named "Choose date range", each month is a `grid` named by its title with `columnheader` weekdays and a `row` per week, and each real day is a `gridcell` named by its full date and ", range start", ", range end" or
", in range" (only the start and the end are selected; today is `current: date`; a disabled day is described by "Outside the allowed dates" or "More than 7 days from the start"). A polite live region says "Start date March 3,
choose an end date", "March 3 to March 9, 7 days", "March 3, 1 day", "Date range cleared" and the new titles once ("April 2026 and May 2026"); typing says nothing. The calendar button, "Previous month" and "Next month"
have tooltips; the days and the fields have none.

Not built: the touch pitch of 48 dp, a right-to-left layout, month and weekday names of another locale, a focus ring offset 2 dp outside the day (it is drawn inside the cell), the Tab wrap inside the popup (Tab goes on
to the next control of the window), and the window edge margin of 24 dp on the popup (the engine keeps it in the window).

## How it is built

A view Tesserae ships is a `<Name>_View.tdl` (what it takes and what it is made of) with a `<Name>_Stylesheet.tdl` (how it looks). Use it by name: `DateRangePicker { ... }`. A file of the same name in your project replaces it.

### `DateRangePicker`

The Material 3 date range picker as a docked field pair (ux spec Date Range Picker): a Start field, an en dash, an End field and a calendar button; the popup under the pair has one or two months side by side, an optional column of quick ranges and the range as a band between the start and the end day. `Start` and `End` are two-way text, `year-month-day` ("2026-03-05", empty for none); they are both set or both empty, and a completed change writes them: the second day chosen, a quick range or a valid typed pair (a day typed in a field is checked when Enter is pressed or the keyboard leaves the pair, and again on every change after an error; the message is one line under the pair). The first day chosen is a draft: it starts the range and the end is chosen next; a second day before it swaps them, the same day twice is a one-day range, and Escape, a press outside or losing the window's focus drops the draft. While the end is to choose the band previews up to the day under the pointer, else the day the keyboard is on. `Earliest` and `Latest` (the `Min` and `Max` of the spec, which TDL reserves as names) bound the days, `Max_Span_Days` the length of a range (both ends counted), `Presets` is a comma separated list of TODAY, LAST_7_DAYS, LAST_30_DAYS and THIS_MONTH, `First_Day_Of_Week` is MONDAY (the default), SUNDAY or SATURDAY. Alt+Down in a field or the calendar button opens the popup; opened from the End field with a start the end is chosen next. In the calendar (one Tab stop for both months): Left, Right, Up and Down move a day or a week and cross the border of the months, Home and End the first and last day of the week, Page Up and Page Down a month, with Shift a year, Enter and Space choose the day. `On_Change` is called once for each completed change (and not after the first day, Escape, or code setting `Start` and `End`).

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Start` | `str` |  | The first day of the range, year-month-day; empty for none. Both `Start` and `End` are set or both empty. Two-way: give it a bare reference and the view writes it back. |
| `End` | `str` |  | The last day of the range, year-month-day; empty for none. Two-way: give it a bare reference and the view writes it back. |
| `Earliest` | `str` |  | The earliest day that can be chosen, year-month-day; empty for none. |
| `Latest` | `str` |  | The latest day that can be chosen, year-month-day; empty for none. |
| `Max_Span_Days` | `int` | `0` | The most days a range may hold, both ends counted (3 March to 9 March is 7); 0 for no limit. |
| `Presets` | `str` |  | Quick ranges, comma separated, in the order written: TODAY, LAST_7_DAYS, LAST_30_DAYS, THIS_MONTH. |
| `First_Day_Of_Week` | `MONDAY` or `SUNDAY` or `SATURDAY` | `MONDAY` | The day the weeks start on. |
| `Required` | `bool` | `false` | Both days must be given: two empty fields are an error when typed. |
| `Label` | `str` |  | The accessible name of the pair (the form row beside it shows the visible label). Left out, it reads Date range, in the app's language. |
| `On_Change` | `handler` |  | Called once after a completed change; `Start` and `End` hold the range (both empty when it was cleared). |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `mind` (DateRange), `pair` (Container), `start_box` (Container), `start_input` (TextInput), `separator` (Text), `end_box` (Container), `end_input` (TextInput), `calendar_button` (IconButton), `error_line` (Text), `live` (Text), `layer` (Overlay), `surface` (Container), `presets` (Container), `preset` (Button), `divider` (Container), `months` (Container), `bar` (Container), `month_bar` (Container), `previous` (IconButton), `lead` (Container), `month` (Text), `next` (IconButton), `trail` (Container), `calendar` (Container), `panel` (Container), `weekdays` (Container), `weekday` (Container), `initial` (Text), `week` (Container), `day` (DateRangeDay).

Its look is in [`DateRangePicker_Stylesheet.tdl`](../stylesheets/date-range-picker/date-range-picker.md).

### `DateRangeDay`

One day of a date range picker (ux spec Date Range Picker): a square as wide and high as the control height of the density (40, 32, 28), holding a circle as large with the number in `body_medium` (13 at dense), and behind the circle the range band. The start and the end day are a `primary` circle with `on_primary` text; the day the preview ends on is outlined; today is outlined in `primary`. The band is a strip as high as the day: `full` across the whole cell, or `Left` / `Right` as far as the center of the circle that ends it, rounded at `Cap_Left` and `Cap_Right` (the first and last day of a row and of a month), with a 2 dp bar of `primary` along its bottom edge (`solid` for a range, `dashed` for the preview), so the range is never carried by color alone. `Ring` draws the focus ring of the day the keyboard is on (the calendar holds the keyboard focus and this is its active descendant). It is pressable; `Handlers: {on_press: ..., On_Hover_Enter: ...}` on the call is what a press and the pointer do. A gridcell named by its full date, selected for the start and the end day, `Current: date` for today.

| Parameter | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Day` | `str` |  | The number shown. |
| `Label` | `str` |  | The accessible name: the full date and whether it starts, ends or is in the range. |
| `Description` | `str` |  | Why the day cannot be chosen, for a screen reader. |
| `Selected` | `bool` | `false` | The start day or the end day. |
| `Today` | `bool` | `false` | Today. |
| `Disabled` | `bool` | `false` | Dimmed, and not pressable. |
| `Circle` | `bool` | `false` | A filled circle: the start or the end of the range. |
| `Edge` | `bool` | `false` | A 1 dp outline of `primary`: today, or the day the preview ends on. |
| `Band` | `` or `full` or `left` or `right` |  | The range band: across the cell, or the half of it toward the earlier days (`Left`) or the later days (`Right`): the sides of a row that runs from the left in `ltr` and from the right in `rtl`. |
| `Cap_Left` | `bool` | `false` | The band's end on the side the row starts from (the left in `ltr`, the right in `rtl`) is rounded. |
| `Cap_Right` | `bool` | `false` | The band's end on the side the row ends at (the right in `ltr`, the left in `rtl`) is rounded. |
| `Bar` | `` or `solid` or `dashed` |  | The 2 dp bar along the bottom of the band. |
| `Ring` | `bool` | `false` | The keyboard is on this day: draw the focus ring. |
| `Blank` | `bool` | `false` | A cell of the grid that holds no day (a day of the neighboring month, which the neighboring panel shows): nothing is drawn and nothing is read out. |

Its parts, by name (a stylesheet rule's `Part` or `Name` addresses one): `band` (Container), `bar` (Container), `dashes` (Container), `dash` (Container), `circle` (Container), `number` (Text), `ring` (Container).

Its look is in [`DateRangeDay_Stylesheet.tdl`](../stylesheets/date-range-picker/date-range-day.md).

### `DateRange`

The date range picker's mind: it draws nothing. It holds the committed range, the two typed fields and their rules, the draft and the months of the popup, does what the keys mean and tells the view through the names it is bound to.

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Range_Start` | `str` |  | The first day of the committed range, year-month-day, empty for none; a completed change writes it. Code that sets only one of `Range_Start` and `Range_End`, or an end before the start, is ignored with one warning. Two-way. |
| `Range_End` | `str` |  | The last day of the committed range, year-month-day, empty for none; a completed change writes it. Two-way. |
| `Start_Text` | `str` |  | What the Start field holds: the view's field writes it as the person types; a commit and code set it. Two-way. |
| `End_Text` | `str` |  | What the End field holds: the view's field writes it as the person types; a commit and code set it. Two-way. |
| `Earliest` | `str` |  | The earliest day that can be chosen, year-month-day; empty for none. |
| `Latest` | `str` |  | The latest day that can be chosen, year-month-day; empty for none. |
| `Max_Span_Days` | `int` |  | The most days a range may hold, both ends counted; 0 for no limit. |
| `Presets` | `str` |  | Comma separated names from TODAY, LAST_7_DAYS, LAST_30_DAYS and THIS_MONTH, in the order written; an unknown name is ignored with one warning. |
| `First_Day_Of_Week` | `str` | `MONDAY` | MONDAY, SUNDAY or SATURDAY. |
| `Required` | `bool` |  | Whether both days must be given: typed empty fields are an error. |
| `Level` | `str` | `default` | The density level the sizes follow: `default`, `Compact` or `dense`. |
| `Popup_Open` | `bool` |  | Whether the popup is open: going true begins a draft on the committed range; going false drops it. The control writes false when the window loses the focus. Two-way. |
| `Origin` | `str` |  | The field the popup was opened from, `Start` or `End`: from the End field with a start, the end is the next day chosen. |
| `Command` | `str` |  | What to do, written as text that starts with a number that is new each time (`7 key arrow_down`): `key arrow_down shift`, `click 2026-03-05`, `hover 2026-03-05`, `leave`, `preset TODAY`, `prev`, `next`, `focus`, `Blur`, `commit`. |
| `Panels` | `list` |  | Output: written to the name it is bound to. The months the calendar draws: each {key, title, first, last, weekdays, weeks}, a week being seven cells (see `tess_ui.daterange.RangeModel.panels`); empty while the popup is closed. Two-way. |
| `Preset_Rows` | `list` |  | Output: written to the name it is bound to. The quick ranges: each {name, label, text, enabled, reason, description}. Two-way. |
| `Focus_Day` | `str` |  | Output: written to the name it is bound to. The day the keyboard is on while the calendar has it, year-month-day, else empty. Two-way. |
| `Geo` | `dict` |  | Output: written to the name it is bound to. How many months the window has room for: {panels}. Two-way. |
| `Error` | `str` |  | Output: written to the name it is bound to. The message of the typed pair under the fields, empty when there is none. Two-way. |
| `Error_Field` | `str` |  | Output: written to the name it is bound to. The field the message is about: `Start`, `End` or empty. Two-way. |
| `Announce` | `str` |  | Output: written to the name it is bound to. What a polite live region says: the first day, the range, the months shown. Two-way. |

## Using it

```tdl
Container {
  Name: report
  Style { Width: 640, Height: 120, Padding: 16 }
  Children {
    DateRangePicker {
      Start: <| from_day |>
      End: <| to_day |>
      Latest: "2026-12-31"
      Max_Span_Days: 90
      Presets: "LAST_7_DAYS, LAST_30_DAYS, THIS_MONTH"
      On_Change: period_changed
    }
  }
}
```

## Changing its look

To restyle it in your whole app, write rules for it in your app's stylesheet, or put `<Name>_Stylesheet.tdl` next to your views (or in `Styles/`); it is read only while the app uses the view. A rule names the widget and may narrow it by the properties it declares, a part and a state; the most specific rule wins, and a node's own `Style` beats every rule:

```tdl
# DateRangePicker_Stylesheet.tdl, or any stylesheet your app loads
Styles {
  Rule {
    Widget: DateRangePicker
    Part: start_input
    Style { Background: tertiary }
  }
}
```

See [Component stylesheets](../stylesheets/index.md).

## See also

- [Date Pickers](../components/date-pickers.md)
- [Bindings](../guide/bindings.md)
- [Python API reference](../api/python.md)
- [TDL reference](../api/tdl.md)
