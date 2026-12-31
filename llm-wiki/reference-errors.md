# Reference: error strings

The string literal that each `raise` in the package passes first,
grouped by module, with line numbers. Messages joined from several
strings are not listed, and `ProtocolError` shows its code. These are
the user-visible error strings that the executor, parser, drawing store,
protocol, and model layers produce; tests assert many of them verbatim.

## `scubadive.cli`

- L97: `Native input requires --live. Omit --platform for rehearsal.`
- L101: `Select a native platform for --live or --vision.`
- L126: `For literal capture commands use exec --live --vision.`
- L170: `Configure a model or use --model echo for the offline demo.`
- L173: `The echo ID is reserved for the offline demo.`
- L181: `The echo demo cannot use live input or vision.`
- L183: `Live model actions require an interactive terminal for review.`
- L219: `A request is required.`

## `scubadive.codec`

- L37: `Scubadive audio requires 48 kHz stereo PCM.`
- L47: `ffmpeg is required for Opus encoding`
- L85: `ffmpeg is required for Opus decoding`

## `scubadive.commands`

- L166: `Invalid quoting: {exc}`
- L181: `Start a label with X,Y:TEXT.`
- L191: `Invalid {what} {text!r}.`
- L195: `Invalid {what} {text!r}.`
- L202: `Missing {what}.`
- L209: `Choose left, right, or middle for a mouse button.`
- L215: `Duration must be a finite, non-negative number of milliseconds.`
- L221: `Duration must be a finite, non-negative number of milliseconds.`
- L225: `Duration must be a finite, non-negative number of milliseconds.`
- L236: `Use move X,Y [SPEED].`
- L240: `Use move X,Y with two finite coordinates. Absolute coordinates must be within the picture.`
- L248: `Move speed must be finite and at least 1 desktop point per second.`
- L272: `Unexpected click argument {t!r}.`
- L292: `For remote drags, hold the mouse button, move through intermediate waypoints, then release.`
- L297: `Use drag X1,Y1 X2,Y2 [left|right|middle].`
- L304: `Use scrollDY or scrollDY,DX with integer pixels.`
- L310: `Use scrollDY or scrollDY,DX with integer pixels.`
- L319: `Use scrollDY or scrollDY,DX with integer pixels.`
- L323: `Use scrollDY or scrollDY,DX with integer pixels.`
- L332: `Missing key.`
- L341: `Use press KEY [MILLISECONDS].`
- L349: `Unexpected press argument {toks[i]!r}.`
- L356: `Use hold KEY or hold left|right|middle.`
- L375: `Use down [left|right|middle].`
- L402: `Use {name} TEXT.`
- L417: `Duration must be a finite, non-negative number of milliseconds.`
- L426: `Duration must be a finite, non-negative number of milliseconds.`
- L430: `Duration must be a finite, non-negative number of milliseconds.`
- L434: `Use sleep or sleepMILLISECONDS.`
- L438: `Duration must be a finite, non-negative number of milliseconds.`
- L442: `Duration must be a finite, non-negative number of milliseconds.`
- L450: `Use sleep or sleepMILLISECONDS.`
- L457: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L463: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L467: `Use wait TIMESTAMP with one finite, nonnegative monotonic reference timestamp in seconds.`
- L471: `The wait timestamp is too large.`
- L479: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L483: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L487: `Use confirm MILLISECONDS X,Y with a positive duration.`
- L491: `Use confirm MILLISECONDS X,Y with absolute picture coordinates.`
- L501: `Use {name} X1,Y1,X2,Y2.`
- L504: `Use {name} X1,Y1,X2,Y2.`
- L508: `Use {name} X1,Y1,X2,Y2.`
- L510: `{name} requires integer picture coordinates.`
- L513: `{name} takes no arguments.`
- L519: `release takes no arguments and clears all holds.`
- L532: `Missing tint color.`
- L536: `Invalid color {tail[i + 1]!r}.`
- L540: `radius is nonnegative.`
- L544: `radius is nonnegative.`
- L546: `radius is nonnegative.`
- L550: `Missing drawing id.`
- L554: `Invalid drawing id {tail[i + 1]!r}.`
- L558: `Missing {t} color.`
- L562: `Invalid color {tail[i + 1]!r}.`
- L567: `Width and size must be positive finite numbers.`
- L571: `Width and size must be positive finite numbers.`
- L575: `Width and size must be positive finite numbers.`
- L580: `Missing text style.`
- L588: `Width and size must be positive finite numbers.`
- L592: `Width and size must be positive finite numbers.`
- L596: `Width and size must be positive finite numbers.`
- L601: `Missing font name.`
- L608: `Unknown drawing option {t!r}.`
- L617: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L622: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L628: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L632: `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]; nonempty corners, radius is nonnegative.`
- L661: `label X,Y ... : TEXT requires a coordinate pair.`
- L675: `Invalid color {t!r}.`
- L678: `Unknown label option {t!r}.`
- L683: `polyline X1,Y1 X2,Y2 ... [COLOR] [stroke COLOR] [width N] [id NAME]; at least two different points.`
- L691: `polyline X1,Y1 X2,Y2 ... [COLOR] [stroke COLOR] [width N] [id NAME]; at least two different points.`
- L703: `Unknown drawing command.`
- L707: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L712: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L718: `arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME].`
- L722: `Coordinates and circle radius must be inside the picture.`
- L738: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L743: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L749: `circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME].`
- L753: `Coordinates and circle radius must be inside the picture.`
- L789: `Invalid {name} coordinates.`
- L791: `line X1,Y1,X2,Y2 [COLOR] [stroke COLOR] [width N] [id NAME]; different endpoints inside the picture.`
- L795: `rect X1,Y1,X2,Y2 [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]; nonempty top-left to bottom-right inside the picture.`
- L808: `Unknown drawing command.`
- L822: `Unknown ink tool.`
- L827: `Use text1 [COLOR] [SIZE] X,Y:TEXT. Only text1 accepts text.`
- L832: `Start a label with X,Y:TEXT.`
- L836: `Start a label with X,Y:TEXT.`
- L840: `Start a label with X,Y:TEXT.`
- L847: `Use @1 to @10000 on pens, bg or erase.`
- L857: `Unexpected ink token {t!r}.`
- L859: `Unexpected ink token {t!r}.`
- L872: `Use @1 to @10000 on pens, bg or erase.`
- L891: `Unknown ink command {t!r}.`
- L894: `Use bg on [COLOR] or bg off for text backgrounds. Marker actions are move, down and up.`
- L898: `Use bg move [@SPEED] X,Y. Set color and width with bg down.`
- L904: `Use selection copy, selection cut or selection paste [X,Y].`
- L908: `Unknown ink tool.`
- L912: `Start with an absolute point.`
- L916: `Unknown ink tool.`
- L918: `Start with an absolute point.`
- L932: `Invalid command argument.`
- L938: `Expected a Scubadive app command.`
- L952: `{low} takes no arguments.`
- L972: `Use text TEXT.`
- L1000: `Use task activate|dismiss|finish TASK_ID.`
- L1008: `Unknown symbolic hotkey.`
- L1012: `Missing hotkey.`
- L1014: `Unexpected hotkey argument.`
- L1024: `Expected a Scubadive app command.`
- L1039: `Screenshot region must be inside the picture and have positive area.`
- L1045: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L1051: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L1056: `Use confirm MILLISECONDS X,Y with absolute picture coordinates.`
- L1062: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L1068: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L1074: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L1079: `Coordinates and circle radius must be inside the picture. Width and size must be positive finite numbers. COLOR is a color name, #RRGGBB, or #RRGGBBAA.`
- L1085: `Coordinates and circle radius must be inside the picture.`
- L1098: `input exceeds {max_bytes}-byte limit`

