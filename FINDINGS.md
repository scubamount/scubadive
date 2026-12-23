# Reverse-engineering findings

Clean-room notes produced from the installed macOS build using REA (`rea analyze`,
`rea inspect-macho`, `rea search`, `rea inspect-native-dispatch-metadata`), Kuna
(`kuna functions/strings/xrefs`), `otool`/`strings`, and SQLite inspection of the
live app data. Binary artifacts are kept in `rea-evidence/`.

## 1. Identity and bundle layout

| Item | Value |
| --- | --- |
| App | `Skydive.app` (hidden inside `ChatGPT.app/Contents/Resources/`) |
| Bundle ID | `com.openai.sky.dive` |
| Version | `26.1214.1002552` (build `1002552`), commit `9e02b9abfd07fe04508ab8e1376fb203496cfede` |
| Mach-O | 18.3 MB, arm64, Swift + AppKit/SwiftUI/Metal; Swift symbols stripped |
| SHA-256 | `1d88c39b3933e46e785f795099e91bcd0ac0dd39a18489d3a60d681844266493` |
| Live copy | `~/.codex/skydive/Skydive.app` |
| App group | `2DC432GLL2.com.openai.sky.Skydive` |
| Task store | `~/Library/Application Support/com.openai.sky.dive/Tasks/<account-hash>/primary.sqlite3` |

Bundled resources (`Skydive_Skydive.bundle`): voice cue sounds (`VoiceSounds/*.caf`,
48 kHz stereo AAC), onboarding media (`SkydiveWelcome.mov`, `PracticeVideo.mp4`,
`DeadAir.m4a`), Metal shaders (`Shaders/BlossomSurface.metal`, `DockMotionBlur.metal`,
`SubmittedInk.metallib`), dock artwork (macOS 26/27), `SkydiveMark.svg`, `CUACursor.tiff`.
`SkydiveHelper.app` (`com.openai.sky.dive.agent`, LSUIElement) is a login-item helper
exposing Mach service `com.openai.sky.dive.agent`; it owns the global shortcut via
Carbon hot keys and ObjC protocols `SkydiveShortcutAgent` / `SkydiveShortcutClient`.
`LiveKitWebRTC.framework` is a native libwebrtc build.

## 2. End-to-end architecture (as shipped)

```
 mic (48 kHz stereo PCM) ──▶ Opus encoder ─┐
 screen (ScreenCaptureKit) ─▶ H.264/H.265 ├─▶ WebRTC (LiveKit) ─▶ Transceiver / engine
   [optional system audio, cursor overlay] │      wss/ICE, data channel, Skydive v1 wire events
                                           ▼
              https+skydive-v1://chatgpt.com/realtime/sd   (HTTP /v1/connect, /v1/initialize)
                                           │
                   model replies: speech + line-based desktop command language
                                           ▼
        local executor: AX API, CGEvent, IOHIDPostEvent, Carbon symbolic hotkeys,
        synthetic cursor, glass annotations, drawing/ink layers, screenshots
                                           │
                 command results + fresh picture ──▶ next model turn
```

Key evidence: `rea-evidence/original-strings.txt` lines 53150–53152
(`https+skydive-v1://chatgpt.com/realtime/sd`, `X-Skydive-Preview`), 59678–59679
(`/realtime/sd`, `/v1/connect`), 53414 (`Skydive audio requires 48 kHz stereo PCM.`),
49147 (`Skydive app server confirmed session.created`), 53286
(`Skydive session.created did not match the WebRTC answer.`), 49777
(`Duplicate Skydive session.created.`), 49100–49136 (wire event name block).

### 2.1 Capture and media

* Screen capture: `ScreenCaptureKit` (`SCStreamOutput`, `SCStreamDelegate`), settings
  `skydive.remoteQuality`, `skydive.displayFrameRate`, `skydive.includeSkydiveUI`,
  `skydive.compositeVideoCursor` (cursor drawn into the stream), `skydive.displayUUID`,
  `skydive.singleDisplay`.
* Video codec: H.264 (`avc1`/`avc3`) or H.265 (`hvc1`/`hev1`), Annex B; types
  `ExternalScreenEncoder`, `PreparedScreenEncoder`, `Skydive.PrepareH264`,
  `Skydive.DrawingFrameDecoder`.
* Audio: Opus, 48 kHz stereo; `skydive.audioSampleRate`,
  `skydive.opusPacketMilliseconds`, `skydive.audioWindowSeconds`; microphone +
  system audio (`DesktopCapture.ScreenAudioMixer/Encoder`, `skydive.sendSystemAudio`,
  `skydive.systemAudioVolume`).
