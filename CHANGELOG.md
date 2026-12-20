# Changelog

All notable changes to `revit-bridge` are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.15.2] - 2026-12-19

### Fixed

- `set_parameter` finds a built-in parameter by its English name (`Mark`, `Comments`) on a Revit
  whose UI is in another language. A name that matches nothing is refused with up to 20 writable
  parameters of the element, each as its shown name and identifier.
- The door and window packs read the host wall's height from its base level, base offset and
  unconnected height instead of its bounding box. A wall that does not report them is no longer
  refused; the height check is skipped. The packs regenerate the model once after placement
  so the instance location and head height are available for readback.
- `create_column` and `create_structural_column` use a positive instance length when level
  constraints cannot give the height. Without either, `HeightMm` is null.
- `move_elements` checks displacement from location points and curves. For elements without
  a readable position it relies on Revit to report failure and lists their ids in
  `PositionNotReadBackIds` alongside the full list of moved ids.
- A request whose caller stopped waiting, such as a probe past its 5 s budget, now finishes on its
  connection before the next request is sent. The next request no longer queues in Revit behind it
  while its own timeout runs, and a probe whose budget ends while it waits sends nothing.

## [0.15.1] - 2026-12-16

### Changed

- Built-in capability packs are parsed with libyaml when it is available, about ten times faster. User packs are parsed as before.

## [0.15.0] - 2026-12-08

### Added

- `list_elements` returns the element's own `Name` in each row, so materials
  and other named elements can be identified in one call.
- Hosts and MCP clients can open a specific Revit view when several views share
  a name. Pass its positive integer `view_id` to `open_view` with an add-in that
  reports `features.activate_view_by_id` (0.7.0). Existing name calls work as before.

## [0.14.0] - 2026-12-02

### Added

- `host_instructions(role=...)` accepts three more roles. The scout returns
  requested facts and lists what is missing. The reviewer checks a proposed spec
  against the designer's request and gives a fix when it calls for a revision.
  The looker describes what is visible in pictures of a Revit view in plain text.
  The scout copies each need word for word and marks ids read from a linked model.
  The reviewer takes the reconcile summary as fact and writes its note for the designer.

## [0.13.1] - 2026-11-27

### Fixed

- Sketch text now quotes each grid name, and 3D sketch errors quote each available level name.
  Hosts can now recognize and escape instruction-like text inside those names.
- Squaring an open or closed sketch keeps the original corners if the adjustment would
  make a previously uncrossed line cross itself.

## [0.13.0] - 2026-11-27

### Added

- Designers can sketch on an orthographic 3D capture by choosing a level. The sketch
  projects onto that level and snaps to its walls, columns and framing, and to visible grids.
- `revit_bridge.sketch`: a line end also snaps to a crossing of two grids,
  a column and an end of a structural framing element, and to a point on a
  grid. Point targets take priority over lines. A single segment or either
  end segment of an open polyline can meet a wall or grid at a right angle
  when the perpendicular foot is nearby. A stroke along the same wall or
  grid keeps its length. One bounded read of the view gives all targets.
- `revit_bridge.sketch`: a polyline whose ends nearly meet is closed
  (`closed: true`, each corner once, the closing edge in `length_mm`).
  A nearly axis-aligned first segment follows the view axes in plan and
  the model axes in 3D when its far end is free. Squaring a closed outline
  requires every corner to be within 8 degrees of a right angle. An outline
  with an oblique corner can align its first edge only when both ends are
  free. If squaring would move a corner too far, make a new short edge or
  miss a right angle, the sketch keeps its snapped coordinates. A free
  corner before a snapped end moves along the segment that leads to it, to
  face that end squarely: an L joining two wall ends is two segments
  along the axes. `sketch_block`
  says how to pass a polyline to `create_walls_by_points`.

### Fixed

- Stroke simplification stops when a stroke exceeds the 12-segment limit. Each stroke
  accepts up to 2000 input points.
- `revit_bridge.sketch`: a short line drawn from a wall's end along that
  same wall was pulled back to its start and refused as having no length.

## [0.12.0] - 2026-11-27

### Added

- `mention_candidates(kind="element")` searches the whole model when nothing
  is selected in Revit. Without `source` it offers the selection when there
  is one and the model otherwise; `source="selection"` and `source="model"`
  choose one. The reply says which in `source`, and a selection reply gives
  the number of selected elements in `selected`. The model search reads the
  elements that have a place in the model (a built-in model category, not
  view specific, with a bounding box), ranks type name, family, category,
  its display name and the bilingual aliases, and finds an element by its
  id when the only term is a whole number. It stops at a time and row
  budget and then says `truncated` and `facets_partial` with a warning.
- `revit_bridge.mention_model.element_preview(executor, element_id)`: a
  rough shape of one element for a host to draw while the designer chooses,
  as triangles in whole millimetres from the corner of its bounding box (at
  most 1500 by default), or only its size when it has no geometry to read.
  It is a picture to recognise an element by, never a measurement.

- `revit_bridge.sketch`: a sketch the designer draws on a capture of a plan
  view, as model coordinates. `capture_for_sketch` returns the view image
  with its `frame` (the model rectangle the picture shows, read before and
  after the export; a view that moved or is not a plan is refused).
  `resolve_sketch` converts strokes given in pixels of that capture into
  lines in millimetres: a stroke that is nearly straight, however shakily
  or often drawn over, is one segment; ends snap to the ends and centre
  lines of the view's walls, a line from a wall's end to another wall meets
  it at a right angle, and a free line nearly along an axis of the view is
  made parallel. `sketch_block` is the text a host appends to the
  designer's message. No image is read and nothing is written to the model.

### Changed

- `mention_candidates("element")` without `source` was `invalid_args`; it
  is now the selection or the model, as above. A `source` other than
  `selection` or `model` is still `invalid_args`.

## [0.11.3] - 2026-11-26

### Added

- `revit-install` skill: install Autodesk Revit,
  Navisworks Manage, Civil 3D and AutoCAD on Windows from a queue, from
  local media or the official Web Install; resume an interrupted run;
  repair the Revit Unit Schemas; identify, rename and install the Revit
  Chinese and US English content libraries year by year. Four scripts:
  `plan.py` prints the plan from a configuration file and changes nothing,
  `read_content_identity.ps1` reads a content pack's year and language from
  its signed manifest, `inspect_revit_content_msi.ps1` and
  `inspect_revit_content_adix.py` count a pack's files and check the
  installed ones. It is in no `skills install` profile: `--profile all` or
  its name installs it. No Python package code, tool, pack format,
  TaskSpec, gate or wire-format change.

## [0.11.2] - 2026-11-26

### Security

- Capability packs check the entire C# template before save and render. A
  top-level colon starts interpolation format text, including the first colon
  in `::`. Uncertain lexical boundaries invalidate the pack, even after the
  final placeholder. Existing invalid packs expose the reason in
  `validation_errors` when listed.
- A value written into a string literal can no longer form code in any context:
  every character other than an ASCII letter, an ASCII digit, an underscore or a
  space is written as a C# unicode escape. Inside an ordinary literal the compiler
  reads the original text back, so tools behave as before; the rendered text, and
  with it the code hash in the ledger, differs from 0.11.1 for values that hold
  other characters.
- The code review reads unicode escapes and format characters in identifiers the way
  the compiler does, so a blocked name written with an escape is refused.
- An allowed directive line holds nothing but `#pragma warning disable|restore
  <ids>` or `#nullable enable|disable|restore [annotations|warnings]` and an
  optional comment without quotes. A string literal that directly touches another
  literal invalidates the template.

### Changed

- Tool packs accepted by 0.11.1 can now fail validation for the following reasons.
  - Unsafe placeholder contexts. Substitution requires ordinary string content
    or a bare numeric or boolean operand of the declared type. This excludes
    comments, directives, character literals, other string forms, incomplete
    escapes, and templates whose lexical boundaries cannot be established.
    A bare numeric site requires a numeric declared default if one is present.
    Quoted numeric defaults retain their original spelling. Boolean parameters
    accept only booleans or ASCII-case variants of "true" and "false", including
    when filling a default.
  - Physical lines beginning with a preprocessor directive other than
    `#pragma` or `#nullable`, including after C# whitespace.
  - Numeric inputs outside the strict decimal grammar. Numeric strings allow
    up to 256 characters including surrounding ASCII whitespace, an optional
    sign, ASCII digits and an optional fraction with digits on both sides of
    the point. Exponents, separators and non-ASCII padding are refused.
    Integer parameters also refuse fractional values and strings with a point.
- Hosts can call `revit_bridge.capabilities.schema.placeholders(code_template, parameters)`
  to get declared substitution sites in order. Each site has a `name`, a
  `context` and half-open `start` and `end` offsets in the Python string.
  Native interpolation locals such as `$"{local}"` pass through. A declared
  parameter in an interpolated literal raises `ValueError`, as does any other
  invalid template. `schema.PLACEHOLDER_RE` remains importable for raw text matching.
- Quoted scalars keep their 0.11.1 spelling. Bare booleans use lowercase C#
  keywords and bare numbers use plain decimal. Element pickers retain their
  0.11.1 ID types, and rendering again calls the host's `validate_params` hook.

## [0.11.1] - 2026-11-25

The two tools added in this release were verified by compiling against the Revit API for every supported year and by simulation, not yet in a running Revit.

### Added

- `set_view_detail_level` and `set_view_display_style` change the active view or a
  uniquely named view and report its previous and new setting. Both changes can
  be undone in Revit. When a view template controls the setting, the tool names
  the template. If a style is unsupported, the tool lists the choices for that view.

## [0.11.0] - 2026-11-25

The tools added in this release were verified by compiling against the Revit API for every supported year and by simulation. They have not yet been exercised in a running Revit; the tools that existed in 0.10.1 are unchanged.

### Added

- Linear workflow v1 definitions can be validated, saved and read from the
  `workflows/` directory beside user tools. Hosts can resolve each step's
  inputs and earlier results before submitting it through the normal tool gate.
  MCP exposes `list_workflows`, `get_workflow` and `revit://workflows/{name}`.
- `revit_bridge.mcp_app.build_asgi_app` serves the stdio handlers over Streamable
  HTTP with a host-supplied connection per request. Each paired device has its
  own user tools, confirmations, verification plans and evidence ledger.
- `link_revit_model` links RVT files by origin or shared coordinates. `link_cad`
  links DWG and DXF files in the active view or on a named level. Both check the
  paths of existing link types and refuse a second link to the same file.
- `load_family` loads a new RFA and refuses same-name families. All three packs
  take a designer-supplied path on the computer running Revit and omit it from
  evidence parameters. They report native failures with a next step and compile
  for Revit 2021 and 2023–2027.
- `place_family_instance` places and rotates non-hosted point families. `create_pipe`
  and `create_duct` create sized rigid segments from model internal-origin coordinates
  in millimetres. `list_mep_types` lists loaded types, systems and nominal sizes.
- `create_pipes_by_points` fits elbows along a route and reports failed segments
  and corners by zero-based index. `connect_pipes` joins free ends that coincide
  or can be extended to meet. All six packs compile for Revit 2021 and 2023–2027.
- Packs can declare `ui_only: true` for changes to selection or view display. The loader
  and `list_tools` expose the flag. It defaults to false and is mutually exclusive with
  `read_only`. Five packs declare it: `select_elements`, `select_in_box`,
  `select_by_filter`, `clear_selection` and `zoom_to_elements`.
  Selection tools refuse results over 5,000 elements before applying them.
- `set_view_orientation` changes the saved 3D view orientation. `set_section_box`
  sets or disables its section box. Both use the normal model-change confirmation path.
  All seven new packs compile against the
  Revit 2021 and 2023–2027 APIs.
- `RevitQueryExecutor.watch_selection(mode, category=None, timeout_s=120, settle_ms=1200,
  poll_ms=400)` observes normal Revit selection. Single mode returns a changed singleton
  immediately. Multiple and box modes wait for a changed nonempty set to settle.
  The result contains element mention `items` with `document_id`. A category filter
  adds `filtered_out`, the number excluded across the whole selection. Timeout and
  document switches return `{"timed_out": true}` and `{"document_changed": true}`.
  Cancel the coroutine to stop polling. Older add-ins return `unsupported_addin`
  with an upgrade hint so the host can offer Get current selection.
