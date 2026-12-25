# Reference: symbols

Generated index of every module, class, and public function or method
in `scubadive/` (excluding tests). Signatures are shown in Python form.
Line numbers refer to the source file at generation time.

## `scubadive.__init__`

Source: `scubadive/__init__.py` (module docstring: Clean-room Scubadive rebuild: computer-use agent with custom model support.)


## `scubadive.__main__`

Source: `scubadive/__main__.py` (module docstring: none)


## `scubadive.cli`

Source: `scubadive/cli.py` (module docstring: Command-line interface for the clean-room Scubadive rebuild.)

- `cmd_doctor(args: argparse.Namespace) -> int` (line 34)
- `cmd_platforms(args: argparse.Namespace) -> int` (line 40)
- `cmd_models(args: argparse.Namespace) -> int` (line 49)
- `cmd_parse(args: argparse.Namespace) -> int` (line 70)
- `cmd_replay(args: argparse.Namespace) -> int` (line 105)
- `cmd_exec(args: argparse.Namespace) -> int` (line 123)
- `cmd_run(args: argparse.Namespace) -> int` (line 177)
- `cmd_prompt(args: argparse.Namespace) -> int` (line 239)
- `cmd_serve(args: argparse.Namespace) -> int` (line 245)
- `build_parser() -> argparse.ArgumentParser` (line 257)
- `main(argv: Optional[list[str]]=None) -> int` (line 323)

## `scubadive.codec`

Source: `scubadive/codec.py` (module docstring: Media codec helpers.)

### `class MediaError`(Exception)

- Line 25.

- `pcm_bytes_to_monotonic_ms(num_bytes: int) -> float` (line 29): Duration in ms of `num_bytes` of 48 kHz stereo 16-bit PCM.
- `require_stereo_48k(sample_rate: int, channels: int) -> None` (line 34): Require 48 kHz stereo PCM, the app's capture format.
- `opus_available() -> bool` (line 40)
- `encode_opus(pcm: bytes, bitrate: int=64000, frame_ms: int=20) -> bytes` (line 44): Encode interleaved 16-bit stereo 48 kHz PCM to Opus in an Ogg container.
- `decode_opus(ogg: bytes) -> bytes` (line 82): Decode an Ogg Opus stream to interleaved 16-bit stereo 48 kHz PCM.
### `class NalUnit`

- Line 118.
  - `kind(self) -> str` (line 126)

- `split_annex_b(data: bytes) -> list[bytes]` (line 143): Split an Annex B byte stream into NAL units (without start codes).
- `parse_annex_b(data: bytes, codec: str='avc') -> list[NalUnit]` (line 166): Parse NAL units with type/keyframe information.
- `annex_b_start_code_lengths(data: bytes) -> list[int]` (line 200): Return lengths (3 or 4) of the start codes in an Annex B stream.
- `is_keyframe(units: list[NalUnit]) -> bool` (line 221)
- `first_frame_type(data: bytes, codec: str='avc') -> Optional[int]` (line 225)
- `frame_tokens(width: int, height: int) -> int` (line 239): A rough token cost for one frame (patch-grid estimate).
- `estimate_bits_per_second(points: int, hz: float) -> float` (line 251)

## `scubadive.commands`

Source: `scubadive/commands.py` (module docstring: The Scubadive desktop command language (parser + validator).)

### `class CommandError`(ValueError)

- Line 105. A reply line could not be parsed or failed validation.

### `class Command`

- Line 110.

- `parse_command(line: str) -> Command` (line 925): Parse one command line (without validation against a picture).
- `validate_command(cmd: Command, picture: Optional[Picture]) -> None` (line 1027): Validate coordinate ranges and per-command constraints against a picture.
- `parse_commands(text: str, picture: Optional[Picture]=None, max_bytes: Optional[int]=None, stop_on_error: bool=False) -> list[Command]` (line 1090): Parse strictly. Use parse_reply for a diagnostic prefix and first error.
- `parse_reply(text: str, picture: Optional[Picture]=None, max_bytes: int=8192) -> tuple[list[Command], Optional[str]]` (line 1112): Resilient reply parser.
- `format_command(cmd: Command) -> str` (line 1139): Render a command back to its canonical line form.

## `scubadive.config`

Source: `scubadive/config.py` (module docstring: Configuration: config file, environment, user model specs.)

