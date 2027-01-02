# Scubadive Link for the Windows console

This receiver handles one task from a local relay. It can open or focus Calculator, Notepad and File Explorer, or move keyboard focus to the Notepad editor or Calculator's zero button. **Focus does not press the button or enter text.** Each action needs its own Yes at the unlocked PC. A connection check does not ask for consent or perform an action.

**Qualification:** the offline inspector and policy tests ran on macOS. The cross-build produced 35 Windows x64 COFF objects per program. The SDK adapter compiled and both executables linked with the Windows toolchain. This does not establish live consent, shell activation, keyboard focus or relay behavior.

## Try a plan without touching the desktop

Run these commands in `blood/windows` with Blood 0.0.30 and Clang 18 or later (Apple Clang 17 or later). This folder is a separate workspace. `--inspect` checks one complete plan on stdin, not an exchange with a running PC. It cannot show a prompt or dispatch an action.

```sh
mkdir -p build
blood build --release -o build/scubadive-link
printf 'LINK/2 TASK 2\nLINK/1 PING\nLINK/1 Focus Notepad editor\n' | build/scubadive-link --inspect
# VALID 2
printf 'LINK/1 Open Notepad file\n' | build/scubadive-link --inspect
# INVALID (exit 2)
```

The second plan fails because a request cannot supply a file, parameter or path. `VALID 2` means two syntactically valid requests, **not** two approved actions. The inspector rejects extra or missing lines, CRLF, invalid UTF-8, input longer than nine 96-byte frames and unknown actions.

On a POSIX build host, run `sh verify.sh` to check and lint the package, run its eight native policy tests, exercise both examples and cross-compile the Blood portion. It creates temporary files under `build/` and removes them on exit. The cross-compilation step is equivalent to:

```sh
blood build --target x86_64-pc-windows-msvc --emit ir -o build/ir
(cd build/ir && clang --target=x86_64-pc-windows-msvc -c ./*.ll)
```

Apple Clang warned about adding an MSVC version to the target triple for each shard. It produced all objects. Compiling `.ll` files does not compile `sdk.c` or produce a Windows executable.

## Build the Windows pair

Start on a Mac with Blood 0.0.30 and Clang 18 or later (Apple Clang 17 or later). From the repository root:

```sh
make windows
```

The target creates `blood/build/windows`. To keep an earlier build, choose another output folder, for example `make windows WINDOWS_OUT="$PWD/blood/build/windows-next"`. Relative paths start in `blood/`. The script stages a fresh bundle rather than merging objects from different builds. It runs `blood build --target windows-x64 --emit ir` separately in `windows` and `join`, compiles each LLVM shard with its manifest's `cflags`, and includes both `blood0.res` files, the receiver's SDK source and the Windows link script. The default compiler is `clang`; `BLOOD_CC` can name another Clang executable.

Copy the **entire output folder** to Windows, preserving `receiver` and `join` as subdirectories. In an **x64 Native Tools Command Prompt for VS 2022** with the MSVC C++ tools and Windows 10 or 11 SDK, change to the copied folder and run:

```bat
build-windows.cmd
scubadive-link.exe --help
```

The script compiles `receiver\sdk.c` as C11 with the dynamic MSVC runtime, then links `scubadive-link.exe` and `join.exe` side by side. Run the copy of the script **inside the bundle**, not the one at the source tree root. No Windows Blood installation is needed for this step. The generated code targets x86-64-v3. Keep the executables together and use the [Join guide](../join/README.md) for the local console workflow.

The package links Win32 directly. `sdk.c` provides the Windows SDK's typed COM calls and synchronous window enumeration callbacks. Blood owns the action list, window and control selection, all consent and timing decisions, dispatch and status checks. No Rust or Python runtime is required.

## Attach the local relay

The relay starts `scubadive-link.exe --receive [--source ALIAS]` with separate inherited input and output pipes in the **current unelevated Windows console session**. This is an integration command, not an interactive terminal command. The optional local label uses 1 to 32 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. It appears in the prompt as a relay label, not proof of identity. Without it, the prompt says `local pipe`.

The relay is responsible for authenticating the connection, keeping the pipes private, reading replies and closing input on cancellation. The receiver has no network listener, account login, task installation, service, desktop switch or cross-session bridge. Windows OpenSSH session 0 is not an interactive console. Launching the receiver there does not connect it to a desktop. `--receive` refuses non-Windows hosts and does not use a terminal or file as its action stream.

Use printable ASCII, at most 95 bytes before a single LF. Send one request, or first send `LINK/2 TASK N` with one digit from 2 through 8. No reply is sent for the header. Send each next request only after the previous success. Prefix each entry below with `LINK/1 `:

| Request | Success | What is checked |
| --- | --- | --- |
| `PING` | `CONSOLE` | Same active console, limited token and Default input and thread desktops. This does not test the prompt. |
| `Open Calculator`, `Open Notepad`, `Open File Explorer` | `FRONT` | Open the fixed system path visibly through the Windows shell and check the foreground app. |
| `Focus Calculator`, `Focus Notepad`, `Focus File Explorer` | `FRONT` | Find exactly one matching visible window, recheck its handle and owner and confirm it became foreground. |
| `Focus Notepad editor`, `Focus Calculator zero` | `FOCUSED` | Keep one matching window already in front. Re-identify the same UI Automation element and check actual keyboard focus. |

For each action, read the action, system path and relay label on the PC. Choose **No** to stop. No is the default. Only a timely local **Yes** produces `LINK/1 READY ` followed by 32 lowercase hexadecimal digits from Windows system randomness. The relay must return `LINK/1 LIVE ` with that exact identifier within three seconds. A response proves liveness, not approval. The receiver checks the pipe, console, deadline and selected identity again before dispatch. No wire message can supply a consent answer.

The task has 45 seconds from receiver startup. Each action has at most 30 seconds including lookup, review and liveness. The dialog rounds its remaining timeout down to whole seconds; less than one second left expires without a prompt. A pending prompt may stay visible after cancellation. Closing the relay cannot undo an already released step. Foreground verification waits up to three seconds within the task deadline. These are release and observation deadlines, not a guarantee that a stalled OS call or blocked pipe write will return in time.

### If a step stops

Every reply uses `LINK/1 ` plus a status. A failure ends the task immediately; successful earlier steps are not rolled back or repeated. The receiver validates a live stream one step at a time. The sender should validate the entire plan before starting it.

- `INVALID`: fix the framing or canonical request. `UNAVAILABLE`: check the interactive console, elevation, unlock state and prompt availability.
- `APP`: the fixed system executable or shell apartment could not be prepared. `NOTRUNNING` or `AMBIGUOUS`: open the intended app locally or leave just one matching window visible.
- `CONTROL`: place the intended window in front and check that the control is enabled and visible. Notepad needs one recognized native edit child; Calculator needs one `num0Button` descendant. Password and non-focusable controls do not qualify.
- `DENIED`, `EXPIRED`, `CANCELLED`: no release. Check the local decision or relay connection before starting a new request. `CHANGED`: target or console changed, or Windows refused dispatch.
- `UNVERIFIED` or a lost final reply: **look at the PC before retrying**. The operation may already have happened. A foreground observation does not establish that a new window was created.

Exit 0 reports that the protocol completed, including a returned refusal. Read the status, not just the exit code. Bad invocation or invalid inspection returns 2; unavailable receiver pipes or a failed reply write return 4.

### Identity and limits

Only system `System32\calc.exe`, `System32\notepad.exe` and `explorer.exe` are eligible for Open. The receiver gets the Windows directory from the OS and holds a read handle without write/delete sharing through verification. It checks running window owners using query-only process handles, exact image paths or the Microsoft Calculator/Notepad package family. File Explorer also requires `CabinetWClass`. No screen, document, control name, typed text or clipboard content is requested. Only statuses and fresh challenge identifiers go back over the pipe.

The native enumeration buffer holds 4,096 handles per lookup and refuses overflow rather than selecting a partial result. Unqueryable owners cannot qualify. Packaged app versions with other window hosts, class names or automation IDs may not be recognized. Windows can refuse foreground changes. The final OS checks and dispatch are not atomic, and a trusted relay is still required.

## Local comparison

An offline macOS arm64 comparison used a Blood 0.0.23 release build and a temporary optimized Rust 1.100.1 inspector calling the local Build 10 receiver's `task_size`, `Action::parse` and canonical `text` functions. Both consumed the same stdin bytes and returned the same output and exit status. The Rust source is not distributed here. Each number is a median of 31 process launches after two warmups per program and input, alternating order and including process startup, pipes and exit.

| Input | Blood | Rust comparator |
| --- | ---: | ---: |
| One `PING` | 2.643 ms | 2.678 ms |
| All eight actions | 2.584 ms | 2.584 ms |
| Same batch with `Open File Explorer now` | 2.684 ms | 2.789 ms |

Startup dominates this small sample. It shows no meaningful speed advantage and says nothing about Windows dialog, UI Automation or relay latency. The policy tests cover exact routing, malformed tasks and labels, session and token checks, timeout boundaries, mismatched liveness, target ambiguity, owner changes, unsafe control properties and unverified focus. They cannot establish that Windows granted focus or that a real user approved anything.