- `RevitQueryExecutor.trigger_selection()` uses the 0.10.1 `PickObject` snippet,
  falls back to `get_selected_elements`, and returns the original list of element rows.
- The host functions `open_view` and `capture_view_image` in `revit_bridge.view_commands`
  activate a named view and export a PNG with its view name and pixel dimensions.
  The capture ledger records the image digest and dimensions. Hosts can discover
  both functions with `revit_bridge.list_host_functions()` or MCP
  `list_tools(include_host_functions=true)`. Call each function by its descriptor
  name. The default MCP listing contains packs, and MCP `capture_view` returns a file path.

## [0.10.1] - 2026-11-25

### Added

- Capability packs can declare `read_only: true`. The catalogue and loaded pack objects expose
  this boolean, which defaults to false. Eight built-in tools declare it. Hosts can check
  the pack's origin separately when deciding how to handle user overrides. The MCP resource
  `revit://tools/{name}` serves the original YAML, including comments and block scalars.
- Selected and rechecked element items include `document_id`, an opaque identifier for
  the open document. Compare it only within the same connection. Reopening a document can
  change its identifier, and a later document can reuse it.
- Hosts can pass `confirm_button_label` to `host_instructions` for no-code chat prompts.
  Empty labels, labels longer than 20 characters, and labels containing quotes, line
  breaks or other nonprintable characters fall back to the default button text.
- Built-in instance id parameters declare `choices_from: elements` or a category such
  as `elements:OST_Walls`. Unqualified pickers offer up to 50 current selections.
  The link instance picker keeps its 0.10.0 declaration, `elements:OST_RvtLinks`.

### Changed

- Type searches allow up to 1,500 ms per inventory read. If the first valid inventory
  on a connection reports a timeout, the picker retries once. A failed initial read
  leaves that retry available. A complete result can warm the clean document cache.
  A partial result reports its warning.

### Compatibility

- All eight declared read tools compile against Revit 2023 through 2027. Seven also compile
  against 2021. The version lists for `get_element_geometry`, `list_elements` and
  `query_levels` cover all six builds. `get_element_parameters` declares Revit 2023
  through 2027 because its template uses `Definition.GetDataType`.

## [0.10.0] - 2026-11-25

Mention search that ranks and understands category words, a mention kind for
the current Revit selection, 18 more modelling tools, and chat instructions
for hosts that show the task card inside the conversation. On Revit 2026,
with a copy of a sample model, all 31 new or changed tools were run with an
independent read-back, 13 existing tools were replayed against 0.9.1, and
selections of up to 12,989 elements were read. Not run there: the cache path
of an unmodified document on the released tree, selections above 65,536
elements, rebar and stacked walls, and Revit years other than 2026 (the code
templates were compiled against their API only). No pack format, TaskSpec,
gate or MCP tool change; existing tools keep every parameter's name, type,
required flag and default.

Upgrade: `uvx --refresh revit-bridge`; in Claude Code,
`/plugin marketplace update revit-bridge`. Hosts: `list_tools` lists 18 more
built-in tools; `mention_candidates` returns ranked results with `facets`,
`offset` and `category_matched`, and for `kind="type"` with a search text
and no category it now returns types where it returned categories - a host
that shows a mention picker must be updated together with this version;
the no-code chat instructions name a card in the chat reply and an
`ask_designer` question form, so a host that uses them must offer both.
`create_door` now refuses an opening outside the host wall's height.

### Added

- Hosts can page through selected elements with `mention_candidates(kind="element", source="selection")`,
  resolve the picked ids against the active document, and include them in the designer's selections.
  Search results include category counts and support an offset.
- Inspect model instances with `list_elements`, `get_element_geometry` and
  `get_element_parameters`. The parameter listing includes raw and formatted values.
- Create walls from a reference or a path with `create_wall_from_element` and
  `create_walls_by_points`. Edit existing walls with `set_wall_constraints`.
  Create architectural columns with `create_column` and grid arrays with
  `create_grids_array`.
- Create polygonal outlines with `create_floor_by_points`, `create_ceiling_by_points`
  and `create_roof_by_points`. Place a door or window at a distance along its host
  wall with `create_door_on_wall` and `create_window_on_wall`.
- Transform model instances with `copy_elements`, `rotate_elements` and
  `mirror_elements`. Use `change_type_by_name` to resolve a target type and verify
  each instance. `delete_elements` checks the dependencies of the supplied IDs
  before deletion. It refuses unlisted independently placeable components and
  reports the additional elements actually removed, with counts by Revit class.

### Changed

- `mention_candidates(kind="type", q="...")` without a category now returns matching **types**.
  An empty query still returns categories for navigation. Upgrade the web host to its V2 picker
  together with this package. The previous picker only accepts category rows in this state, so
  it displays the returned types as unselectable.
- Mention search splits Chinese and non-Chinese text into distinct terms. It ranks exact,
  prefix, word-start, substring and fuzzy matches in that order. Fuzzy matching uses name
  and family words. Terms containing digits only use the first four ranks. Category aliases,
  their plurals and English inputs of at least five letters missing one letter from an alias
  can narrow the search before the remaining terms match names and families.
- More than eight distinct search terms returns `invalid_args` for every kind, including
  existing level, link and category-specific type searches. A cross-category type search
  returns partial results, warnings and `truncated` when the read budget is reached
  or inventory rows cannot be read.
- A cold cross-category type search uses one fixed, bounded inventory query. Each type
  search makes at most five bridge calls, including capability and document checks.
  The same connection and unmodified document can reuse a complete inventory for up to
  30 seconds. Unreadable rows, native warnings and mismatched totals prevent cache
  reuse, so the next search retries the incomplete list. If an add-in disables fixed queries, the
  picker reports the scope of the native category results it can still read.
- If selection scanning reaches its time budget, `total` gives the full selection count.
  Unfiltered pages keep their selection order. Filtered pages rank the available rows.
  `facets_partial`, `truncated` and warnings identify incomplete results.
- Hosts using `host_instructions(code=False)` direct designers to the confirmation
  button on the card inside the chat reply. The planner asks outstanding questions
  together and uses `ask_designer` for choices. For replies that request changes,
  the analyst selects the appropriate query, tool or none route.
- `delete_elements` includes wall-type curtain panels owned by the supplied curtain
  wall even when its grid omits their IDs.
- `create_door` returns the placed door's XYZ coordinates, including on curved walls.
- `create_beam` keeps the requested `Level` and reports the actual `ReferenceLevel`
  and the start elevation of the placed beam in `ElevationMm`.
- `create_door` now refuses placements previously accepted when the wall bottom is
  above the placement level or the door head exceeds the wall top. On a raised
  wall, `create_door_on_wall` accepts an explicit `sill_height`.
- Existing modelling tools retain their 0.9.1 required parameters and defaults.
  The following inputs are optional:
  - `create_wall` accepts `type_name`, `top_level_name`, `top_offset`, `base_offset`,
    `structural` and `location_line`; `create_structural_column` accepts
    `top_level_name`, `top_offset`, `base_offset` and `rotation`.
  - `create_beam` accepts `start_offset`, `end_offset` and `structural_usage`.
    `create_level` accepts `create_plan_view`.
  - `create_floor` accepts `offset` and `structural`; `create_roof_by_footprint`
    accepts `offset` and `slope`. Both `create_door` and `create_window` accept
    `level_name` and `flip`.
  - `change_type`, `move_elements` and `set_parameter` accept `element_ids` for
    explicit targets. `change_type` also accepts 64-bit type IDs.
- A wall's top-level constraint takes precedence over its unconnected height.
  `create_wall` refuses a nonpositive unconnected height that previously passed
  silently. `create_floor` refuses zero dimensions before creation, where the
  previous version reported a failure.
- Name-based placement refuses ambiguous types and accepts a qualified
  `Family: Type` name. A missing level or type in wall, floor, column or beam
  creation now produces a `REFUSED` result where those tools previously returned
  `Status="Error"`.

### Fixed

- `create_door` and `create_door_on_wall` refuse openings extending below the
  host wall or above its top. Along-wall door and window placement reports the
  actual instance location after regeneration, including on curved walls.
- Parameter read-back compares element IDs as 64-bit integers. Adjacent IDs
  above the exact precision of a floating-point number are now distinguished.

## [0.9.1] - 2026-11-23

Fourteen basic capability packs, and a way for any pack to refuse its input
without counting as a failure of the pack. On Revit 2026, with a sample
model, the success cases of 12 of the 14 packs and 37 refusals were run;
`create_roof_by_footprint` and the grid refusal of `move_elements` were
changed after that run and have not been run in Revit since. No pack
format, TaskSpec, gate or MCP tool change; a `run_tool` result gains a key
only when the pack refused.

Upgrade: `uvx --refresh revit-bridge`; in Claude Code,
`/plugin marketplace update revit-bridge`; for copied skill folders, run
`revit-bridge skills install` again with `--force` (one line of the
`revit-bridge` skill changed). Hosts: `list_tools` lists 14 more built-in
packs; a `run_pack` result, and its ledger line, may carry `refused: true`.
On an add-in that does not handle the failures Revit reports when the
transaction is committed, `delete_selected` can make Revit show its
warnings dialog.

### Added