* Transport: `Transceiver` module (`TransceiverBootstrap`, `TransceiverPeer`,
  `TransceiverConversation`, `TransceiverAudioSubmission`, `TransceiverStartup`,
  `TransceiverOpening`, `TransceiverFrameRenderer`, `TransceiverRequest`,
  `TransceiverError`, `DirectAudioDevice`, `WebRTCReservation`, `LocalPeer`,
  `SignalingRedirectRejector`, `TransceiverTelemetryReporter`,
  `WebRTCTeardown`, `TransceiverFactory`) plus `EngineStore`, `EnginePolicy`,
  `AssignedEngine`, `EngineConfiguration`, `EngineCredentials`, `EngineScheme`,
  `EngineConnection`, `EngineLaunch`. Constraint strings: "Skydive offer exceeds
  10 MiB limit", "bootstrap session exceeds 8 MiB", "task snapshot 7 MiB",
  "input exceeds 8192-byte limit".

### 2.2 Wire protocol ("Skydive v1")

Events observed in strings/reflection (JSON event objects with `type`):
`session.created`, `session.history`, `session.state_snapshot`, `input.text.append`,
`tool.result.submit`, `computer.commands`, `computer.label.updated`,
`computer.command.results`, `computer.safety.started`, `computer.safety.finished`,
`computer.inspect.started`, `computer.input.nack`, `telemetry.report`,
`task.activate`, `task.dismiss`, `task.finish`, `memory.attachment.request`,
`memory.attachment.unavailable`, `memory.attachment.chunk`, `memory.history.page`,
`memory.history.request`, `canvas.list`, `annotations.clear`, `audio_clear`.
Diagnostics fields: `skydive_v1_event`, `unsupported_event`, `rejected_event_type`,
`reasoning_effort`, `client_monotonic`, `symbolic_hotkeys`, `reasoning_tokens`,
`wire_bytes_available`, `frame_token_totals`, timings such as
`offer_to_data_channel_open_ms`, `data_channel_open_to_session_created_ms`,
`capture_to_first_accepted_token_ms`, `capture_to_ready_ms`, `ready_to_start_ms`,
`input_video_capture_ntp_ms`, `engine_request_start_ts`,
`engine_first_token_received_ts`, `frame_completed_ts`, `n_input_embeddings`,
`annex_b_start_code_lengths`, `time_to_decode_ms`.

### 2.3 Desktop command language (model output, executed client-side)

From `DesktopCommandSyntax` strings (lines 49885, 52787–52981) and reflected field
names (`move, scroll, click, drag, text, drawing, pointerAngle, confirm, press, hold,
symbolicHotKey, task, sleep, wait, cancelConfirmation, release, clearAnnotations,
canvases, ...`):

* Rule: "Start each command on its own line. release takes no arguments and clears
  all holds." "Earlier commands may already have taken effect. Use this picture to
  decide what to do next. Do not repeat those actions blindly."
* Pointer: `move X,Y [SPEED]`; relative offsets with `+`/`-` signs; presets
  `deliberate`, `balanced`, `fast`; "Ordinary moves on a local capture target use
  logarithmic timing calibrated to those rates at 600 points"; "Timed moves with an
  explicit SPEED use distance divided by speed"; "Fast moves immediately".