## `scubadive.config`

- L90: `Expected a configuration object with a list of models.`
- L95: `Expected models[{i}] to be an object with a string id.`
- L118: `unknown model {wanted!r}`

## `scubadive.drawings`

- L164: `Canvas list exceeds 32 entries.`
- L206: `Unknown canvas {canvas_id!r}.`
- L215: `Unsupported drawing command {name!r}.`
- L222: `{cmd.id} exists on both the desktop and a canvas. Use unique drawing IDs.`
- L311: `Use bg on [COLOR] or bg off for text backgrounds. Marker actions are move, down and up.`
- L331: `Use bg move [@SPEED] X,Y. Set color and width with bg down.`
- L340: `Select ink before copying or cutting.`
- L344: `Select ink before copying or cutting.`
- L352: `Copy or cut ink on this display before pasting.`
- L371: `Start with an absolute point.`
- L384: `Finish the current stroke before starting another.`
- L391: `Start with an absolute point.`
- L399: `Start with an absolute point.`
- L417: `Unknown ink command {action!r}.`

## `scubadive.executor`

- L146: `Skipped command without a current display picture.`
- L152: `Command interrupted by session close.`
- L160: `Executor stopped.`
- L165: `Screen capture requires --vision.`
- L168: `Unsupported Scubadive command {cmd.name}.`
- L257: `Mouse move must end within a display.`
- L258: `Absolute mouse coordinates must be within the picture. Use + or - in move for relative offsets.`
- L289: `Mouse button is already held.`
- L322: `Mouse button is already held.`
- L342: `Mouse button is already held.`
- L357: `Mouse button is not held.`
- L370: `{name} is unavailable in the current keyboard layout. Use text for literal text.`
- L374: `{name} is already held. Use release before tapping it.`
- L433: `Use release before text when any keys or modifiers are held.`
- L437: `Oversized text command.`
- L441: `Text input is unavailable on this platform.`
- L447: `Symbolic hotkeys are disabled on this platform.`
- L449: `Use release before a symbolic hotkey when keys or mouse buttons are held.`
- L481: `The confirm command requires the local Mac.`
- L483: `Use release before confirm.`
- L498: `Image clipboard is unavailable on this platform.`
- L503: `Invalid screenshot region.`
- L514: `Region capture is unavailable on this platform.`
- L519: `Capture dimensions do not match the requested picture.`
- L613: `Task commands require a session store.`
- L616: `A numeric task ID is required.`
- L624: `Unknown task action.`