- Fourteen basic modelling capability packs. Creation: `create_level`,
  `create_grid`, `create_door`, `create_window`, `create_room`,
  `create_roof_by_footprint`, `create_ceiling`, each with a `count_delta`
  validator. On the Revit selection (at most 100 elements, every element
  checked before any is changed): `set_parameter`, `move_elements`,
  `delete_selected`, which read their own result back and have no validator,
  and `change_type`, validated by `param_equals` on the type. Read only:
  `count_by_level`, `list_types`, `elements_in_link`, at most 200 rows with
  `Truncated` when rows were left out. Lengths are in mm; a parameter that
  picks a level, a wall, a link or a type by name offers the model's
  choices (`change_type` takes the type's id, from `list_types`). A
  refusal (nothing is kept, the input is the problem) throws an
  `InvalidOperationException` whose message starts with `REFUSED: `; Revit's
  own refusals of the name, selection or value given (naming a level or a
  grid, moving, deleting, setting a parameter) are passed on the same way;
  any other exception is a failure of the pack. Either way the add-in rolls its transaction back and
  nothing is kept. Written for Revit 2021 and 2023-2027 (the add-in has no
  2022 build); `create_ceiling` and `set_parameter` need 2023 or later,
  `change_type` 2024 or later (its validator reads ids with
  `ElementId.Value`; on an earlier Revit it refuses). The eight earlier packs
  are unchanged.
- `run_pack`: when the pack refused in Revit (`REFUSAL_MARKER`,
  `refusal_message` in `revit_bridge.execution`) the result has
  `refused: true`, a key present only then, `error` is the text after the
  marker and there is no hint; the pack's usage counters are not touched, so
  refusals never make a pack unhealthy; the ledger line carries
  `refused: true`, and `validate` (`revalidate`) answers `not_executed` for
  it. Every other result and ledger line is unchanged. The rule holds for
  every pack, built-in or your own: throw `InvalidOperationException` with a
  message starting `REFUSED: ` when the input cannot be used and nothing is
  kept.

### Changed

- The README, the plugin's README and the `revit-bridge` skill name the
  add-in's button **Revit Bridge** (it shows On or Off); on add-ins up to 0.5
  it is **Revit MCP Switch**, as before.

### Fixed

- A `param_equals` check's detail prints a whole number as an integer: an
  element id was shown as `1.22151e+06`, now `1221510`. Whether a check
  passes is unchanged.

## [0.9.0] - 2026-11-23

Reads for a host that lets the designer pick model items, and one
instruction text per role for a host that splits the work between roles.
Needs nothing new from the add-in: with an add-in that offers
`list_model_items`, links, type categories, the type picker and checks by id
are read without compiling code or opening a transaction, and linked models
can be read; without it, everything but `link_id` works. Reads that 0.8.2
accepted send the same requests and give the same replies. No pack format,
TaskSpec, gate or tool name change.

Upgrade: `uvx --refresh revit-bridge`; in Claude Code,
`/plugin marketplace update revit-bridge`. The server and host instructions
now say revit-bridge 0.9. Hosts: no public name was removed or renamed, and
the new arguments are optional.

### Added

- `query` kinds `links` (every link instance: id, name, type, loaded,
  document title, origin in mm, rotated; an unloaded link is listed) and
  `type_categories` (the OST_* categories that have types, with counts; on
  an add-in without `list_model_items`, only the categories `family_types`
  can list there).
- `query` `args.link_id` for `levels`, `family_types`, `elements`, `counts`
  and `type_categories`: reads that linked model. The reply carries `link`
  (id, name, document title, origin, rotated), `coordinates: "link"` and a
  note that values are in the link's own coordinates and that element, level
  and type ids read through a link belong to the linked file, not to the
  open model. Errors `unsupported_addin` (the add-in has no
  `list_model_items`), `unknown_link` and `link_not_loaded`.
- `revit_bridge.mentions`: `mention_candidates` (what to offer for `@level`,
  `@type`, `@link`: `{kind, items, total, truncated}`; types by category,
  categories first; unloaded links listed but disabled), `resolve_mentions`
  (check picked `{kind, id}` by id against the open model, resolved and not
  found apart; an id that is not a positive whole number in Int64 range is
  `invalid`; an add-in whose capability cannot be read is an error, never
  "not found") and `mention_block` (the fixed "Designer's selections" text,
  English or Chinese; names quoted, control, format and separator characters
  escaped).
- `host_instructions(role=None, code=True, mentions=False)`: `code=False`
  for a host whose model never writes code (no execute_code, snippet
  contract or blocked_code); `mentions=True` adds the rule for the
  selections block (a picked value is bound by name with evidence
  `mention:<kind>#<id>`, source `tool` for a pack parameter that takes its
  value from the model, else `designer`, and is not asked again); `role`
  gives the text of one role: `analyst` (one JSON object `{route, tool?,
  facts_needed, note}`; with chat and none `note` is the reply shown to the
  designer), `planner` (fill and propose the spec) or `supervisor` (one JSON
  object `{verdict: done | retry | ask, report, fix?, question?}`).
- `snapshot_digest(snapshot, max_chars=1200)`: a short text of a snapshot
  (document, units, level names, the number of types per category,
  selection count, fingerprint), never longer than `max_chars`.

### Changed

- Category names (`CATEGORY_RE`, `revit_bridge.snapshot`) take digits and
  underscores after `OST_` (`OST_[A-Za-z0-9_]+`, always matched whole), as
  the add-in does: `query` and `get_project_snapshot` accept a name such as
  `OST_IOS_GeoSite`, which 0.8.2 refused. A dot, a space, a quote or a line
  break within the name is still refused.
- `query` `levels`, `family_types`, `counts`, `elements` and `grids` without
  `link_id` send the same requests and give the same replies as in 0.8.2, on
  every add-in. A transport failure (connection refused or closed) raises
  on every query path, `link_id` reads included.
- `query` error replies name the additions: `unknown_kind` lists `links` and
  `type_categories` among the kinds, and `invalid_args` for an unexpected
  argument lists `link_id` among the allowed arguments of the kinds that
  take it. The `query` tool's description names the new kinds and
  `link_id`.
- `server_instructions()`, and `host_instructions()` with no arguments,
  return the 0.8.2 texts but for the version: they say revit-bridge 0.9.

### Security

- A capability pack parameter sent as a JSON array or object was written
  into the C# code with Python's `str()`, unescaped, so a value for a string
  parameter could close its string literal and add code that compiled and
  passed the sandbox review. Every parameter now takes one string, number
  or boolean: a list or an object is refused for every type, null counts as
  not given (the default applies, or the parameter is missing), a numeric
  parameter refuses a boolean and a non-finite number, a boolean parameter
  takes true or false. `escape_param_value` raises `TypeError` for anything
  else (`render` returns it as an error) and also escapes the line ends
  U+0085, U+2028 and U+2029, NUL and lone surrogates; validator probes escape
  `param_equals` parameter names and match categories whole. Strings
  without those characters and finite numbers render to the same code as
  before.

## [0.8.2] - 2026-11-19

The journal skill reads cloud-model opens, managed exceptions and the
fatal-error message box, and treats a journal as confidential; the journal
facts in the add-in test and release skills are corrected, with their two
scripts. Skill text and the two shipped scripts only: no Python package
code, tool, pack format, TaskSpec, gate or wire-format change.

Upgrade: `uvx --refresh revit-bridge`; for copied skill folders, run
`revit-bridge skills install` again with `--force`. In Claude Code,
`/plugin marketplace update revit-bridge`.

### Added

- `revit-journal-analysis` skill: a rule that always holds, "A journal is
  confidential". Nothing from a journal (lines, figures, names, project and
  model names, hosts, guids, storage or download addresses, tokens) goes
  into a skill, prompt, example, test, commit or pull-request text; nothing
  is sent to another model or service unless its owner asked, and then only
  a checked redacted copy; a report for someone else quotes the marker and
  the line number, not the line.
- `revit-journal-analysis` skill: a section on cloud models (Autodesk Docs,
  BIM 360), written from a real journal in which the same cloud model failed
  to open three times. How to count open attempts, the download records and
  their HTTP response codes, why `Model missing bundle from S3` is Revit's
  conclusion and the response code is the evidence, how to compare a signed
  link's `Expires` with the request's `start_time` in UTC, which repeated
  lines are routine, and what else a cloud journal holds that must be
  redacted (guids, project and model names, request headers, signed links,
  host addresses).

- `revit-journal-analysis` skill, from real Revit 2019 journals of three
  crashes: the crash-path markers `Managed exception occurred:` (the next
  line is the .NET message), the fatal-error message box (`Unconverted
  MessageBox`, `IDS_UNRECOVERABLE_ERROR` and its answer) and `program
  terminated` as the last line; comparing the add-ins of crashed and clean
  sessions of one folder; what an older release's journal does not write
  (no `Release:`, no language code, no process id).

### Changed

- `revit-journal-analysis` skill: a dialog's `Id : TaskDialog_` line is read
  when the dialog has one; `was not loaded in RevitWorker` lines of a worker
  log are normal.

### Fixed

- `revit-addin-test` and `revit-addin-release`: statements about Revit
  journals that did not match real journals.
  - An `IExternalDBApplication` is written as `Starting External DB
    Application`; a search for `Starting External Application` alone missed
    it. The diagnostics table, the support notes, `journal_tail.py` and the
    journal counts of `collect_logs.ps1` now cover both.
  - Every `[Jrn.AddInManifest]` record (2026 and later) carries
    `AddInLoadFailureMessage`, `NoError` when the manifest was accepted.
    `collect_logs.ps1` counted the field name, that is, every add-in; it now
    counts values other than `NoError`. `journal_tail.py` leaves accepted
    manifests out and shows a refused one shortened to its name, class,
    signing status and reason (the reason was cut off at 300 characters).
  - The crash row named two strings no journal contains; it now names
    `ExceptionCode=`, `captureTryCrash` and `unhandledExceptionFilter is
    executed in a non-main thread`. `collect_logs.ps1` also counts failed
    starts, exception markers and the clean-exit marker per journal.
  - An unsigned add-in answered "Do not load" does leave a trace in a 2026
    or later journal: its manifest record with `LoadCancelled`.
  - The assembly version conflict line is quoted as the journal writes it.
  - A journal's encoding follows the Windows code page of the machine, not
    Revit's UI language; it is one encoding per file, not mixed.

## [0.8.1] - 2026-11-19

The journal skill, revised against real journals, and a way to install it
alone. Skill text and the marketplace file only: no Python code, tool, pack
format, TaskSpec, gate or wire-format change.

Upgrade: `uvx --refresh revit-bridge`; for copied skill folders, run
`revit-bridge skills install` again with `--force`. In Claude Code,
`/plugin marketplace update revit-bridge`.

### Added

- A second plugin in the marketplace, `revit-journal-analysis`: only the
  journal skill, with no MCP server and no hook
  (`/plugin install revit-journal-analysis@revit-bridge`). Its source is the
  skill's own folder, so nothing is duplicated. The `revit-bridge` plugin
  still includes the skill; install one of the two.

### Changed

- `revit-journal-analysis` skill, revised after reading real journals with two
  other models and comparing their reports line by line:
  - The first paragraph says where the journals, worker logs, crash dumps and
    CER logs are stored.
  - Most journal lines are indented: searches must not be anchored at column
    0 (`^Jrn\.` finds only a small part of the action lines).
  - `captureTryCrash 0x<code>` is a crash-path marker: an exception Revit
    caught and dumped in a session that can still end cleanly. A `.dmp` file
    does not mean the session crashed.
  - `openFromModelPath` is written for linked models too, and when the load
    attempt ends whether it worked or not; the model the user opened is the
    `"File Name"` after `ID_REVIT_FILE_OPEN`; `File: Open` marks the start.
  - The user's last action includes `Jrn.Close`; `ID_REVIT_MODEL_BROWSER_OPEN`
    is Revit's own; `ID_APP_EXIT` is the user quitting.
  - A session that ends with no exception marker and no dump: list the
    possible causes without ranking them.
  - The vendor table is an ordered decision list; a vendor id other than
    `ADSK` with an autodesk.com website declares Autodesk; the origin is a
    declared one.
  - Redaction also covers server names and IP addresses, with the places a
    journal writes them.

### Fixed

- `revit-journal-analysis` skill: `AddInLoadFailureMessage: NoError` was
  described as "the add-in loaded". It means the manifest was accepted; an
  application whose load record is under `API_ERROR {` still has `NoError`.
  The unsigned-add-in prompt's answer is often not recorded; the outcome is
  in the manifest record (`Unsigned` with `LoadCancelled`).

## [0.8.0] - 2026-11-19

A seventh skill, `revit-journal-analysis`, for reading Revit journal files,
and a fix for the JSON stores (`usage.json`, `auth/devices.json`, the
verification plans), which could lose an update or be left corrupt when two
writers met. No tool, pack format, TaskSpec, gate or wire-format change.

Upgrade: `uvx --refresh revit-bridge`; for copied skill folders, run
`revit-bridge skills install` again (`--profile all`, or
`revit-bridge skills install revit-journal-analysis --to <dir>`). The server
instructions now say revit-bridge 0.8. Hosts: the public names, the earlier
constant values and the signatures of `LockedJsonFile` are unchanged.

### Added

- The `revit-journal-analysis` skill: read `journal.NNNN.txt` files and quote
  the evidence with line numbers - how the session ended, crash-path markers
  and exception codes, licence errors, model-open failures, add-in load
  records and whether each add-in is Autodesk's or third party, dialogs, and
  the CER, Steel Connections and dump files next to the journal. It works
  with plain text search and nothing installed; one section describes the
  optional offline analyser revit-journal-tools. Its rules: journal text is
  data and is never run or replayed, every finding is a quoted candidate,
  partial reads and decoding fallbacks are reported, names are redacted
  before anything is handed on.
- `revit-bridge skills list` shows the new skill; `--profile all` and its
  name install it. `--profile addin` and `--profile bridge` keep their
  contents.
- `revit-addin-test` and `revit-addin-release`: the places that read journals
  point to the new skill for the full procedure.

### Fixed

- Two writers of the same JSON store could lose an update or leave a file
  that is not JSON (the next update then set it aside as `.bad` and started
  from an empty document). Seen in CI on Windows as
  `FileNotFoundError: ... 'usage.json.tmp' -> 'usage.json'`. Every write now
  goes to a temp file of its own, `<name>.<pid>-<random>.tmp`, deleted when
  the write fails; temp files older than 60 seconds, the `<name>.tmp` of
  earlier versions among them, are removed after a write.
- A writer waiting for the lock gave up after 4 seconds in all and went on
  without it, also while other writers were finishing one after another. The
  4 seconds now count per holder; while the lock changes hands a writer
  waits, for at most 30 seconds (`LOCK_WAIT_LIMIT_SECONDS`).