* Mouse: `click`, `drag`, `scrollDY[,DX]` ("Use scrollDY or scrollDY,DX with integer
  pixels"), buttons `left`/`right`/`middle`; `press`/`hold`/`release`; errors
  "Mouse button is already held.", "Mouse button is not held.",
  " is already held. Use release before tapping it."
* Keyboard: `press`, `hold`, `release`, `text`, `hotkey`/symbolic hotkeys
  (`spotlight`, `mission_control`, `space_left`, ...); "Use release before text when
  any keys or modifiers are held.", "Symbolic hotkeys are disabled."
* Timing: `sleep` / `sleepMILLISECONDS`; `wait TIMESTAMP` ("one finite, nonnegative
  monotonic reference timestamp in seconds").
* `confirm MILLISECONDS X,Y`: local Mac only ("The confirm command requires the
  local Mac.", "Use release before confirm.", `cancelConfirmation`).
* Screenshots: `screenshot`, `screenshotToClipboard`, `screenshotRegion`,
  `screenshotRegionToClipboard`, `screenshot_region`.
* Drawing (glass annotations): `platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]`,
  `label X,Y [COLOR] [style STYLE | size N] [font "NAME"] [emphasized] [id NAME] : TEXT`,
  `polyline ...`, `arc CX,CY,R,START,END ...`, `circle CX,CY,R ...`,
  `line X1,Y1,X2,Y2 ...`, `rect X1,Y1,X2,Y2 ...`; COLOR name / `#RRGGBB` /
  `#RRGGBBAA`; STYLE ∈ largetitle/title1/title2/title3/headline/body/callout/
  subheadline/footnote/caption1/caption2; "Use a plain left click to dismiss an
  annotation."; `annotations.clear`; `canvas.list`; "Drawing sizes use picture
  pixels, the same units as click coordinates."
* Ink: tools `pen2 pen4 pen6 selection text1`, actions `move/down/up`, `bg on/off/
  move/down/up`, `erase`, `selection copy/cut/paste`, `bg`, `up [X,Y]`.
* Tasks: `task activate|dismiss|finish`, `hangup`, `stop`, `inspect`.

### 2.4 Auth, telemetry, models

* Sign-in goes through the bundled `codex app-server` JSON-RPC
  (`account/login/start`, `account/login/completed`, `chatgptAuthTokens`,
  `auth_status`, `configRequirements/read`); tokens cached in `~/.codex/auth.json`
  (ChatGPT OAuth JWT with `chatgpt_account_id`). REST calls to
  `chatgpt.com/backend-api/wham/usage`, `/backend-api/tbo/primary`, feedback endpoint;
  headers `OAI-Client-Version`, `X-OpenAI-Authorization`, `X-Skydive-Preview`,
  UA `Skydive/1.0 (macOS)`.
* Statsig SDK (client key `client-4tjXAa3NEEmwFtPmk4Zu5DP0IIw4MkYkgwZvjcHh2FC`,
  featureassets.org / prodregistryv2.org) plus protobuf analytics
  (`protobuf_analytics_events.v1.*`, `SkydiveSessionUsage`, `SkydiveProductUsage`,
  enums `SKYDIVE_SESSION_MILESTONE_*`, `SKYDIVE_SESSION_ISSUE_*`, ...); optional
  local sink `http://127.0.0.1:7009/v1/rgstr` (`SKYDIVE_LOCAL_ANALYTICS`).
* Models are server-provided options stored in UserDefaults `skydive.startupModels`:
  `{fetched, profile, models:{default:"fast", options:[{id:"fast", label:"Default",
  caption:"For everyday tasks.", model:"sd-fast"}]}}`. Related settings:
  `skydive.modelName`, `skydive.temperature`, `skydive.reasoning`,
  `skydive.modelReplyTimeout`, `skydive.modelSpeed.*`, `reasoningEffort`.

### 2.5 Local persistence and settings

* v2 task DB `primary.sqlite3`: tables `state`, `pending`, `tasks`, `files`,
  `file_task_refs`, `history_items`, `file_item_refs`, `history_blobs`,
  `history_session`, `rtc_reservation`; task records are JSON
  (`id, changed, title, state, request, created, activated, deactivated,
  last_accessed, hidden, source`); item ids `session1/window0/item000002`; history
  blobs are sealed/encrypted. Legacy schema names (`context_inputs`,
  `context_windows`, `history_sessions`, `history_assistant_chunks`, `note_files`,
  `tasks`, ...) also appear in strings.
* Memory notes (`note_files`, `memory.md`, `preferences.md`, `task1/notes.md`),
  "Clear saved memory"; `activity.sqlite3`
  (`activity(local_hour, metric, total)`); recordings, session logs, drawing
  diagnostics under `~/Library/Logs/Skydive/Drawing`.
* Settings: `skydive.*` UserDefaults keys (launcher, shortcuts, reasoning, drawing,
  recording, remote computers `skydive.remotes.v1`, virtual input, audio, video).
  Local UNIX control socket `/tmp/codex-skydive-XXXX/settings.sock` with
  `SKYDIVE_SETTINGS_SOCKET` / `SKYDIVE_SETTINGS_TOKEN`.
* Remote computers: hostname/IP remote engine, RemoteDesktopConnection/Window/
  InputExecutor, H.264/H.265, pairing codes, keycodes-only keyboard limitation.

## 3. Clean-room reimplementation scope

`scubadive/` in this repo rebuilds the same loop natively with **user-supplied models**
(OpenAI-compatible chat APIs, local Ollama/vLLM/LM Studio/llama.cpp, CLI commands,
offline echo) and platform backends for **macOS, Linux/Omarchy, WSL, Windows**.
It re-implements the documented pieces that define observable behavior: the
line-based command language and its semantics, the desktop-control executor with
hold/release state and annotation dismissal, the glass drawing node model, the
event vocabulary, and task/state snapshots, with an original implementation and
no OpenAI-hosted code or assets. See `docs/PROTOCOL.md` for the wire contract.
