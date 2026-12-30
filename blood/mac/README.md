# Link on macOS

The receiver asks the person at the Mac to approve **one action**. The native alert shows the action, resolved app path and SSH source. **Deny** is the default. Only **Allow once** before the deadline creates a permit. The timeout includes lookup and review, and never exceeds 30 seconds. A disconnected sender may leave the alert visible until it expires.

## Actions

- `Open Calculator` starts Calculator or brings its running instance forward. `Focus Calculator` only works if it is already running. Both verbs support Browser, Chrome, Safari, Finder, Notes, Calendar, Mail, Calculator and TextEdit. Browser resolves to the default HTTPS handler. Lookup does not open a web page.
- `Scroll down in Safari` and `Scroll up in Safari` also work with Chrome, Finder and TextEdit. The app must already be in front. Link checks the standard, nonmodal window and the content under its center. In TextEdit the center must hit the focused text area. One approval posts one vertical wheel event to the selected process. Link never focuses an app to make scrolling possible.

The Mac must have a signed-in, unlocked console belonging to the receiver's non-root user. Scroll requires existing Accessibility and event-posting permission. Link does not request those permissions, change preferences, type, click, run commands or take screenshots. A check for console availability does not test whether a prompt can appear or a particular app can be controlled.

## Receiver contract

Declare `Dep { name: "mac", allow_ffi: true }` and `provide { mac.Mac }` at the receiver's main entry point. Run the calls on the main thread so AppKit can refresh its process list. All four operations need `mac.Mac` and return no Blood failures.

1. `available() -> bool` checks console ownership and session state without presenting a dialog.
2. `review(action: str, source: str, timeout_ms: u64) -> Result<Approval, str>` accepts exact action spelling. The receiver must derive the source from the validated SSH connection, not the request. The label accepts 1 to 64 ASCII letters, digits or characters from `:.-_%`.
3. After `.Ok(permit)`, issue a fresh liveness challenge for this step. On disconnect, timeout or a wrong reply, call `cancel(move permit)`. Otherwise call `perform(move permit) -> str`. The permit is linear and cannot be constructed by a caller. The platform package does not read the connection or authenticate the source.

The receiver adds the wire prefix. `INVALID` means an unsupported request or source. `APP` means lookup or identity checks failed, `NOTRUNNING` means the action needs a running app, and `WINDOW` means the focused content could not be verified. `DENIED`, `EXPIRED` and `UNAVAILABLE` cover refusal, expiry and unavailable system services or console. `CHANGED` means revalidation or dispatch failed.

`FRONT` means the selected app was observed in front within three seconds. `SCROLLED` means the event was posted and the same target was observed afterward. macOS provides no delivery acknowledgement, so this does **not** prove page movement. `UNVERIFIED` means dispatch occurred but the result could not be confirmed. Check the Mac before retrying.

## Limits and checks

Link compares canonical bundle and executable paths, file identities, the running process and the console user again after approval. Scroll also compares the window number, bounds, Accessibility window and content objects, and a bounded sample of control labels and positions. The sample stays local, skips text field contents and is not a complete document comparison. An app can change content in place. The checks and OS dispatch are not atomic. The platform cannot revoke an event already posted or restrict what an SSH account can do outside Link.

From the `blood` workspace on Apple silicon with Blood 0.0.28:

```sh
blood check mac/src/*.blood
blood lint mac/src/*.blood
blood test mac/src/consent_tests.blood mac/src/native_tests.blood --engine native
```

These tests exercise invalid and expired requests, identity rules, window changes and a read-only Finder lookup. They do not exercise a live prompt, app activation or scrolling.