- On Windows, a refused lock creation (the previous holder's delete still
  pending) made a writer go on without the lock 0.1 second after the first
  refusal. A probe file now tells that case from a directory where no file
  can be created: the first waits like a busy lock, the second still gives
  up after 0.1 second.
- Stale locks: two writers taking over the same stale lock no longer delete
  each other's new lock; a stale lock that cannot be deleted no longer makes
  a writer spin without returning; a holder deletes only its own lock; a
  lock whose delete is refused on release is dated back, so the next writer
  takes it over at once instead of waiting 10 seconds.

### Known limits

- A writer still goes on without the lock, and one update can be lost (the
  file stays valid), when one holder keeps the lock for more than 4 seconds,
  after 30 seconds of continuous contention, or when hosts sharing the
  directory disagree about the time by more than 10 seconds.
- When only the lock's own name is refused while other files can be created
  (an ACL on that name), each update waits 4 seconds before going on; it was
  0.1 second.

## [0.7.1] - 2026-11-18

Skill text only: the skills now tell an agent to keep Revit responsive and to
leave the designer's mouse, keyboard and focus alone. No tool, pack format,
TaskSpec, gate or wire-format change; no Python code change.

Upgrade: `uvx --refresh revit-bridge`; for copied skill folders, run
`revit-bridge skills install` again.

### Changed

- `revit-core`, `revit-addin-dev` and `revit-bridge` skills: a new "Keep
  Revit interactive" section. Each Revit API callback does bounded model
  reads or edits and returns; network, file and log I/O, waits and pure
  computation run off the UI thread on copied values, never on live Revit
  API objects. Large operations are split at transaction boundaries, with
  the active document and cancellation rechecked before each batch.
- `revit-addin-dev`, `revit-addin-test` and `revit-bridge` skills: the
  designer keeps the mouse, keyboard and focus on the working desktop, also
  while watching a demonstration. Native picks, dialogs and the
  unsigned-add-in trust prompt are left to the designer. Simulated input
  (`test_addin_command`, the scripted session) runs only on an isolated test
  desktop. When the designer intervenes or reports unresponsive clicks, the
  input driver and its queued actions stop, the open document is kept, and
  interactive tests resume only on an explicit request.
- `revit-addin-test`, "When the user says pause": end the scratch Revit you
  started on an isolated test desktop, leave any Revit the designer is using
  open, and restore the installed add-in once no Revit holds its DLL.

## [0.7.0] - 2026-11-17

Two kinds of run in Revit that need no confirmation token, because the model
keeps nothing: `dry_run_code` runs C# in the open model and always rolls it
back, and `test_addin_command` runs a built add-in command there and restores
the model. No pack format, TaskSpec or gate change; `execute_code`,
`run_tool` and the hook are unchanged.

Upgrade: `uvx --refresh revit-bridge`, and revit-bridge-addin 0.5.0 in Revit
for the new tools; with an older add-in they answer that it does not support
them. The server instructions now say revit-bridge 0.7.

### Added

- `dry_run_code(code, parameters)`, the 17th MCP tool: runs C# in the open
  model through the add-in's `dry_run_code_in_revit` and always rolls it
  back, so it needs no confirmation and no token. The reply carries the
  add-in's keys (`success`, `rolled_back`, `result`, `error`, `diagnostics`,
  `changes` with counts by category, `failures`, `fingerprint`) plus
  `evidence_id`, `hint` and `warnings`, every key always present. Code the
  sandbox refuses never reaches Revit (`blocked`); an add-in without the dry
  run (`features.dry_run`; revit-bridge-addin 0.5.0 is the first release
  that reports it) answers `no_dry_run`; a reply whose `rolled_back` is not
  true is never a success (`dry_run_not_rolled_back`). Each dry run leaves a
  ledger line with `action: "dry_run"` and no confirmation. The gate,
  `execute_code`, `run_tool` and the hook are unchanged; the hook does not
  match the new tool.
- `dry_run_code(..., include=[...])`: local `.cs` files compiled together
  with the code (sent as `sources`, named by their base names), so an
  add-in's core-logic file is dry-run unchanged and then built as it is.
  Refused before Revit is asked: a missing file, another extension, two
  files with the same name, more than 20 files or 400 KB, text that is not
  UTF-8, a file the sandbox refuses. An add-in without
  `features.dry_run_sources` (also first reported by revit-bridge-addin
  0.5.0) answers `no_dry_run_include`. The ledger line records each file's
  name and SHA-256.
- `test_addin_command`, `zoom_view`, `capture_view` (20 MCP tools in all):
  run a built add-in DLL's command in the open model without installing it -
  picks clicked on elements by id, input from `<name>.input.json` - and
  restore the model; move the view and save a picture of it. No token, no
  gate; they need an add-in that reports `features.addin_test`,
  revit-bridge-addin 0.5.0 or later (else `no_addin_test`). The DLL must be
  a local file; the server's SHA-256 must match the add-in's
  (`dll_hash_mismatch`); `readback_code` passes the sandbox; the wait is
  `timeout_seconds` + 30 s; a reply whose `restored_clean` is not true is
  `addin_test_not_restored`. Each call leaves a ledger line
  (`action: "addin_test"`, `"zoom_view"`, `"capture_view"`). The skills
  describe the input-file convention and when to run a built DLL through the
  bridge.
- The `revit-bridge` skill has a section on dry runs and says what they
  need; `revit-addin-dev` and `revit-task-brief` dry-run the core logic
  before delivery instead of reporting "not verified in Revit" when nobody
  is there to confirm. `revit-addin-dev` keeps the core logic in its own
  file, the one that is dry-run and built.

### Fixed

- Tool descriptions were sent with the source indentation of their
  docstrings on Python 3.11 and 3.12 (19 of the 20 tools); they are now the
  cleaned docstrings on every Python version.

## [0.6.1] - 2026-11-09

Fixes for a server that outlives Revit, for Chinese-language Windows, and for the files the package keeps on disk. No tool, pack format, TaskSpec or wire-format change. The `websockets` dependency is gone (nothing imported it). Hosts: `DeviceStore` update methods now raise `OSError` when `devices.json` cannot be read, instead of treating it as empty.

### Removed

- The `websockets` runtime dependency: nothing in the package imports it (the
  add-in client speaks raw TCP). Runtime dependencies are now `mcp`,
  `pydantic` and `pyyaml`.

### Fixed

- After Revit restarted, every call failed with "Revit add-in closed
  connection" until the MCP server itself was restarted. A call whose
  exchange did not complete (connection closed or reset, no reply in time,
  cancelled) now drops the connection, and the next call opens a new one;
  the request is never sent again, since Revit may have run it.
- A capability pack was refused for good after two attempts made while Revit
  was not reachable: they counted as pack failures, the health check
  answered `write_new_code` and `run_tool` refused the pack across restarts.
  A pack's failure count now moves only on Revit's replies and on failed
  validations; a refused, lost or timed-out connection is still recorded in
  the ledger when the token was used, but does not count against the pack.
- `revit-bridge check` crashed with `UnicodeEncodeError` on a Chinese Windows
  when its output was piped or redirected and the document title held a
  character outside GBK. `check`, `guidance` and `skills` now write by one
  rule: UTF-8, nothing can fail to encode, and `check`'s JSON is ASCII
  (escaped) unless it goes to a console, so it parses in every code page,
  Windows PowerShell 5.1 included. `guidance` on a pipe now writes UTF-8.
- `collect_logs.ps1` (`revit-addin-release`) read a BOM-less UTF-8 `.addin`
  in the ANSI code page under Windows PowerShell 5.1, so on a profile path
  with Chinese characters it reported the add-in DLL as MISSING; manifests
  and `PackageContents.xml` are now read as XML (their declaration picks the
  encoding). It also always ended the other-profiles section with "(none
  readable)", printed "copied" for a copy that failed (now "copy FAILED"
  with the reason) and let two files of the same name overwrite each other
  (the second is now kept as `name~2.ext`).
- The evidence ledger lost a record holding U+2028, U+2029 or U+0085, and a
  line cut by a crash mid-append broke `evidence` for every record; lines
  are now split on newlines only and a bad line costs only itself.
- A multi-megabyte add-in reply was reassembled in quadratic time (5 MB took
  27 s and blocked the server); it is now read in one linear pass.
- `guidance index` died with a bare `UnicodeDecodeError` on a SKILL.md saved
  as GBK while `guidance check` said 0 problems; both now report
  `<path>: not UTF-8` and exit 1.
- `journal_tail.py` printed a GBK or UTF-8 journal that ends mid-character
  (a hung Revit still writing it) as cp1252 junk; one cut character no
  longer changes the encoding.
- An update of `usage.json` or `auth/devices.json` read a transient sharing
  violation as an empty file and wrote that back (every paired device
  gone); it now retries and then fails without writing, keeps a file that
  does not parse as `<name>.bad`, and fsyncs before replacing.
- A user pack file that cannot be read, named like a built-in pack, made
  `run_tool` say "Tool not found" for a tool `list_tools` showed; the
  built-in pack is used and the run carries a warning naming the file.
- `skills install --force` removed the old skill before copying the new one,
  so a failed copy left neither; the copy is now made aside and swapped in.
  `--to` naming an existing file is a clear error (exit 2), not a traceback.
- `addin_snapshot.py` kept a backup that failed halfway as "the first one",
  without `hashes-before.txt`; the copy is now renamed into place only when
  complete.
- `new_addin.py` left a partial project after a failed write, so the next
  attempt said "already exists"; the project is built aside and renamed. Its
  error line is ASCII, whatever the system language.
- A redeemed confirmation token whose pending file could not be deleted
  (held by a scanner) was accepted again after a server restart; the file is
  now rewritten as redeemed, or the token is refused when neither works.
- `REVIT_BRIDGE_PORT=abc` made `revit-bridge check` and
  `revit://connection-status` raise `ValueError`; they now report
  `disconnected` with the message.
- The CI forbidden-dependency check did not list `langchain` and
  `google.generativeai`, which the package test forbids; a test now keeps
  the two lists identical.
- A validator whose read-back lost the connection or got no reply still
  counted the run against the pack; only a read-back Revit answered counts
  now (the validation and the ledger line are unchanged).
- A `usage.json` or `devices.json` saved with a BOM (Notepad, Windows
  PowerShell 5.1) was taken for corrupt and the next update dropped its
  content; a BOM is now accepted. A file that does not parse is kept as
  `<name>.bad`, then `.bad.2`, `.bad.3`, ..., never over an earlier copy.
- A writer waiting on the lock of `usage.json` or `devices.json` could go on
  unlocked while a slow but live holder was still updating, losing that
  update; a holder's retries now total at most 1.5 s and a waiter waits 4 s.
- A reconnect could replace the connection under a request in flight, and
  concurrent connects could each open a connection; connecting now waits
  for the request in flight. A reply nested too deep for `json` to parse
  raised `RecursionError` out of the client; it is dropped like any
  unparsable reply.
- `revit-bridge check`, `guidance` and `skills` raised `AttributeError` when
  there is no stdout (pythonw, a host without a console); output to a
  missing or closed stream is now skipped.
- The log collector (`collect_logs.ps1`) and `revit_ps.ps1` work when started
  from a PowerShell 7 session through another program (the `.bat` run from a
  PowerShell 7 window): Windows PowerShell inherited PowerShell 7's module
  directories and lost `Get-FileHash`, and could lose `Compress-Archive` (no
  zip at all) and `Get-CimInstance` (no Revit listed).
- On Python 3.14 (Linux, macOS) every `revit-bridge` command died in argparse
  with `ValueError: I/O operation on closed file` when started with a closed
  stdout, and on every version `--help`, `--version` and argument errors
  raised on a closed stdout or stderr: a missing or closed standard stream
  is now a sink for the CLI call, and `serve` without a usable stdout (its
  MCP transport) says so on stderr and exits 1. CI now also runs Python
  3.14, and the release job runs on 3.14 instead of the runner's default.

## [0.6.0] - 2026-11-08

