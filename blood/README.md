# Scubadive Link

Request a named action on a second computer. The sender is a native Mac app or command. The person at the destination decides whether to allow each action. A connection check is the only step that needs no approval. Link does not transmit screenshots, text from the destination, or a general command line.

**Review status:** the macOS app, CLI, local exchange and Windows executables have been built and exercised. Live SSH pairing, human approval, app activation, scrolling and Windows control focus have not been qualified together. Use the [release checklist](#before-live-use) before rollout. This is separate from the [Python desktop tool](../README.md).

## Build on Apple silicon

From the **repository root** on macOS 15 or newer, use [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30), Clang 18 or newer (Apple Clang 17 or newer) and the Xcode command line tools (Make, SDK, `codesign` and `ditto`). Make runs `blood pkg fetch` for the locked UI dependencies before invoking the compiler. The first build needs network access unless those packages are already cached. Neither Link nor its installer runs Python.

```sh
blood --version
make build
blood/build/link --plan windows:desk --check 'Open Notepad'
make install PREFIX="$HOME"
open "$HOME/Applications/Scubadive-Link.app"
```

`make` builds the same app and CLI. `make cli` builds only `blood/build/link`. The app starts the sibling `link` helper with an argument vector, not a shell. The installed `bin/scubadive-link` is a relative symlink to that helper. Keep the bundle intact. There is no daemon to start.

`PREFIX` defaults to your home directory, matching the fixed SSH path on a Mac that accepts a connection. Another prefix works for local planning and sending to a Mac. The installer refuses to overwrite either path. To stage without installing into your home directory:

```sh
stage=$(mktemp -d)
make install DESTDIR="$stage" PREFIX=/opt/link
"$stage/opt/link/bin/scubadive-link" --plan mac --check
```

`make package` writes `blood/build/Scubadive-Link-macos-arm64.zip`. It stages the same layout, archives it with `ditto`, extracts it and verifies the signature. To try the archive, unpack with `ditto -x -k blood/build/Scubadive-Link-macos-arm64.zip "$stage/unpacked"` and run `"$stage/unpacked/bin/scubadive-link" --help`. Keep `bin` and `Applications` together. The signature is ad hoc for local use, not a Developer ID signature or notarization.

### Offline checks

`make check-blood` builds and checks the Mac package, lints the sources, runs native consent, refusal, relay and plan tests, and exercises the packaged command outside the checkout. It does not connect to a peer, request approval or control a desktop. To prohibit package downloads with a warm cache, use `BLOOD_OFFLINE=1 make check-blood`.

`make check-plan` needs a POSIX host supported by Blood, Make and Clang, not a Mac desktop or Windows SDK. It builds the offline-only `plan.main` and a host build of the Windows `--inspect` command. It checks the exact frames, rejection of an invalid last step, and a denied transcript. Neither binary in this check sends requests.

### First try: no connection

In the app select **Windows**, enter the pairing label `desk`, then choose **my downloads**. Link suggests File Explorer. **Use suggestion** edits the draft, **Add step** adds `LINK/1 Open File Explorer`, and **Review plan** shows what would go to the PC. Choose **Cancel** to return without sending. The app keeps separate Mac and Windows plans. It cannot select a Downloads folder or supply a file path.

From `blood/`, these commands stay local. Each line of input is a separate draft. `--route` and `--route-windows` show the decision, application and elapsed nanoseconds. `--explain` and `--explain-windows` show the reason instead.

```sh
printf 'Open Calculator\nmy inbox\nDo not open Safari\n' | build/link --explain
printf 'my downloads\nDo not open Notepad\n' | build/link --explain-windows
build/link --plan windows:desk --check 'Open Notepad' 'Focus Notepad editor'
```

The last command prints a complete plan, not approval or evidence of execution:

```text
LINK/2 TASK 3
LINK/1 PING
LINK/1 Open Notepad
LINK/1 Focus Notepad editor
```

A plan contains one to eight exact steps. A single step has no `TASK` header. A bad step, even the last one, produces no plan. Suggestions and refusals are not wire commands. `--plan` and `--to` use the same validation. The destination is a trusted Mac SSH alias or `windows:LABEL`. Aliases and labels have 1 to 32 ASCII letters, digits, underscores or hyphens and start with a letter or digit.

## Connect two computers

These commands initiate real requests. Agree on the test with the person at the destination first. Use an existing trusted SSH profile with a verified host key and noninteractive authentication. Never put a password in a label or command. The Mac that accepts SSH needs the intact bundle at `~/Applications/Scubadive-Link.app`. Link does not change Remote Login or grant operating system permissions.

### Mac destination

On the sending Mac, replace `studioMac` with the receiving Mac’s trusted alias:

```sh
build/link --check-link studioMac
build/link --to studioMac 'Open Calculator'
```

The system SSH client starts the fixed `link --receive` command on the receiving Mac. A successful check returns `1/1 PONG`. A real action shows the resolved target, action and source at the receiver. Deny is the default. Each approval is single use. See [Mac actions, identity checks and limits](mac/README.md) for the eligible apps, focus requirements and scroll permissions.

### Windows destination

Use the [cross-build instructions](windows/README.md#build-the-windows-pair). Run `make windows` on the Mac. Transfer the resulting bundle to Windows, run its `build-windows.cmd` in a VS 2022 x64 developer prompt, and keep `join.exe` beside `scubadive-link.exe`. The receiver uses a small C adapter for Windows SDK calls. Blood handles the policy, session and relay.

Start a check on the Mac with `build/link --check-link windows:desk`. While it waits, the person at the unlocked Windows console runs `join.exe senderMac desk` with their trusted SSH alias for the sending Mac. The PC starts SSH back to the Mac and runs its own receiver in the interactive user session. A successful check returns `1/1 CONSOLE`. For a real plan, start a **new** session with `build/link --to windows:desk 'Open Notepad' 'Focus Notepad editor'`, then join again. Focus does not type or press a button.

See [Windows console requirements](windows/README.md), [join behavior](join/README.md) and [one-shot Mac pairing](pair/README.md). No scheduled task, background listener or desktop session switch is required. The temporary Unix socket checks the peer user ID. Another process under that user can still select the same label. The label is not authentication. SSH itself grants access beyond Link; trust the accounts, hosts, profiles and local tools on both ends.

## Read a result

`--session DEST STEP STEP ...` is the two-to-eight-step form of `--to`. The sender writes a numbered line only after the expected reply. Each step waits for the previous one. A denial or protocol failure stops the remaining steps. Canceling does not undo anything already done. There is no automatic retry.

| Reply | Meaning |
|---|---|
| `PONG` / `CONSOLE` | The Mac or Windows receiver answered a check. No desktop action or permission test. |
| `FRONT` | The target was observed in front. This does not prove that a new window opened. |
| `FOCUSED` | The Windows receiver verified focus on the selected control. |
| `SCROLLED` | macOS accepted an event and the target still matched. Movement is not verified. |

For an action, the receiver asks for consent, sends a fresh `READY` challenge, waits for the matching `LIVE`, then rechecks the target before dispatch. The challenge checks liveness, not identity. A single check gets 20 seconds; a task gets 45 seconds total. Each approval has at most 30 seconds and the liveness reply has at most three. A lost result after release means **the action may have run**. Look at the destination before trying again. Exit 0 on the sender means a clean exchange, 1 means refusal or incomplete verification, and 2 means invalid use.

`--audit DEST` checks an interleaved transcript with elapsed milliseconds, a tab and one LF-terminated frame per line. It accepts up to 4,096 bytes. For example:

```sh
printf '0\tLINK/1 PING\n17\tLINK/1 CONSOLE\n' | build/link --audit windows:desk
# trace=consistent
```

A consistent trace cannot establish that a person consented, that a device is genuine or that the desktop changed. Link does not keep an audit log for you.

## Speed and safety

On one Apple silicon Mac, the release CLI and the Rust Build 10 executable received the [same 724 distinct drafts](parity/src/cases.blood). All 724 routing decisions and all 724 explanations agreed for **each** platform. The 21 labeled Mac cases also matched their expected decision and application. The harness compares all fields except elapsed time for routes. The numbers below are the medians reported by each router, in nanoseconds per draft, from one run. Windows here is a routing mode on the Mac.

| Input | Rust Build 10 | Blood 0.0.23 |
|---|---:|---:|
| Mac direct | 334 | 209 |
| Mac suggestion or refusal | 958 | 958 |
| Windows direct | 125 | 250 |
| Windows suggestion or refusal | 416 | 459 |

Blood saved 125 ns on direct Mac requests and tied on the other Mac requests. It took 125 ns longer on direct Windows requests and 43 ns longer on the others. These tiny timings are sensitive to timer resolution and machine load. They exclude process startup, SSH, rendering, approval and OS actions. The [Windows inspector comparison](windows/README.md#local-comparison) showed no meaningful launch-time advantage.

`make check-blood` includes the Python 3 loopback tests, which use temporary local sockets. To run individual checks or the optional comparison, use these commands from `blood/`.

```sh
make check
make test
make compare BUILD10=/path/to/original/scubadive
```

The original Build 10 executable is not distributed here. `make test` does not need it. On macOS 62 native tests passed, including the platform policy and relay tests. A two-process pairing test and five CLI loopback tests covered checks, malformed input, denial, premature replies and disconnect after release. Those tests supply synthetic metadata and protocol frames to local processes. They never request a real desktop action. The packaged app was also exercised through suggestion, plan, review and cancel.

Both programs linked and ran on Windows x64. `--inspect` accepted the three-step plan above and rejected a filename, truncated task, CRLF and Mac-only action. `join.exe` rejected an invalid alias with exit 2. These are offline checks. Matching a finite set of refusals is not proof of equivalent safety. OS calls use native bindings, and validation and dispatch are not atomic.

## Earlier routing comparison

The Scuba Labs study reports an earlier run on one Apple silicon Mac with the same 724 distinct drafts. These are the medians in nanoseconds per draft, not additional samples from the [current comparison](#speed-and-safety). Windows here is a routing mode on the Mac.

| Input | Rust Build 10 | Blood 0.0.23 |
|---|---:|---:|
| Mac direct | 500 | 208 |
| Mac suggestion or refusal | 1,708 | 459 |
| Windows direct | 83 | 145 |
| Windows suggestion or refusal | 1,042 | 416 |

Direct Windows routing regressed by 62 ns. The other three samples improved. These tiny timings are sensitive to timer resolution and machine load. They exclude process startup, SSH, rendering, approval and OS actions. The [Windows inspector comparison](windows/README.md#local-comparison) showed no meaningful launch-time advantage.

## Before live use

Use two consenting operators and disposable, nonsensitive windows. Record the sender result and what the receiving operator actually saw for each case:

1. Check each route with no action. Confirm the expected platform reply, then confirm that a locked or missing console does not accept a task.
2. Decline an action in a two-step task. Confirm neither that action nor the next one runs. Repeat with the approval left to expire.
3. Approve one harmless open and one focus request individually. Verify the correct app or control, and no typing or button press. Change the active target during review and check that a mismatched target is refused.
4. Test a Mac scroll in a disposable document. Record actual movement separately from the event receipt.
5. Disconnect before and after release. Confirm that no later step runs, no retry occurs and a missing post-release result stays uncertain. Stop rollout if any observation disagrees with the receipt.