### `class ModelSpec`

- Line 15. One user-defined model option.
  - `resolved_api_key(self) -> str` (line 35)

### `class Config`

- Line 44.
  - `default(cls) -> 'Config'` (line 67)
  - `load(cls, path: 'str | Path | None'=None) -> 'Config'` (line 71): Load config from JSON or TOML (or the default config directory).
  - `from_dict(cls, data: dict[str, Any]) -> 'Config'` (line 88)
  - `to_dict(self) -> dict[str, Any]` (line 100)
  - `model(self, model_id: str | None=None) -> ModelSpec` (line 105)
  - `store_path(self) -> Path` (line 114)

- `field_names(dc: Any) -> set[str]` (line 118)
- `default_data_dir() -> Path` (line 122)

## `scubadive.doctor`

Source: `scubadive/doctor.py` (module docstring: `scubadive doctor`: say what this machine can do and what to install.)

### `class Check`

- Line 21.

- `run(as_json: bool=False) -> int` (line 105)

## `scubadive.drawings`

Source: `scubadive/drawings.py` (module docstring: Glass drawings and ink layers (annotations).)

### `class DrawingNode`

- Line 22.
  - `bounding_box(self) -> tuple[float, float, float, float]` (line 44): (x0, y0, x1, y1) in picture points (approximate for circles/labels).
  - `contains(self, x: float, y: float) -> bool` (line 60)
  - `to_dict(self) -> dict[str, Any]` (line 64)

### `class Canvas`

- Line 100.

### `class InkStroke`

- Line 108.

### `class InkState`

- Line 119. Per-canvas ink tool state (mirrors DesktopControl ink overlay).
  - `reset(self) -> None` (line 134)

### `class DrawingError`(ValueError)

- Line 147. Raised when a drawing command cannot be applied.

### `class DrawingStore`

- Line 151. Tracks drawings, canvases and ink for the desktop and attached canvases.
  - `__init__(self, picture: Optional[Picture]=None)` (line 154)
  - `add_canvas(self, canvas_id: str, owner: str='', window: int=0) -> Canvas` (line 162)
  - `close_canvas(self, canvas_id: str) -> None` (line 172)
  - `canvas_list(self) -> list[dict[str, Any]]` (line 178)
  - `apply_command(self, cmd: Command, canvas_id: str='desktop') -> Optional[DrawingNode]` (line 201): Apply one drawing command and return the created/updated node.
  - `clear(self, canvas_id: Optional[str]=None) -> None` (line 257)
  - `dismiss_at(self, x: float, y: float, canvas_id: str='desktop') -> list[DrawingNode]` (line 267): A plain left click dismisses the annotation under the point.
  - `find(self, drawing_id: str) -> Optional[DrawingNode]` (line 276)
  - `apply_ink(self, cmd: Command, canvas_id: str='desktop') -> InkState` (line 280)
  - `strokes_append(state: InkState, stroke: InkStroke, offset: list[tuple[float, float]]) -> None` (line 420)
  - `ink_stats(self) -> dict[str, Any]` (line 444)


## `scubadive.executor`

Source: `scubadive/executor.py` (module docstring: Desktop-control executor.)

### `class ExecutorError`(Exception)

- Line 30. A command could not be executed (holds are released on reply failure).

### `class _Cancelled`(ExecutorError)

- Line 34. The session closed between two parts of one command.

### `class CommandResult`

- Line 39.
  - `to_wire(self) -> dict` (line 45)

### `class Confirmation`

- Line 59.

### `class DesktopExecutor`

- Line 69. Executes commands against a Platform and tracks input state.
  - `__init__(self, platform: Platform, drawings: Optional[DrawingStore]=None, *, clock: Callable[[], float]=time.monotonic, local_mac: Optional[bool]=None, symbolic_hotkeys_enabled: Optional[bool]=None, cursor_speed: str='balanced', allow_capture: bool=False, store: TaskStore | None=None)` (line 72)
  - `any_held(self) -> bool` (line 113)
  - `release_all(self) -> None` (line 116)
  - `execute(self, cmd: Command, picture: Optional[Picture]=None) -> CommandResult` (line 154): Execute one command. Raises ExecutorError on failure.
  - `execute_reply(self, commands: list[Command], picture: Optional[Picture]=None, *, on_result: Callable[[CommandResult], None] | None=None) -> list[CommandResult]` (line 187): Report each attempt before starting the next, including skips and interrupts.