The skills now follow an add-in phase by phase, and every phase works with or
without the bridge. No tool, pack, TaskSpec or gate change; a 0.4 or 0.5 host
keeps working unchanged.

Upgrade: `uvx --refresh revit-bridge`. In a repository that already holds the
0.5.0 skills, run `uvx revit-bridge skills install --profile addin --to
<dir> --force` to replace `revit-addin-dev` and add `revit-addin-test` and
`revit-addin-release`; the test and release references and scripts moved out
of `revit-addin-dev` into those two.

### Added

- `revit-addin-test` skill, the test phase: run the compiled add-in in a real
  Revit without disturbing anyone else on the machine, one scripted session,
  base against branch, when Revit is stuck, what a passing build matrix is.
  Holds `references/in-revit-autotest.md`, the test half of `diagnostics.md`
  and the read-only `revit_ps.ps1`, `window_list.ps1`, `journal_tail.py`,
  `addin_snapshot.py`.
- `revit-addin-release` skill, the release phase: multi-year release build,
  obfuscation, installer and registration, acceptance on a real machine, the
  review record with its four-cell table, and support when a user of the
  shipped add-in reports "no tab", "no response" or "still the old version".
  Holds `references/release-and-field-test.md`, the new
  `references/user-machine-support.md` (locate the broken segment, read logs
  from another machine, answer in three parts, keep a known-issues ledger, what
  the add-in must log), the release half of `diagnostics.md` and the new
  read-only collector `scripts/collect_logs.ps1` + `collect_logs.bat`, which
  zips an add-in's registrations, DLL versions, Revit releases (registry and
  `Revit.exe` version, so a `.5` shows), recent journals with key-line counts
  and the add-in's own logs on a user's machine.
- A components table in each phase skill (`revit-task-brief`,
  `revit-addin-dev`, `revit-addin-test`, `revit-addin-release`): the path
  without revit-bridge is the default and complete on its own; the table says
  what the MCP server with the `revit-bridge` skill, the revit-bridge-addin or
  `revit-api-docs` add.
- `revit-bridge skills install --profile addin|bridge|all`: `addin` copies
  the four phase skills for an add-in repository without the server, `bridge`
  the two server skills; names and a profile add up.
- Plugin listing files for Anthropic's directory and skills.sh: `plugin/README.md`
  (what the plugin runs and where data goes), `plugin/.claude-plugin/icon.png`,
  `icon` / `documentationUrl` / `supportUrl` in `plugin.json`, and `skills.sh.json`
  at the repository root so `npx skills add revitbridge/revit-bridge` finds
  `plugin/skills`.
- `tests/test_skills_layout.py`: skill names and descriptions, components
  tables, every relative link resolves inside its own skill, scripts ASCII
  without BOM.

### Changed

- `revit-addin-dev` is the coding phase only: continue or start a project,
  runtime per Revit version, the five things settled before building, the
  code shapes and `coding-rules.md`, and a written hand-over to the test and
  release phases. Its description keeps the coding triggers. A file in
  another skill is named with its skill, never linked by a relative path.
- `revit-addin-dev` after a tester reviewed 0.5.0 against a real add-in
  repository: `journal_tail.py` no longer prints Revit's own `Export`
  registration lines; the acceptance section says how to treat a `.5` (.NET 10)
  test machine with a `net8.0` build; ending your own Revit is
  `CloseMainWindow()` first and `taskkill` only for a scratch document a minute
  later; `addin_snapshot.py` and the autotest reference cover both directories
  of a machine-level classic install; `RibbonProfile` and `origin/main` are
  marked as placeholders for the project's own names; "registered is not
  loaded" and "no journal trace at all" have their causes listed.
- `revit-task-brief`: a new `AddInId` only for a new project; an existing
  project keeps its identity.
- `plugin/.mcp.json` pins the server to the released package
  (`uvx revit-bridge==0.6.0`); the directory validator rejects an unpinned
  launcher. Bump it with every release, next to `version` in `plugin.json`
  (`tests/test_package.py` asserts they match).
- The confirmation hook runs `uv run --no-project --frozen` (same behaviour;
  the validator requires `--frozen` or `--locked` on `uv run`).
- The server instructions say revit-bridge 0.6; the `revit-bridge` skill still
  requires 0.4 or newer.

## [0.5.0] - 2026-11-07

Skills that install anywhere and a much larger `revit-addin-dev`. No tool, pack,
TaskSpec or gate change; a 0.4 host keeps working unchanged.

Upgrade: `uvx --refresh revit-bridge`. New command `revit-bridge skills list|install`
copies the four skills into any agent's skills directory. `revit-addin-dev` gains
the release, coding-rule and in-Revit test references with four read-only helper
scripts; `revit-task-brief` is new since 0.4.2. The server instructions now say
revit-bridge 0.5; the `revit-bridge` skill still requires 0.4 or newer.

### Added

- `revit-bridge skills list|install`: lists the bundled agent skills and
  copies complete skill folders into any skills directory
  (`--to .claude/skills`, `~/.claude/skills`, `.agents/skills`), all of
  them or by name, refusing to overwrite an existing folder unless
  `--force`. README section "Install the skills in another project" with
  one line per host.
- Guidance lessons from the dsh hand tests (36 generated add-ins, 2026-10):
  `revit-mep/pipe-rebuild-keeps-diameter` (`Pipe.Create` takes no size;
  split with `PlumbingUtils.BreakCurve`, copy `RBS_PIPE_DIAMETER_PARAM`) and
  `revit-elements/wall-inserts-no-overlap` (check `FindInserts` before
  `NewFamilyInstance`). Both Right snippets pass `check_code` on Revit 2026.5.
- README section "Use from dsh (DeepSeek Harness)": profile patch, skills
  folder, attended versus unattended runs.
- `revit-task-brief` skill: rewrites a designer's one-sentence request for an
  add-in or model change into a testable brief before any code (numbered
  behaviour, inputs with units and defaults, cancel and failure rules, facts
  that must come from the open project, deliverables and framework, what the
  implementer verifies versus what a person checks in Revit, decisions taken).
  Includes a template and a worked pipe-jog example. Drawn from the detailed
  prompts of the dsh host evaluation, where they constrained the generated
  add-ins well.

- `revit-addin-dev` references `release-and-field-test.md` and `diagnostics.md`:
  lessons from the first release of a ten-year add-in (2026-11): names
  resolved from strings at run time, one DLL per Revit release and
  out-of-process helpers for mixed-mode libraries, what a passing build matrix
  is, obfuscation settings for XAML/JSON add-ins and how to verify them,
  classic manifest versus bundle and the `Duplicate addins` trap, the
  "installed but not in Revit" order of checks, acceptance on a real machine
  (saved copy, four-cell table, shared-machine rules), out-of-process helper
  diagnosis, review-record rules, and journal grep patterns.
- `revit-addin-dev` reference `coding-rules.md`: twelve groups of C# and
  Revit API rules, each written after a branch review found the defect
  (six packages, four review rounds, 2026-10 to 2026-11): transactions that
  roll back clean and leave no types behind, decisions by identity not text,
  one dialog per error and `Cancelled` on Escape, "nothing" is not zero,
  per-item tolerance and explicit units for external data, rectangles by
  edges not diagonals, no string reflection on own types, version branches
  and dependencies, sign-in clients (only 401/403 revoke), out-of-process
  helper contracts, commits that pass review, and a hand-over checklist.
- `revit-addin-dev` reference `in-revit-autotest.md` and four read-only helper
  scripts (`revit_ps.ps1`, `window_list.ps1`, `journal_tail.py`,
  `addin_snapshot.py`): scripted test sessions in a real Revit on a shared
  machine (list running Revits first, snapshot the install, install only the
  year under test, end only the pid you launched, restore and verify),
  base-versus-branch comparison with masking and id mapping, hang diagnosis
  (the dialog Revit waits on, decoded journal, RevitWorker state, three known
  dialogs and their causes), probes, pitfalls, timings and the hand-over.

### Changed

- `revit-addin-dev` SKILL.md gains a "Release and test on a real machine"
  section, a pointer to the coding rules in "Implement in the correct
  runtime", and a release-triggering description; `addin-development.md`
  adds `Parameter.Set` returning `false`, `AsDouble()` on unset parameters
  and identifying failures by `FailureDefinitionId`.
- `revit-task-brief` and `revit-addin-dev` carry five non-negotiables learned
  from the hand tests: transactions closed on every path with
  `FailureHandlingOptions`, inserts never overlap, rebuilt elements keep their
  properties, a UI that reports every refusal and failure, and core logic run
  in the open model before delivery (or reported as not verified).

## [0.4.2] - 2026-10-26

Documentation for revit-api-docs 0.3.0 / `v1.1-data` and a UTF-8 stderr log. No tool, pack or skill-contract change.

### Changed

