# Component Stylesheets

Most shipped views keep their look in a stylesheet, `<Name>_Stylesheet.tdl`, beside the view itself, `<Name>_View.tdl` (a few, such as the tab and chip groups, have only their params). Each page here shows one stylesheet, how its rules reach the view, and what each part's rules do.

## How they work

A stylesheet is a list of rules. A rule names a widget (the view), may narrow it, and gives a `Style`:

```tdl
Styles {
  Rule {
    Widget: Button
    Variant: filled
    Style { Background: primary, Foreground: on_primary }
  }
  Rule {
    Widget: Button
    Variant: filled
    State: disabled
    Style { Background: "on_surface@12%" }
  }
  Rule {
    Widget: Card
    Part: headline
    Style { Foreground: on_surface }
  }
}
```

- A rule narrows by the properties the view declares (`Variant`, `Size`, `Shape`), `Classes`, a node `Name`, a `Part` (a named node inside the view; a name the view does not have is an error that suggests the nearest) and a `State`.
- A value in `<| |>` is an expression over the view's parameters, worked out where the view is used.
- The most specific rule wins; a node's own `Style` beats every rule for the fields it sets.
- A stylesheet is read only when the application uses its widget: the widgets in the views you open, and in the views those call. The shipped rules are the lowest layer, a `<Name>_Stylesheet.tdl` of yours (next to your views, or in `Styles/`) goes over them, and your app's stylesheet goes over that. A view of the same name that you wrote replaces the shipped one and its look.
- Hot reload watches the stylesheets a view uses.

See [The View Language](../guide/view-language.md#style) for the rule syntax and [Themes](../themes/index.md) for colours, type and shape.

## Actions

- **Buttons**: [`Button`](buttons/button.md)
- **Icon buttons**: [`IconButton`](icon-buttons/icon-button.md)
- **Floating action buttons**: [`Fab`](fabs/fab.md)

## Communication

- **Badges**: [`Badge`](badges/badge.md)
- **Snackbars**: [`Snackbar`](snackbars/snackbar.md)
- **Banners**: [`Banner`](banners/banner.md)

## Containment

- **Cards**: [`Card`](cards/card.md)
- **Dialogs**: [`Dialog`](dialogs/dialog.md)
- **File dialog**: [`FileDialog`](file-dialogs/file-dialog.md)
- **Dividers**: [`Divider`](dividers/divider.md)
- **Lists**: [`ListItem`](lists/list-item.md)
- **Side sheets**: [`SideSheet`](side-sheets/side-sheet.md), [`SideSheetModal`](side-sheets/side-sheet-modal.md), [`SideSheetPanel`](side-sheets/side-sheet-panel.md)
- **Accordions**: [`Accordion`](accordions/accordion.md)
- **Trees**: [`TreeNode`](trees/tree-node.md)

## Navigation

- **Navigation rail**: [`NavigationRail`](navigation-rail/navigation-rail.md), [`NavigationRailItem`](navigation-rail/navigation-rail-item.md)
- **Navigation drawer**: [`NavigationDrawer`](navigation-drawer/navigation-drawer.md), [`NavigationDrawerItem`](navigation-drawer/navigation-drawer-item.md), [`NavigationDrawerModal`](navigation-drawer/navigation-drawer-modal.md), [`NavigationDrawerPanel`](navigation-drawer/navigation-drawer-panel.md), [`NavigationDrawerScreens`](navigation-drawer/navigation-drawer-screens.md)
- **Top app bar**: [`TopAppBar`](top-app-bar/top-app-bar.md)
- **Menus**: [`Menu`](menus/menu.md), [`MenuItem`](menus/menu-item.md)
- **Menu bars**: [`MenuBar`](menu-bars/menu-bar.md)
- **Search**: [`SearchBar`](search/search-bar.md), [`SearchView`](search/search-view.md)
- **Toolbars**: [`Toolbar`](toolbars/toolbar.md)
- **Links**: [`Link`](links/link.md)

## Selection and input

- **Chips**: [`Chip`](chips/chip.md)
- **Text fields**: [`TextField`](text-fields/text-field.md)
- **Spin box**: [`SpinBoxField`](spin-boxes/spin-box-field.md)
- **Date picker**: [`DatePicker`](date-pickers/date-picker.md), [`DatePickerDay`](date-pickers/date-picker-day.md)
- **Date range picker**: [`DateRangePicker`](date-range-picker/date-range-picker.md), [`DateRangeDay`](date-range-picker/date-range-day.md)
- **Time picker**: [`TimePicker`](time-pickers/time-picker.md), [`PeriodSelector`](time-pickers/period-selector.md)
- **Colour picker**: [`ColourPicker`](colour-pickers/colour-picker.md)
- **Icon picker**: [`IconPicker`](icon-pickers/icon-picker.md), [`IconPickerPanel`](icon-pickers/icon-picker-panel.md)
- **Font list**: [`FontList`](font-lists/font-list.md), [`FontListPanel`](font-lists/font-list-panel.md)
- **Key chord field**: [`KeyChordField`](key-chord-fields/key-chord-field.md)
- **Form row**: [`FormRow`](form-rows/form-row.md)
- **List editor**: [`ListEditor`](list-editors/list-editor.md)
- **Token button**: [`TokenButton`](token-buttons/token-button.md)
- **Time input**: [`TimeInput`](time-input/time-input.md)

## Content

- **Video**: [`VideoPlayer`](video/video-player.md)
- **Carousel**: [`Carousel`](carousel/carousel.md)
- **Pagination**: [`Pagination`](pagination/pagination.md)

## Beyond MD3

- **Breadcrumb**: [`Breadcrumb`](breadcrumb/breadcrumb.md)
- **Stepper**: [`Stepper`](stepper/stepper.md), [`StepperStep`](stepper/stepper-step.md)
- **Data table**: [`DataTable`](data-table/data-table.md)
- **Tree table**: [`TreeTable`](tree-table/tree-table.md)
- **Grid view**: [`GridView`](grid-view/grid-view.md)
- **Swipe actions**: [`SwipeActions`](swipe-actions/swipe-actions.md)
- **Skeleton**: [`Skeleton`](skeleton/skeleton.md)
- **Peeks**: [`Peek`](peeks/peek.md)
- **Viewports**: [`Viewport`](viewports/viewport.md)
- **Charts**: [`LineChart`](charts/line-chart.md), [`BarChart`](charts/bar-chart.md)
- **Command palette**: [`CommandPalette`](command-palette/command-palette.md)
- **Code editor**: [`CodeEditor`](code-editor/code-editor.md)
- **Rich text editor**: [`RichEditor`](rich-editor/rich-editor.md)
- **Status bar**: [`StatusBar`](status-bar/status-bar.md)

## Windows and docking

- **Inspector**: [`Inspector`](inspector/inspector.md)