## `scubadive.geometry`

- L52: `unknown color {token!r}`
- L60: `invalid drawing id {token!r}`
- L81: `invalid speed {token!r}`
- L88: `invalid number {token!r}`
- L94: `invalid {what} {token!r}`
- L107: `expected X,Y, got {token!r}`
- L112: `invalid relative coordinates {token!r}`

## `scubadive.models`

- L162: `model HTTP {exc.code}`
- L164: `model connection failed`
- L168: `unexpected model response`
- L182: `command model has no command`
- L219: `command model timed out`
- L221: `could not start command model`
- L223: `command model exited {proc.returncode}`
- L236: `script model has no callable`
- L259: `unknown model {model_id!r}`
- L273: `unknown model provider {spec.provider!r}`

## `scubadive.platforms.__init__`

- L72: `unknown platform {name!r}`

## `scubadive.platforms._coregraphics`

- L134: `Incorrect UTF-16 length`

## `scubadive.platforms._macpng`

- L55: `Cannot convert display pixels`
- L92: `Expected a BGRA display buffer`
- L97: `Unexpected display buffer dimensions`
- L99: `Cannot read display buffer`

## `scubadive.platforms._screen`

- L16: `Screen observations require macOS 14 or later`
- L29: `ScreenCaptureKit did not respond`
- L48: `Selected window is not available`
- L54: `Selected display is not available`
- L114: `Capture dimensions differ from the selected target`

## `scubadive.platforms.base`

- L36: `Screenshot region needs four integer points`
- L39: `Screenshot region is outside the display or empty`
- L68: `Invalid PNG palette index`
- L73: `Invalid PNG screenshot`
- L75: `Unexpected screenshot dimensions`
- L81: `Unsupported PNG screenshot format`
- L84: `Indexed PNG row exceeds 1 MiB`
- L96: `Corrupt PNG screenshot`
- L98: `Invalid PNG chunk type`
- L103: `Duplicate PNG header`
- L107: `Invalid PNG palette`
- L111: `Invalid PNG chunk order`
- L118: `Corrupt PNG pixel data`
- L120: `Invalid PNG scanline filter`
- L123: `Excess PNG pixel data`
- L139: `Unknown critical PNG chunk`
- L141: `Incomplete PNG screenshot`
- L156: `Invalid PNG screenshot`

## `scubadive.platforms.linux`

- L129: `{args[0]} is not installed`
- L134: `{args[0]} failed or timed out`
- L138: `ydotool could not reach ydotoold. Start ydotoold and set YDOTOOL_SOCKET; see the README's Linux setup.`
- L141: `{args[0]} exited with status {result.returncode}`
- L149: `Install ImageMagick to capture one monitor or a region on KDE or GNOME`
- L202: `No active Wayland or X11 display`
- L215: `Invalid monitor geometry`
- L221: `Invalid Hyprland monitor data`
- L223: `No active Hyprland monitors`
- L238: `xrandr returned no active display`
- L248: `Unknown display`
- L262: `No screenshot available in dry run`
- L294: `{tool} wrote no screenshot`
- L297: `{tool} wrote an empty screenshot`
- L324: `The pointer position is unknown on KDE or GNOME Wayland. Use an absolute move or click X,Y first.`
- L334: `Hyprland returned no pointer location`
- L339: `xdotool returned no pointer location`
- L350: `Hyprland rejected the pointer move`
- L398: `Wayland wheel scrolling is unsupported`
- L410: `Unsupported key {key!r}. Use text for literal text.`
- L440: `Symbolic hotkeys are unsupported on Linux`