- `platform_picture(platform: Platform) -> Picture` (line 645)

## `scubadive.geometry`

Source: `scubadive/geometry.py` (module docstring: Shared geometry: picture size, coordinate parsing, color parsing.)

### `class Picture`

- Line 11. The current picture (screen frame) in points; a.k.a. picture coordinates.
  - `contains(self, x: float, y: float) -> bool` (line 17)

- `parse_color(token: str) -> str` (line 42): Normalize a COLOR token (name, #RRGGBB, #RRGGBBAA) to #RRGGBBAA.
- `parse_identifier(token: str) -> str` (line 57): Drawing IDs are [A-Za-z0-9][A-Za-z0-9._:-]{0,255}.
- `parse_speed(token: str) -> float` (line 74): A speed token is either a preset name or a finite rate >= 1 pt/s.
- `parse_number(token: str) -> float` (line 85)
- `parse_int(token: str, what: str='integer') -> int` (line 92)
- `parse_coord_pair(token: str) -> tuple[str, float, float]` (line 98): Parse `X,Y` into (mode, x, y) where mode is 'abs' | 'rel'.
- `clamp_optional(x: Optional[float], lo: float, hi: float) -> Optional[float]` (line 117)

## `scubadive.models`

Source: `scubadive/models.py` (module docstring: Chat model providers with pluggable user-supplied models.)

### `class ModelError`(Exception)

- Line 31. Raised when a model provider fails to produce a reply.

### `class ChatMessage`

- Line 36.
  - `to_dict(self) -> dict[str, Any]` (line 42)

### `class ChatModel`

- Line 52. Base chat model interface.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 57)
  - `__call__(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 60)

### `class ModelResponse`

- Line 65.

### `class _Provider`(Protocol)

- Line 72.
  - `__call__(self, spec: ModelSpec, messages: list[ChatMessage], **kwargs: Any) -> ModelResponse` (line 73)

### `class EchoModel`(ChatModel)

- Line 78. Deterministic offline model.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 84)

### `class OpenAICompatibleModel`(ChatModel)

- Line 117. POST /v1/chat/completions to any OpenAI-compatible server.
  - `__init__(self, spec: ModelSpec)` (line 120)
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 133)

### `class CommandModel`(ChatModel)

- Line 175. Run a local command. Prompt is passed as JSON on stdin, reply on stdout.
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 178)

### `class ScriptModel`(ChatModel)

- Line 224. In-process Python callable: fn(messages, **kwargs) -> str.
  - `__init__(self, spec: ModelSpec, fn: Callable[..., str] | None=None)` (line 227)
  - `complete(self, messages: list[ChatMessage], **kwargs: Any) -> str` (line 231)

### `class ModelRegistry`

- Line 240. Resolves ModelSpec ids to ChatModel instances.
  - `__init__(self, specs: Optional[Iterable[ModelSpec]]=None)` (line 243)
  - `register(self, spec: ModelSpec) -> None` (line 248)
  - `specs(self) -> list[ModelSpec]` (line 251)
  - `spec(self, model_id: str) -> ModelSpec` (line 254)
  - `get(self, model_id: str) -> ChatModel` (line 259)
  - `complete(self, model_id: str, messages: list[ChatMessage], **kwargs: Any) -> str` (line 272)


## `scubadive.platforms.__init__`

Source: `scubadive/platforms/__init__.py` (module docstring: Platform backends: macOS, Linux/Omarchy, WSL, Windows, and in-memory.)

- `detect_platform() -> str` (line 36)
- `get_platform(name: str | None=None, **kwargs)` (line 51): Return a Platform implementation for `name` (or the detected one).
- `has_tool(name: str) -> bool` (line 75)

## `scubadive.platforms.base`

Source: `scubadive/platforms/base.py` (module docstring: Platform abstraction: everything a desktop executor needs from the OS.)

### `class DisplayInfo`

- Line 16. A capturable display in desktop points.
  - `picture(self) -> Picture` (line 27)

- `capture_rect(display: DisplayInfo, region) -> tuple[int, int, int, int]` (line 31): Convert a picture-local rectangle to integer desktop points.
- `checked_png(png: bytes, width: int, height: int) -> bytes` (line 71)
### `class Screenshot`

- Line 145. A screen picture: PNG bytes plus its size in points.
  - `require_png(self) -> None` (line 153)
  - `as_base64(self) -> str` (line 159)

### `class PointerState`

- Line 166.

### `class PlatformCapabilities`

- Line 173. What the current platform supports (drives executor validation).

### `class Platform`(Protocol)

- Line 187. Desktop control backend.
  - `displays(self) -> list[DisplayInfo]` (line 193)
  - `picture(self, display_id: str='') -> Picture` (line 195)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 197)
  - `pointer(self) -> PointerState` (line 199)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 201)
  - `click(self, button: str='left', count: int=1) -> None` (line 203)
  - `mouse_down(self, button: str='left') -> None` (line 205)
  - `mouse_up(self, button: str='left') -> None` (line 207)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 209)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 211)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 213)
  - `type_text(self, text: str) -> None` (line 215)
  - `symbolic_hotkey(self, name: str) -> None` (line 217)
  - `set_clipboard(self, text: str) -> None` (line 219)
  - `sleep_ms(self, ms: float) -> None` (line 221)

### `class MemoryPlatform`

- Line 225. In-memory platform used for tests and offline demos.
  - `displays(self) -> list[DisplayInfo]` (line 246)
  - `picture(self, display_id: str='') -> Picture` (line 249)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 252)
  - `pointer(self) -> PointerState` (line 255)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 258)
  - `click(self, button: str='left', count: int=1) -> None` (line 262)
  - `mouse_down(self, button: str='left') -> None` (line 265)
  - `mouse_up(self, button: str='left') -> None` (line 269)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 273)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 276)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 280)
  - `type_text(self, text: str) -> None` (line 284)
  - `symbolic_hotkey(self, name: str) -> None` (line 287)
  - `set_clipboard(self, text: str) -> None` (line 290)
  - `sleep_ms(self, ms: float) -> None` (line 294)


## `scubadive.platforms.linux`

Source: `scubadive/platforms/linux.py` (module docstring: Linux input and capture for X11 and for Hyprland, KDE and GNOME on Wayland.)

### `class LinuxPlatform`

- Line 166.
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 169)
  - `displays(self) -> list[DisplayInfo]` (line 204)
  - `picture(self, display_id: str='') -> Picture` (line 250)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 253)
  - `screenshot_region(self, region) -> Screenshot` (line 257)
  - `pointer_unknown(self) -> bool` (line 314): True on KDE or GNOME Wayland until this adapter has placed the pointer.
  - `pointer(self) -> PointerState` (line 318)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 342)
  - `click(self, button: str='left', count: int=1) -> None` (line 365)
  - `mouse_down(self, button: str='left') -> None` (line 381)
  - `mouse_up(self, button: str='left') -> None` (line 385)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 389)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 416)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 420)
  - `type_text(self, text: str) -> None` (line 424)
  - `symbolic_hotkey(self, name: str) -> None` (line 438)
  - `set_clipboard(self, text: str) -> None` (line 458)
  - `set_clipboard_image(self, shot: Screenshot) -> None` (line 462)
  - `sleep_ms(self, ms: float) -> None` (line 466)


## `scubadive.platforms.macos`

Source: `scubadive/platforms/macos.py` (module docstring: macOS desktop input via Quartz and point-based screencapture rectangles.)

### `class MacOSPlatform`

- Line 126.
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 129)
  - `displays(self) -> list[DisplayInfo]` (line 152)
  - `picture(self, display_id: str='') -> Picture` (line 173)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 176)
  - `screenshot_region(self, region) -> Screenshot` (line 180)
  - `pointer(self) -> PointerState` (line 202)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 228)
  - `click(self, button: str='left', count: int=1) -> None` (line 236)
  - `mouse_down(self, button: str='left') -> None` (line 242)
  - `mouse_up(self, button: str='left') -> None` (line 247)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 253)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 286)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 290)
  - `type_text(self, text: str) -> None` (line 294)
  - `symbolic_hotkey(self, name: str) -> None` (line 307)
  - `set_clipboard(self, text: str) -> None` (line 312)
  - `set_clipboard_image(self, shot: Screenshot) -> None` (line 317)
  - `sleep_ms(self, ms: float) -> None` (line 330)


## `scubadive.platforms.windows`

Source: `scubadive/platforms/windows.py` (module docstring: Native Windows uses the same checked PowerShell bridge as WSL.)

### `class WindowsPlatform`(WSLPlatform)

- Line 6.


## `scubadive.platforms.wsl`

Source: `scubadive/platforms/wsl.py` (module docstring: Windows desktop bridge used by both native Python and WSL.)

### `class WSLPlatform`

- Line 148.
  - `__init__(self, *, dry_run: bool=False, **_: Any)` (line 151)
  - `displays(self) -> list[DisplayInfo]` (line 182)
  - `picture(self, display_id: str='') -> Picture` (line 196)
  - `screenshot(self, display_id: str='') -> Screenshot` (line 199)
  - `screenshot_region(self, region) -> Screenshot` (line 203)
  - `pointer(self) -> PointerState` (line 228)
  - `move_to(self, x: float, y: float, duration_ms: float=0.0) -> None` (line 239)
  - `click(self, button: str='left', count: int=1) -> None` (line 255)
  - `mouse_down(self, button: str='left') -> None` (line 261)
  - `mouse_up(self, button: str='left') -> None` (line 265)
  - `scroll(self, dy: int, dx: int=0) -> None` (line 269)
  - `key_down(self, key: str, modifiers: list[str] | None=None) -> None` (line 290)
  - `key_up(self, key: str, modifiers: list[str] | None=None) -> None` (line 294)
  - `type_text(self, text: str) -> None` (line 298)
  - `symbolic_hotkey(self, name: str) -> None` (line 302)
  - `set_clipboard(self, text: str) -> None` (line 307)
  - `sleep_ms(self, ms: float) -> None` (line 311)


## `scubadive.prompts`

Source: `scubadive/prompts.py` (module docstring: System prompt for the model: the Scubadive desktop command language contract.)

- `build_system_prompt(*, picture_width: Optional[float]=None, picture_height: Optional[float]=None, cursor_speed: str='balanced', extra: str='', notes: Optional[dict[str, str]]=None, enabled_tools: Optional[list[str]]=None, platform_name: str='macos') -> str` (line 99)

## `scubadive.protocol`

Source: `scubadive/protocol.py` (module docstring: Scubadive v1 wire protocol event vocabulary.)

### `class ProtocolError`(Exception)

- Line 50. Raised for an invalid Scubadive v1 event.
  - `__init__(self, code: str, message: str)` (line 53)

### `class WireEvent`

- Line 60.
  - `to_dict(self) -> dict[str, Any]` (line 66)
  - `encode(self) -> bytes` (line 75)
  - `decode(cls, data: bytes | str) -> 'WireEvent'` (line 79)

- `event(event_type: str, **fields: Any) -> WireEvent` (line 116)
- `session_created(session_id: str, **fields: Any) -> WireEvent` (line 120)
- `computer_commands(commands: Iterable[dict[str, Any]], **fields: Any) -> WireEvent` (line 124)
- `command_results(results: Iterable[dict[str, Any]], **fields: Any) -> WireEvent` (line 128)
- `input_text_append(text: str, **fields: Any) -> WireEvent` (line 132)
- `tool_result_submit(result: Any, **fields: Any) -> WireEvent` (line 136)
- `telemetry_report(**fields: Any) -> WireEvent` (line 140)
- `task_event(action: str, task_id: str='', reason: str='', **fields: Any) -> WireEvent` (line 144)
### `class EventDecoder`

- Line 152. Decodes a stream of length-prefixed or newline-delimited events.
  - `__init__(self, max_bytes: int=MAX_EVENT_BYTES)` (line 155)
  - `decode_line(self, line: str, known_types: Optional[Iterable[str]]=None) -> Optional[WireEvent]` (line 160)


## `scubadive.records`

Source: `scubadive/records.py` (module docstring: Portable action receipts. A recording is data, never a command stream.)

- `receipt(target: str, result: CommandResult | None, *, rejection: str='', dry_run: bool=False) -> dict` (line 29): Build from known fields only. Raw commands, errors and details can contain private text.
- `cleanup_failure(target: str) -> dict` (line 71)
- `replay(stream: TextIO) -> Iterator[str]` (line 108): Read a bounded line at a time. Never create a platform, model or executor.

## `scubadive.server`

Source: `scubadive/server.py` (module docstring: Minimal HTTP engine endpoint for the clean-room Scubadive rebuild.)

### `class _App`

- Line 29.
  - `__init__(self, config: Config, observation_source=None)` (line 30)
  - `new_session(self) -> str` (line 38)
  - `get(self, sid: str) -> Session | None` (line 53)
  - `close(self) -> None` (line 57)

### `class EngineServer`(ThreadingHTTPServer)

- Line 66.
  - `server_close(self) -> None` (line 69)

- `make_server(config: Config, host: str='127.0.0.1', port: int=8765, platform_name: Optional[str]=None, *, observation_source=None) -> EngineServer` (line 199)
- `serve(config: Config, host: str='127.0.0.1', port: int=8765, platform_name: Optional[str]=None) -> int` (line 217)

## `scubadive.session`

Source: `scubadive/session.py` (module docstring: Review model commands, report outcomes, and attach only the current opt-in frame.)

### `class SessionEvent`

- Line 24.
  - `to_dict(self) -> dict[str, Any]` (line 29)

### `class SessionError`(Exception)

- Line 33.

### `class _Model`(Protocol)

- Line 59.
  - `complete(self, messages: list[ChatMessage]) -> str` (line 60)

### `class Session`

- Line 63. One desktop-control conversation.
  - `__init__(self, model: _Model | ModelSpec | str | None=None, *, config: Optional[Config]=None, platform: Any=None, executor: Optional[DesktopExecutor]=None, store: Optional[TaskStore]=None, registry: Optional[ModelRegistry]=None, on_event: Optional[Callable[[SessionEvent], None]]=None, platform_name: Optional[str]=None, system_prompt_extra: str='', live: bool=False, vision: bool=False, review: Callable[[str], bool] | None=None, observe: Callable[[CommandResult], bool | None] | None=None)` (line 66)
  - `picture(self) -> Picture` (line 164)
  - `system_prompt(self) -> str` (line 170)
  - `close(self) -> None` (line 197)
  - `send(self, text: str, image: Optional[str]=None, *, max_steps: int=1) -> list[CommandResult]` (line 213)
  - `list_canvases(self) -> list[dict[str, Any]]` (line 400)


## `scubadive.store`

Source: `scubadive/store.py` (module docstring: Local task store (SQLite), modelled on the original primary.sqlite3 v2 schema.)

### `class TaskRecord`

- Line 66.
  - `to_dict(self) -> dict[str, Any]` (line 81)

### `class TaskStoreError`(Exception)

- Line 102.

### `class TaskStore`

- Line 115. SQLite-backed task store.
  - `__init__(self, path: 'str | Path'=':memory:')` (line 118)
  - `close(self) -> None` (line 129)
  - `revision(self) -> int` (line 134)
  - `next_task_id(self) -> int` (line 156)
  - `create_task(self, title: str='', request: str='', state: str='active', source: str='user', submission_id: str='') -> TaskRecord` (line 165)
  - `get_task(self, task_id: int) -> Optional[TaskRecord]` (line 198)
  - `list_tasks(self, include_hidden: bool=False) -> list[TaskRecord]` (line 228)
  - `save_task(self, rec: TaskRecord) -> TaskRecord` (line 234)
  - `activate_task(self, task_id: int) -> TaskRecord` (line 247)
  - `dismiss_task(self, task_id: int, reason: str='') -> TaskRecord` (line 263)
  - `finish_task(self, task_id: int, reason: str='') -> TaskRecord` (line 274)
  - `delete_task(self, task_id: int) -> None` (line 284)
  - `set_note(self, task_id: int, path: str, contents: str) -> None` (line 298)
  - `get_note(self, task_id: int, path: str) -> Optional[str]` (line 306)
  - `list_notes(self, task_id: Optional[int]=None) -> list[dict[str, Any]]` (line 314)
  - `delete_note(self, task_id: int, path: str) -> None` (line 327)
  - `clear_memory(self) -> None` (line 334): Clear saved permanent memory (task_id 0 notes).
  - `append_history(self, kind: str, record: dict[str, Any], retention_seconds: float=30 * 86400) -> str` (line 341)
  - `history(self) -> list[dict[str, Any]]` (line 368)
  - `snapshot(self) -> dict[str, Any]` (line 395)