- README ("Pair with revit-api-docs") and the `revit-bridge` skill ("API
  lookup") follow revit-api-docs 0.3.0 and its data set `v1.1-data`: a 267 MB
  download that adds constructor and interface member pages, Jev reranking
  whenever `TYPESAFE_API_KEY` is set (Cohere optional), and an optional
  embedding key that fuses vector and keyword search for multi-step requests,
  with the measured nDCG@5 figures. The skill says how to query constructors
  (`XYZ(Double, Double, Double) Constructor` or
  `new Transaction(document, name)`) and interface members
  (`IExternalEventHandler.Execute`), and how to tell a host still on
  `v1.0-data` (no constructor pages; its first line also says Revit 2026).
  Documentation only.

### Fixed

- `revit-bridge serve` writes its stderr log as UTF-8 (it followed the console
  code page, GBK on a Chinese Windows, so hosts reading it as UTF-8 saw
  mojibake); stdout, the MCP transport, is unchanged.

## [0.4.1] - 2026-10-26

A patch on 0.4.0: the verification tools and ledger record the document fingerprint, a run-time exception points the model at the fix lessons for that exception (E3), two exception lessons, and a value missing from a truncated candidate list is a `model_fact` question.

### Added

- Ledger lines and `plan_verification` plans: `document` gains
  `fingerprint`, the `get_project_snapshot` fingerprint of the document
  (title, Revit version, levels). `execute_code` and `run_tool` read the
  levels with one more read-only query before the code runs (a pack with
  preconditions takes it from the snapshot it already reads); when that read
  fails the fingerprint is null with a `document: fingerprint skipped: ...`
  warning and the execution goes on. Lines written before keep their two
  keys; `evidence` and `validate` read both alike.
  `revit_bridge.snapshot.query.LEVELS_CODE` is the C# of that levels read,
  and `revit_bridge.snapshot.project.levels_of` parses its rows.
- Run-time exceptions lead to lessons (E3): when `execute_code` or `run_tool`
  fails (not a refusal) and the error names .NET exception types, `hint` says
  `call get_guidance(stage="fix", exceptions=[...])` with those names, then
  that the changed code needs `check_code` and a new confirmation; a pack's
  retry advice follows. Without such a name the hint is what it was, and the
  reply has no new keys. `revit_bridge.guidance.scan.exception_types(error)`
  finds the names (full or short, in order, each once; the bare word
  `Exception` and quoted names do not count);
  `revit_bridge.execution.failure_hint` writes the hint.
- Two seed lessons with `triggers.exceptions`, each body under 2300 bytes,
  checked against the revit-api-docs data set (Revit 2026), the RevitAPI.xml
  of seven builds 2024.0-2027.2, and a compile of their code in the
  `execute_code` wrapper against 2024.0, 2025.0 and 2026.4:
  - `revit-families/activate-symbol-before-placement` - activate an inactive
    `FamilySymbol` before `NewFamilyInstance`
    (`Autodesk.Revit.Exceptions.ArgumentException` "The symbol is not
    active"; `InvalidOperationException` for a level-based family placed
    without a level);
  - `revit-elements/floor-ceiling-type-and-level-ids` - `Floor.Create` /
    `Ceiling.Create` need a FloorType / CeilingType id and a Level id
    (`ArgumentException` otherwise).

  The two categories' `SKILL.md` lesson indexes are regenerated.

### Changed

- Instructions (server rendering), step 8: a failed run whose `hint` names
  `get_guidance` - call it before fixing, then `check_code` and confirm
  again (one line). To stay within 60 lines the Notes name only the
  `revit://connection-status` resource (the other three are still served).
  The `revit-bridge` skill's step 8 says the same in one paragraph: report the
  failure, read the lessons, then `check_code`, a new verification plan, a new
  card and a new confirmation; after a pack, write `execute_code` C# instead.

- `reconcile`: a value that is not among the names of a truncated candidate
  list (a snapshot lists at most 50 types of a category) is now a
  `model_fact` question - query that category first, ask only if the name is
  still not there - and its `why` says so. The conflict is still
  `ambiguous`; every other `ambiguous` value is still a `user_intent`
  question.

### Fixed

- `verify_execution` took two open documents with the same title and Revit
  version for one: the plan's and the execution's documents now compare by
  fingerprint (`document_changed` when the levels differ). Title and version
  still decide when either side has no fingerprint (an older line, a failed
  levels read), when the plan was made after the execution, and for the
  document read at verify time - the executed code may itself add or move
  levels. `revit_bridge.verification.flow.same_document` holds the rule.

## [0.4.0] - 2026-10-26

Writing Revit code through the bridge: `check_code` compiles `execute_code` C#
in Revit without running it, `get_guidance` serves lessons chosen by rules
instead of a model, `plan_verification` and `verify_execution` read the
outcome of an execution back, and every question says who can answer it.

**Upgrading from 0.3** (`uvx --refresh revit-bridge`): four new read-only
tools without a token - `check_code` (its `guidance` holds lesson bodies),
`get_guidance`, `plan_verification`, `verify_execution`; the instructions are
reworded and name 0.4, and the skill needs 0.4; questions gain `kind` and
`blocks`, and `reconcile` also asks about ambiguous or unknown pack values;
the data directory gains `verifications/`. Other replies only gain keys.

### Added

- `check_code(code, parameters)` MCP tool (read-only, no token): compiles C#
  for `execute_code` inside Revit without running it, through the add-in's
  `check_code_in_revit`, after the local sandbox review (a blocked pattern
  never reaches Revit). The reply (`schema_version` 1) has `checked`,
  `compiled`, `blocked`, `capability`, `reason`, `diagnostics` (line and
  column in the user's code), `truncated`, `fingerprint`, `hints`,
  `guidance`, `environment` and `warnings`. `checked: false` means the code
  was not pre-compiled: an older add-in, or the capability is unknown.
  Package API: `revit_bridge.checking.check_code(client, code, parameters,
  library=...)`.
  - `hints`: one per distinct CS1061, CS0117, CS0246, CS0103, CS1501, CS1503
    or CS7036 diagnostic, naming the Revit version. A hint for an error that
    names an API ends with: if the host has the revit-api-docs MCP server,
    query it with `search_revit_api` before changing the code and cite the
    data set version from its first output line (e.g. data set: Revit 2026);
    without that tool, mark the API as unverified.
  - `guidance`: lessons from the guidance library, without a model, in the
    `get_guidance` item shape. On compile errors: up to two `fix` lessons
    with their bodies, chosen by the diagnostic ids, their symbols and the
    API names in the code (comments and string literals skipped); an error
    code pairs only with the diagnostics' own symbols, never with a name
    from the code, so the lesson about the reported error comes first; each
    body is at most 2400 UTF-8 bytes, and a cut one has `truncated: true`
    and ends with the line `[truncated: get_guidance(mode="read",
    ids=["<id>"])]`. When the code compiles: up to five `write` lessons as
    pointers (`summary`, no body). The Revit version in `environment` drops
    lessons for other versions and marks the rest `verified`. Not checked or
    blocked: empty. A library that does not load: empty, with the warning
    `guidance_unavailable: <first problem>`. Package API:
    `revit_bridge.guidance.pointers` and
    `revit_bridge.guidance.code_symbols`.
- `revit_bridge.revit.capabilities.discover(client)`: the add-in's
  `get_bridge_capabilities` as `supported`, `unsupported` (JSON-RPC -32601:
  an older add-in) or `unknown` (no connection, wrong token, timeout, any
  other error), the original error kept in `reason`. Cached per connection;
  `RevitClient.connection_generation` counts connects.
- `revit_bridge.revit.environment.get_environment(client)`: Revit version,
  runtime and Kit from the capabilities, or on an older add-in from a probe
  snippet over `send_code_to_revit` (needs an open document, runs in a
  transaction). `error` names why facts are missing (`no_document`,
  `read_only`, `auth`, `timeout`, `unreachable`, ...), never "no Kit".
- `get_guidance` MCP tool (read-only, no token): lessons for writing Revit
  code, chosen and ordered by rules, without a model. `mode="recommend"`
  takes a `stage` (`orient`, `write`, `fix`, `port`, `verify`) and the
  signals of the moment (`symbols`, `revit_categories`, `errors`,
  `exceptions`, `skill_categories`, `revit_version`, `seen_hashes`) and
  answers within a budget (5 lessons, 12000 UTF-8 bytes); every item carries
  `id`, `revision`, `hash`, `layer`, `applicability` and `why`. An error
  code counts only together with a symbol. `mode="index"` lists every lesson
  without bodies, `mode="read"` returns full texts by id. Resource
  `revit://guidance/index`: one line per lesson. Lessons with an error hit
  (`why` has an `error:` entry) come before the others, each group in
  category order, `order`, id. `recommend` and `pointers` take an optional
  `error_symbols` (package API only, not a `get_guidance` parameter): when
  given, an error code pairs only with them; otherwise with `symbols`.
- Guidance content format v1 in `plugin/guidance/` (in the wheel as
  `revit_bridge/guidance_content`, found by `paths.guidance_dir()`):
  `guidance.yaml` (category order, the `always` category, budget), one
  directory per category with a `SKILL.md` (`name` and `description` only)
  and `lessons/<slug>.md` with a validated front matter (id, revision,
  stage, kind, Revit version range, triggers). An invalid root is rejected
  as a whole, every problem listed; the tool then answers `{"error":
  "guidance_invalid", "problems": [...]}`. Package API:
  `revit_bridge.guidance` (`load`, `recommend`, `index`, `read`). Writing
  rule: a lesson body should stay at or under 2300 UTF-8 bytes (noted in
  `revit-core/SKILL.md`); the loader lists larger bodies in
  `Library.warnings` without rejecting them.
- Seed guidance: eleven categories (`revit-core`, `revit-collect`,
  `revit-params`, `revit-geometry`, `revit-families`, `revit-elements`,
  `revit-structure`, `revit-mep`, `revit-views`, `revit-addin`,
  `revit-verify`) and thirteen lessons in the first four: the `execute_code`
  snippet contract, internal units, `ElementId.Value`, the bridge-owned
  transaction, the Revit 2024-2027 runtime matrix, collector filters,
  instances versus types, the selection, parameter lookup and storage types,
  built-in parameters, wall location curves, curve length and
  `Line.CreateBound`. API facts are checked against the Revit 2026 API
  documentation data set and the Revit API assemblies 2024-2027. Every seed
  lesson keeps the writing rule and has a `summary`, from which its category
  index is generated; `revit-core/snippet-contract` (with a `## Contract`
  section), `revit-collect/collector-needs-filter`,
  `revit-params/lookup-parameter-storage-type` and
  `revit-params/builtin-parameter-first` are at revision 2 (2282, 2295, 2281
  and 2290 bytes).
- Guidance layers: `get_guidance` and `check_code` read the packaged lessons
  (framework) plus a company (`REVIT_BRIDGE_GUIDANCE_COMPANY`), a project
  (`REVIT_BRIDGE_GUIDANCE_PROJECT`) and a personal (`<data dir>/guidance`)
  directory with the same layout, each optional. The same id in a higher
  layer replaces the lower lesson whole (`index` lists the replaced one in
  `omitted` as `overridden_by:<layer>`); a company lesson with `enforced:
  true` is kept (warning `enforced_kept: <id> ignored <layer>`). A higher
  layer's `guidance.yaml` may reorder or add categories and add `always`
  categories, never set the budget. A layer that fails validation is left
  out alone (warning `layer_invalid: <layer>: <first problem>`); the
  framework still answers. `supersedes` now takes effect (`omitted` reason
  `superseded_by:<id>`), across layers; a `supersedes` cycle rejects the
  library. Every `get_guidance` reply's `warnings` start with the layer
  warnings. Package API: `guidance.load_layers`,
  `paths.guidance_layer_dirs()`.
- `revit-bridge guidance check [DIR ...]` (validate the layers; every
  problem and warning, exit 1 on a problem), `guidance index [DIR]
  [--check]` (rebuild the generated parts: each category's `## Lessons`
  index, the native skill export and the skill's contract block; `--check`
  exits 1 when something is out of date) and `guidance explain --stage S`
  (`--code`, `--errors`, `--symbols`, `--categories`, `--exceptions`,
  `--revit`, `--inline`: what `get_guidance` would recommend, with `why`,
  bytes and omitted lessons; no model, no Revit, no lesson bodies printed).
- Lesson front matter: an optional one-line `summary` (at most 160
  characters), the lesson's line in its category index; format version
  stays 1. Every seed lesson has one.
- Native skill export: `plugin/skills/revit-core/` is generated, byte for
  byte, from `plugin/guidance/revit-core/` by `guidance index` (and ships in
  the wheel under `revit_bridge/skills/revit-core`); no other category is
  exported.
- `plan_verification(template, params)` and `verify_execution(evidence_id,
  verification_id)` MCP tools (read-only, no token; they run only the
  bridge's own read-only probes): a read-back check for `execute_code` from
  one of three templates - `created_ids` (`{category}`: the ids the code
  returns exist in that category), `count_delta` (`{category, expected}`:
  the instance count moves by exactly `expected`; the baseline is counted
  when the plan is made) and `param_equals` (`{category, checks: [{param,
  expected, unit, tolerance}]}`: parameter values on the returned ids). A
  plan records the open document and is good for 30 minutes and one check
  (`<data dir>/verifications/`, one JSON file each); a bad template is
  `{"error": "invalid_template", "problems": [...]}` and writes nothing.
  `verify_execution` returns `{verified, template, checks, before, after,
  evidence_id, verification_id, verification_evidence_id, error}`; it
  refuses without consuming the plan on `unknown_evidence`, `not_executed`,
  `unknown_verification`, `verification_used`, `verification_expired`,
  `document_changed` and `revit_unreachable`. `execute_code`, the TaskSpec
  and the confirmation token are unchanged. Package API:
  `revit_bridge.verification` (`plan`, `verify`, `VerificationStore`),
  `paths.verifications_dir()`.
- Evidence ledger: a check is a line of its own with `action` and `tool`
  `"verify_execution"`, the report in `validation`, and two fields only such
  lines have, `evidence_id` (the execution) and `verification_id` (the
  plan); `evidence(tool="verify_execution")` lists them. Every other line
  keeps exactly the spec-9 fields.
- Question shape v1: `missing_params` and `reconcile` questions carry `kind`
  (`user_intent`: the designer answers; `model_fact`: check the model first;
  `technical`: reserved, never produced) and `blocks` (the steps an open
  question holds up: `spec`, `execute`, `build`), after the existing keys;
  `Question(...)` without them defaults to `user_intent` and `["spec",
  "execute"]`. The bridge keeps no waiting state: an answer goes into the
  TaskSpec as `source: answer`.
- `revit-addin-dev` skill for developing independent C# Revit add-ins with
  optional bridge context and prototype checks. Includes existing-project
  guidance, snippet-to-command conversion, and a standalone project
  generator for Revit 2024/2025/2026, including the 2025.5/2026.5 .NET 10
  updates, with no automatic installation. Generated builds reject
  incompatible API years and .NET 8/.NET 10 reference combinations before
  dependency resolution.
- `revit-addin-dev`: Revit 2027 starter (`--revit-version 2027`,
  `net10.0-windows`, .NET 10 only; `2027.5` and other unlisted releases are
  rejected). A 2027 build accepts only 27.x API assemblies and rejects any
  target other than `net10.0-windows`; it omits the 2025/2026 .NET 8/.5
  checks, which would reject the Revit 2027 API (27.0.x) as earlier .NET 8
  references. The references add the .NET 10 SDK, `global.json`, the 2027
  isolation types and manifest settings (not used by the starter manifest),
  .NET 8's end of support on 2026-11-10, and the bridge's
  `environment`/`capability` reply as the source of the connected Revit
  version. The unchanged 2027 starter has been loaded in Revit 2027.0.1 and
  its read-only command run once; the references add that Revit 2027 loads
  all-users manifests from Program Files, not from ProgramData.
- `revit-addin-dev` starter writes a `global.json` next to the project in the
  shape of Autodesk's Revit 2027 sample: `10.0.100` with `rollForward: minor`
  for 2025.5, 2026.5 and 2027 (a .NET 10 SDK), and `8.0.100` with
  `rollForward: latestMajor` for 2025 and 2026 (any SDK 8 or newer; a newer
  SDK downloads the `net8.0` targeting pack on first restore); none for 2024.
  The generated `.csproj` and `.addin` are unchanged.

### Changed

- `revit-bridge check` and `revit://connection-status` also report
  `capability` and `environment`; the exit code still follows `reachable`.
  `check_connection(settings, environment=False)` keeps its reply unless
  asked, so a host's health check sends no extra request.
- `get_project_snapshot` and `query` say categories are OST_* names
  (`OST_Walls`).
- Instructions, both renderings: a snippet contract in Notes (`document` and
  `parameters` in scope, the default usings, the reference whitelist without
  a JSON library, the refused symbols, the open transaction, `return
  <object>;`, OST_* categories). The server rendering has the model call
  `check_code` for `execute_code` before the card, and write "not
  pre-compiled locally" on the card when `checked` is false; the
  `revit-bridge` skill follows the same flow.
- The snippet contract has one source, the lesson
  `revit-core/snippet-contract`: the "Snippet contract" note of both
  instruction renderings is rendered from its `## Contract` section, the
  `check_code` and `execute_code` descriptions carry its `summary`, and the
  `revit-bridge` skill's contract block is written by `guidance index`.
  Should the packaged lesson not load, the exported copy is used, then a
  pointer to the lesson, with a warning. `check_code`'s CS0246 hint takes
  its list of usings from the same section.
- The server rendering and the `revit-bridge` skill call `get_guidance` at
  three points: at the start of a task (`stage="orient"`), before writing
  `execute_code` C# (`stage="write"` with the API symbols and OST_*
  categories) and after `check_code` errors (`stage="fix"` with the error
  ids and symbols). To stay within 60 lines, step 6 of the server rendering
  no longer lists the rule names and step 7 no longer names
  `confirmation_invalid`.
- The server rendering and the `revit-bridge` skill read the lesson bodies
  in `check_code`'s `guidance` before changing code
  (`get_guidance(mode="read")` for a `truncated` one, `stage="fix"` for
  more) and treat the pointers of a clean compile as optional reading.
- Instructions (server rendering) and the `revit-bridge` skill: for
  `execute_code`, `plan_verification` before the confirmation, shown as one
  line under the card ("will not be verified" when no template fits), and
  `verify_execution` after the execution; the report is exactly one of
  executed and verified / executed but verification failed / executed, not
  verified. `run_tool` keeps its pack's validator. To stay within 60 lines,
  a section heading is no longer followed by a blank line and step 1 is one
  line, in both renderings.
- `param_equals` validator: an opt-in `tolerances` keyword (used only by
  `verify_execution`); every capability pack compares and reports as before.
- `missing_params`: a Revit-sourced parameter without candidates is asked
  with no options and a `why` that says Revit returned none. Every question
  is `user_intent` and blocks `spec` and `execute`.
- `reconcile`: an `ambiguous` value of a pack parameter is also a
  `user_intent` question (options: the matching names), a `not_found` one a
  `model_fact` question (options: what the snapshot lists); stale snapshots,
  missing units and an unknown tool stay conflicts only, and no parameter is
  asked twice. `ready` is unchanged.
- Instructions (both renderings, step 3) and the `revit-bridge` skill: never
  re-ask what is known; `model_fact` means query first; pause only the steps
  in `blocks`; an answer is `source: answer`; a changed request voids what
  it touched until `reconcile` runs again. The `revit-addin-dev` skill lists
  five things to settle before building a standalone add-in (output rules,
  scope, target Revit version, install location, cancel and empty selection)
  and asks about the open ones first.
- The `revit-bridge` skill needs a 0.4 server (`check_code`, `get_guidance`,
  `plan_verification`) and says how to go on with a 0.3 one ("not
  pre-compiled locally", no guidance, "executed, not verified"). A new "API
  lookup" section: when to call `search_revit_api`, how to read its `Rerank:
  ...; data set: Revit 2026` line (the version to cite, from revit-api-docs
  0.2) and an abstention (the data set has no relevant entry, which does not
  mean the member is missing: `check_code` decides), and what to say when
  the connected Revit is not the data set's release. README: "Pair with
  revit-api-docs" (both servers in one config, the 335 MB first download,
  Jev). The plugin's `.mcp.json` still starts only `revit-bridge`.
- Plugin 0.4.0 (`plugin/.claude-plugin/plugin.json` and the marketplace
  entry, which still said 0.2.0): an installed plugin updates to the new
  `revit-core` and `revit-addin-dev` skills and the reworded `revit-bridge`
  skill.

### Deprecated

- `revit_bridge.auth.tokens` (the slot helpers `slot_token_required`,
  `load_slot_tokens`, `verify_slot_token`, `parse_handshake_token`) and the
  `MCP_BRIDGE_SLOT_TOKEN*` environment variables: deprecated since 0.3;
  removal planned for 0.5 (0.3.0 announced it for 0.4). They still work in
  0.4; use `revit_bridge.auth.devices`.

### Fixed

- `missing_params`: a known value of null or a blank string no longer hides
  the question (0, false and 0.0 still answer it).
- Both instruction renderings still said "revit-bridge 0.2" in 0.3.0 (and
  the `revit-bridge` skill "0.2 or newer"); they now say 0.4.

## [0.3.0] - 2026-09-22

Authorization per device: a pairing code turns one add-in installation into a
device with its own token, a confirmation and a ledger line say which device
they belong to, and ad-hoc code asks the designer on the device before it
runs.

### Added

- `revit_bridge.auth.devices`: `DeviceStore` (`<data dir>/auth/devices.json`)
  with `create_pairing`, `redeem`, `verify_device`, `verify_browser`,
  `revoke`, `touch`, `list`, `purge`, and the models `PairingCode`, `Device`,
  `Redeemed` plus `DeviceError("invalid_code")`. A pairing code is
  `XXXX-XXXX` from an alphabet without `0/O/1/I` and lasts ten minutes; the
  code, the device token and the browser key are returned once in plain text
  and stored only as sha256, compared in constant time. Exported from
  `revit_bridge.auth`.
- `revit_bridge.paths.auth_dir()` - `<data dir>/auth`.
- `revit_bridge.jsonfile.LockedJsonFile`: the locked read-modify-write and
  atomic replace `usage.json` had, now shared with `devices.json`.
- `RevitClient.send_code(code, parameters, confirm=...)` and
  `send_command(method, params, timeout=...)`; `RevitResponse.error_code`
  carries the JSON-RPC error code the add-in answered with.

### Changed

- **Breaking (hosts that call the package API).** A confirmation and an
  execution belong to a *scope*: the `device_id` it runs on, or `"local"`
  for the add-in on this machine.
  - `Confirmation` gains `scope` (default `"local"`) and `card`;
    `Gate.issue(spec, confirmed_by, channel, scope="local")` and
    `verify` / `consume` / `redeem(token, projection, scope="local")` refuse
    another scope with `GateError("mismatch")` - the same reason as tampered
    parameters, so a refusal never says whose token it was.
  - The ledger record gains `scope` (after `host`);
    `Ledger.recent(limit, tool, scope=None)` filters on it. Lines written by
    0.2 have no `scope` and read as `"local"`.
  - `run_pack` / `run_code(..., scope="local")` verify, consume and record
    under that scope; `revalidate(..., scope=None)` answers
    `{"error": "scope_mismatch"}` for a record from another one.
  - The MCP server passes none of them and keeps the local defaults, so its
    tool replies are unchanged.
- **Breaking (the add-in protocol).** `run_code` adds `confirm`
  (`{kind: "execute_code", title: "revit-bridge", message: <the confirmed
  spec card, else the first 200 characters of the code>}`) to the
  `send_code_to_revit` params, and that one request waits
  `max(REVIT_BRIDGE_TIMEOUT, 180)` seconds for the designer's answer.
  `run_pack`, the probes and the reads send no `confirm`, so the policy is
  the package's and does not depend on a client setting. An add-in that
  answers `-32001` ("declined on device") gives
  `ExecutionResult(success=False, error="declined_on_device")` with the
  token consumed and a ledger line. A client of `run_code` must accept the
  `confirm` keyword in its `send_code`.
- `host_instructions()`: the execution comes back "as a message from the
  host" instead of "as a tool message".

### Deprecated

- `revit_bridge.auth.tokens` (the slot helpers `slot_token_required`,
  `load_slot_tokens`, `verify_slot_token`, `parse_handshake_token`) and with
  them the `MCP_BRIDGE_SLOT_TOKEN*` environment variables: devices replace
  slots. They still work in 0.3 and are removed in 0.4 (postponed to 0.5).

## [0.2.1] - 2026-09-21

The execution flow as a package API, so the web host (phase 6) runs the same
gate, preconditions, validators and ledger as the MCP server instead of a
copy.

### Added

- `revit_bridge.execution`: `ExecutionResult` (the MCP tools' JSON shape as a
  model) and `run_pack(store, gate, ledger, client, name, params, token, host,
  env)`, `run_code(gate, ledger, client, code, parameters, token, host, env)`,
  `revalidate(store, ledger, client, evidence_id)`. Dependencies are passed
  in; the host bypass is read only from the `env` a host passes (none means
  no bypass); the ledger's `host` column is the `host` argument. `run_tool`,
  `execute_code` and `validate` are thin wrappers over them.
- `revit_bridge.host_instructions()`: the model instructions for a host whose
  interface does the confirmation (`propose_spec` instead of `confirm_spec` /
  `run_tool` / `execute_code`), rendered from the same source text as
  `SERVER_INSTRUCTIONS` (`revit_bridge.instructions`).
- `revit_bridge.revit.probe`: `check_connection`, `PING_PROBE`, `CHECK_PROBE`
  (moved from `mcp_server` / `revit.client`; re-exported from
  `revit_bridge.revit`, and `revit_bridge.mcp_server.check_connection` still
  works).

### Changed

- `run_tool` / `execute_code` replies always carry the `ExecutionResult`
  keys (`tool`, `result`, `validation`, `preconditions_failed` may be null or
  empty); refusal payloads (`confirmation_required`, `confirmation_invalid`,
  not found, unhealthy, invalid parameters, blocked) are unchanged.
- `RevitClient.connect()` raises `ConnectionError` when the connect times
  out, instead of `TimeoutError`.

### Removed

- The 0.1 slot models `SlotState`, `SlotStatus`, `SlotSource`, `QuestionItem`,
  `ActionStep`, `ConstraintViolation` from `revit_bridge.spec`.

## [0.2.0] - 2026-09-21

The bridge itself: a project snapshot before interpretation, a TaskSpec in
which every parameter has a source, a one-time confirmation token instead of a
model-set boolean, a validator that declares completion, and an evidence
ledger. Breaking for hosts: `spec_confirmed` is gone (see Changed).

### Added

- Capability pack v1 (`revit_bridge.capabilities.schema`): `validate_pack(data)`
  checks a pack file as written (`schema_version: 1`, semver `version`,
  explicit `source` and `required` on every parameter, `unit`, `choices_from`,
  placeholders declared, `preconditions` of kind `levels_min` /
  `category_present` or `text`, `validator` configuration, `fixtures`).
  `solidify` / `update` refuse a pack that fails it. The built-in packs are
  v1 files: every parameter carries `source` / `required` / `unit`, coordinates
  and dimensions are the designer's (no more `(0, 0)` defaults), each pack
  declares evaluable preconditions and a validator, and descriptions no longer
  say "uses first available ...". Eight packs ship as built-ins; the three
  zero-parameter demo packs (`create_column`, `create_column_2`,
  `create_room`, with type, level and coordinates hard-coded) moved to
  `capabilities/examples/`, which the store never loads.
- `evaluate_preconditions(pack, snapshot)`; `run_tool` takes a snapshot (5 s
  budget) and refuses with `preconditions_failed` before consuming the token.
- Validators (`revit_bridge.validators`): `created_ids`, `count_delta`,
  `param_equals`, each one read-only C# probe; `category` / `expected` may be
  `"{param}"`. `run_tool` runs `before` -> execute -> `after`; **`success` now
  means Revit succeeded and the validator passed**; a failed assertion returns
  `success: false, error: "validation_failed"` with the result attached.
- Evidence ledger (`revit_bridge.evidence.ledger`): one JSONL line per
  execution in `<evidence dir>/<YYYY-MM>.jsonl`; `run_tool` / `execute_code`
  return `evidence_id`, `validation` and `warnings`. MCP `evidence(limit, tool)`,
  `validate(evidence_id)` (re-runs the assertion now) and the resource
  `revit://evidence/recent`.
- Plugin 0.2.0: `SKILL.md` rewritten for the 0.2 flow (snapshot, `query` for
  reads, `missing_params` / `reconcile`, `confirm_spec` + `token`, an
  *Interpretations* section for units and range words, `default:<tool>` in the
  source table; English trigger phrases first in `description`; requires the
  0.2 server). `plugin/evals/`: five `claude plugin eval` cases (the three
  baseline tasks and two second-turn cases) with mocks of the MCP server; run
  them by hand, they are not part of CI. `SERVER_INSTRUCTIONS` rewritten as the
  0.2 flow summary.
- `list_tools` returns JSON with `version`, `parameters` (source, required,
  unit), `preconditions`, `validator`; `solidify_tool` takes `parameters` as a
  list and an optional `validator`, and returns the problems of an invalid pack.
- TaskSpec (`revit_bridge.spec.models`): `Source`, `ParamBinding`,
  `Interpretation`, `Action`, `WorkflowState`, `TaskSpec` with
  `execution_projection()`, `canonical_json()`, `spec_hash()` and `card()`.
- `revit_bridge.spec.rules`: `validate_spec(spec, pack)` (the 5.1 rules:
  `missing_param`, `no_evidence`, `unsourced_choice`, `guessed_value`,
  `default_not_declared`, `bad_preference_ref`, `unconfirmed_interpretation`,
  `blocked_code`), `missing_params(pack, known, snapshot, language)` ->
  questions with real options from a snapshot, `reconcile(draft, snapshot,
  pack)` -> conflicts (`not_found`, `ambiguous`, `unit_missing`,
  `stale_snapshot`), questions, interpretations required (units, range words
  such as "在 F2 上"), `ready`.
- Confirmation gate (`revit_bridge.spec.gate`): `confirm_spec(spec)` validates a
  TaskSpec and issues a one-time token bound to the hash of its execution
  projection; `run_tool` / `execute_code` redeem it (`confirmation_required`
  without one, `confirmation_invalid` with reason `expired | used | mismatch |
  unknown`). Tokens expire after `REVIT_BRIDGE_CONFIRM_TTL` seconds (default
  600) and survive a server restart once via `<evidence dir>/pending/`.
- MCP tools `missing_params(tool, known, language?)`, `reconcile(spec, snapshot?)`
  and `confirm_spec(spec, confirmed_by?, channel?)`.
- `get_project_snapshot(categories?)` MCP tool and `revit_bridge.snapshot.take_snapshot`:
  one read-only C# block plus one family-types command return a `ProjectSnapshot`
  (document, units, active view, levels, grids, family types of the requested
  categories, selection, links, phases, `warnings` for partial failures,
  `fingerprint` over title + Revit version + levels). No confirmation gate.
- `query(kind, args)` MCP tool and `revit_bridge.snapshot.run_query`: read-only
  kinds `levels`, `grids`, `family_types`, `elements`, `selection`,
  `view_elements`, `units`, `counts` with whitelisted `args` (`categories`,
  `category`, `limit` clamped to 200); unknown kinds return
  `{"error": "unknown_kind", "kinds": [...]}`. New read-only templates
  `RevitQueryExecutor.get_grids / get_elements / get_view_elements / get_counts`.
- `revit_bridge.paths`: per-user data root (`%LOCALAPPDATA%/revit-bridge` on
  Windows, `$XDG_DATA_HOME/revit-bridge` or `~/.local/share/revit-bridge`
  elsewhere; `REVIT_BRIDGE_DATA_DIR` overrides) with `user_capabilities_dir()`,
  `evidence_dir()`, `builtin_capabilities_dir()` and `skills_dir()`.
- `ToolStore(user_dir, builtin_dir)` reads two directories: the read-only
  built-in packs and the user directory. A user pack with the same name
  replaces a built-in one; `solidify` / `update` / `delete` write only the
  user directory (`update` copies a built-in pack there first, `delete` of a
  built-in pack leaves an empty `<name>.disabled` marker; `enable(name)`
  removes it). `path_of(name)` tells which file is in effect.
- Execution counters (`execution_count`, `last_used`, `failure_count`) live in
  `<user dir>/usage.json`; pack files are never rewritten to record a run.
  Updates from several hosts sharing one data directory are serialised
  through `usage.json.lock` (a writer that cannot take the lock within 2 s
  proceeds anyway; a lock older than 10 s is treated as abandoned). The
  counters are advisory, not an audit trail.
- `ToolStore.render(name, params)` returns `(code, errors)` and refuses code in
  which a `{placeholder}` survives substitution; `render_code` keeps the 0.1
  shape. A parameter without a default must be given a value even when
  `required: false`.
- `ToolStore()` raises `ValueError` when its user directory is the built-in
  pack directory.
- The plugin skills (`plugin/skills/`) ship inside the wheel as
  `revit_bridge/skills/`; `revit_bridge.skills_dir()` locates them.
- Capability pack files are read in both layouts: files without
  `schema_version` are the 0.1 layout (`version` reads as `0.0.0`, parameter
  `source` / `unit` / `required` are inferred, string preconditions become
  `{text: ...}`); files written by the store carry `schema_version: 1`,
  `version`, `revit_versions`, `validator`, `fixtures`, `approved_by` /
  `approved_at`, and `update()` bumps the patch version when `code_template`
  or `parameters` change.

### Changed

- `ToolStore.health_check` recommends `write_new_code` where 0.1 said
  `fallback_to_rag`; `solidify_tool` no longer takes `tags`.
- **Breaking:** `execute_code` and `run_tool` take `token` instead of
  `spec_confirmed`; a model-set boolean no longer authorises anything. The
  plugin hook denies calls without a `token`. `REVIT_BRIDGE_ALLOW_UNCONFIRMED=1`
  still lifts the gate for host-internal flows (removed in phase 6).
- `RevitClient.ping()` runs the read-only `return document.Title;` probe
  instead of `say_hello` (a dialog in Revit).
- `revit-bridge check` (and `revit://connection-status`) probes with the
  read-only snippet `return document.Title;` instead of `say_hello`, which
  opened a dialog in Revit; the output gains a `document` field.
- `REVIT_BRIDGE_CAPABILITIES_DIR` now overrides only the user directory; the
  built-in packs stay visible. `default_capabilities_dir()` is kept for 0.1
  callers and always names the user directory.
- Parameter sources written as `query:<kind>` / `interactive:<kind>` are read
  as `tool:<kind>`, and a `tool:<query>` source without `choices_from` gets
  `choices_from: <query>` so `get_tool_choices` can resolve it.
- `tags` on capability packs are read but no longer written (`applies_when`
  replaces them); `solidify(tags=...)` is accepted and ignored.
- Plugin 0.1.1: `plugin/.mcp.json` runs the PyPI release (`uvx revit-bridge`)
  instead of a git checkout, so installs no longer need `uvx --refresh` to pick
  up new versions.

## [0.1.0] - 2026-09-18

First release of the standalone package, extracted from the former
`revit-api-rag` monorepo.

### Added

- MCP server `revit-bridge` (stdio) with tools `execute_code`, `solidify_tool`,
  `list_tools`, `get_tool_choices`, `run_tool` and resources `revit://stats`,
  `revit://tools/{name}`, `revit://connection-status`.
- `spec_confirmed` execution gate on `execute_code` and `run_tool`;
  `REVIT_BRIDGE_ALLOW_UNCONFIRMED=1` lifts it for host-internal flows.
- `revit-bridge check` subcommand that pings the Revit add-in and exits 0/1.
- Connection settings from environment variables: `REVIT_BRIDGE_HOST`,
  `REVIT_BRIDGE_PORT`, `REVIT_BRIDGE_TOKEN`, `REVIT_BRIDGE_TIMEOUT`;
  the token is sent with every JSON-RPC request.
- Eleven built-in capability packs shipped inside the wheel (a reference pack
  lives in `capabilities/examples/`, which the store never reads);
  `REVIT_BRIDGE_CAPABILITIES_DIR` overrides the directory.
- Slot token helpers (`revit_bridge.auth.tokens`) for the web relay.
- `RevitQueryExecutor.get_tool_choices(dynamic_params)` resolves a pack's
  `choices_from` sources (`levels`, `family_types:<OST_*>`, `floor_types`,
  `elements:<OST_*>`) and `RevitQueryExecutor.get_project_units()` reads the
  project's length unit. The MCP `get_tool_choices` tool and the web host both
  call these instead of carrying their own Revit snippets.
- `escape_param_value` in `revit_bridge.capabilities`: `ToolStore.render_code`
  escapes quotes, backslashes and newlines in string parameters so a value
  cannot terminate the C# string literal it is rendered into.
- Claude Code plugin in `plugin/` (skill `revit-bridge` with pattern, workflow and
  standards references, `.mcp.json`, PreToolUse spec gate hook) and the
  marketplace manifest `.claude-plugin/marketplace.json`.
- Test suite with a fake Revit TCP server; CI and PyPI trusted publishing workflows.

### Removed (compared with the monorepo server)

- RAG tools `search_revit_api`, `get_code_examples`, `generate_code` and every
  model / vector-store dependency. Hosts bring their own model.

[Unreleased]: https://github.com/revitbridge/revit-bridge/compare/v0.15.0...HEAD
[0.15.0]: https://github.com/revitbridge/revit-bridge/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/revitbridge/revit-bridge/compare/v0.13.1...v0.14.0
[0.13.1]: https://github.com/revitbridge/revit-bridge/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/revitbridge/revit-bridge/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/revitbridge/revit-bridge/compare/v0.11.3...v0.12.0
[0.11.3]: https://github.com/revitbridge/revit-bridge/compare/v0.11.2...v0.11.3
[0.11.2]: https://github.com/revitbridge/revit-bridge/compare/v0.11.1...v0.11.2
[0.11.1]: https://github.com/revitbridge/revit-bridge/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/revitbridge/revit-bridge/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/revitbridge/revit-bridge/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/revitbridge/revit-bridge/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/revitbridge/revit-bridge/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/revitbridge/revit-bridge/compare/v0.8.2...v0.9.0
[0.8.2]: https://github.com/revitbridge/revit-bridge/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/revitbridge/revit-bridge/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/revitbridge/revit-bridge/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/revitbridge/revit-bridge/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/revitbridge/revit-bridge/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/revitbridge/revit-bridge/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/revitbridge/revit-bridge/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/revitbridge/revit-bridge/compare/v0.4.2...v0.5.0
[0.4.2]: https://github.com/revitbridge/revit-bridge/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/revitbridge/revit-bridge/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/revitbridge/revit-bridge/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/revitbridge/revit-bridge/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/revitbridge/revit-bridge/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/revitbridge/revit-bridge/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/revitbridge/revit-bridge/releases/tag/v0.1.0