## `scubadive.platforms.macos`

- L159: `macOS requires PyObjC Quartz`
- L163: `macOS denied mouse and keyboard access; run scubadive doctor`
- L174: `Quartz could not enumerate active displays`
- L195: `Unknown display`
- L203: `No screenshot available in dry run`
- L220: `No screenshot available in dry run`
- L223: `macOS denied Screen Recording access`
- L227: `Quartz could not determine display scale`
- L251: `Quartz could not read the mouse position`
- L272: `Quartz could not create a mouse event`
- L309: `Quartz could not create a wheel event`
- L316: `Unsupported key {key!r}. Use text for literal text.`
- L326: `Unsupported modifier {name!r}`
- L332: `Quartz could not create a keyboard event`
- L365: `Quartz could not create a text event`
- L372: `macOS symbolic hotkey bindings are unavailable`
- L387: `Image clipboard requires PyObjC AppKit`
- L391: `macOS could not write the PNG to the clipboard`
- L412: `Window observation requires ScreenCaptureKit`
- L424: `macOS denied Screen Recording access`
- L434: `Screen observation closed`
- L439: `Display changed. Start a new session.`

## `scubadive.platforms.wsl`

- L167: `Windows PowerShell is unavailable`
- L177: `PowerShell failed or timed out`
- L179: `PowerShell exited with status {proc.returncode}`
- L188: `Invalid Windows virtual screen geometry`
- L193: `Only the Windows virtual screen is available`
- L208: `No screenshot available in dry run`
- L284: `Unsupported key {key!r}. Use text for literal text.`
- L304: `Symbolic hotkeys are unsupported on Windows`

## `scubadive.prompts`

- L94: `Prompt text changed; update _language_for: {old[:40]!r}`

## `scubadive.protocol`

- L82: `oversized`
- L88: `invalid_json`
- L92: `oversized`
- L96: `invalid_json`
- L100: `invalid_event`
- L148: `invalid_event`

## `scubadive.records`

- L122: `Invalid action record at line {number}.`
- L127: `Empty action record.`

## `scubadive.server`

- L49: `Server closed.`
- L90: `Invalid request body`
- L93: `Expected an object`
- L208: `The HTTP engine supports memory input only.`
- L210: `The HTTP engine requires a loopback address.`
- L212: `Use a port from 0 to 65535.`

## `scubadive.session`

- L90: `Live model actions require a review callback.`
- L93: `Executor and session must use the same platform.`
- L95: `A capture-enabled executor requires vision=True.`
- L99: `Native platforms require live input or vision opt-in.`
- L103: `Native input requires live=True.`
- L143: `The echo demo cannot use live input or vision.`
- L220: `Scubadive session closed.`
- L262: `Expected a valid PNG observation.`
- L264: `Display changed. Start a new session.`
- L269: `max_steps must be positive.`

## `scubadive.store`

- L250: `Invalid task ID {task_id}.`
- L266: `Invalid task ID {task_id}.`
- L277: `Invalid task ID {task_id}.`

## Constant tables and limits

| Constant | Value |
| --- | --- |
| `geometry.SPEED_PRESETS` | `deliberate, balanced, fast` |
| `commands.TEXT_STYLES` | `largetitle, title1, title2, title3, headline, body, callout, subheadline, footnote, caption1, caption2` |
| `commands.SYMBOLIC_HOTKEYS` | `spotlight, spotlight_window, next_input_source, previous_input_source, toggle_voice_over, focus_status_items, toggle_dock_autohide, character_viewer, application_windows, screenshot_region_to_clipboard, screenshot_region, screenshot_to_clipboard, focus_application_window, decrease_contrast, increase_contrast, toggle_zoom_smoothing, focus_next_control, toggle_full_keyboard_access, focus_floating...` |
| `commands.MOUSE_BUTTONS` | `left, right, middle` |
| `commands.INK_TOOLS` | `pen2, pen3, pen4, pen5, pen6, pen7, selection, text1, eraser` |
| `drawings.MAX_CANVASES` | `32` |
| `protocol.MAX_EVENT_BYTES` | `65536` |
