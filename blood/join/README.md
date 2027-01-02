# Join from the Windows console

## Build both executables

On a Mac with Blood 0.0.30 and Clang 18 or later (Apple Clang 17 or later), start at the repository root:

```sh
cd blood
sh build-windows.sh
```

Copy the whole `blood/build/windows` folder to the Windows PC. Preserve the `join` and `receiver` subfolders. For another build use a new folder, for example `sh build-windows.sh build/windows-next`. In an **x64 Native Tools Command Prompt for VS 2022** with the MSVC C++ tools and Windows 10 or 11 SDK, change to the copied folder and run:

```bat
build-windows.cmd
scubadive-link.exe --help
```

The bundle contains the compiled Blood objects, Windows resources, SDK binding source and link command. Windows does not need Blood for the link. The two resulting executables target x86-64-v3. See the [receiver build guide](../windows/README.md#build-the-windows-pair) for details.

## Join a pending task

Keep `join.exe` beside the trusted `scubadive-link.exe` receiver. Use the Windows system OpenSSH client with an existing trusted profile, a verified host key in known hosts, and credentials that work without prompting. The Mac must have Scubadive Link installed and a pending session for the label.

From the Windows user's existing local console, run:

```powershell
.\join.exe MAC_ALIAS LABEL
```

Both values take 1 to 32 ASCII letters, digits, underscores or hyphens and must start with a letter or digit. `MAC_ALIAS` selects the SSH profile and identifies the source in the receiver. `LABEL` selects the Mac session. The only remote command is `~/Applications/Scubadive-Link.app/Contents/MacOS/link --join LABEL`.

Join starts both processes as the caller. It uses the system directory and its own executable directory, not a shell or a PATH search. SSH runs in batch mode with strict host key checking, no PTY and no forwarding. Each process gets its own anonymous input and output pipes. Neither stderr nor console input is part of the protocol.

The receiver controls approvals. Join relays the original challenge and matching live response, never an approval of its own. A single request or a task of two to eight steps has 45 seconds in total. Frames must be printable ASCII with at most 95 bytes before LF. A refusal ends the task. An invalid frame, broken pipe, timeout or child failure ends the connection. A failed connection does not undo a step already performed.

Exit codes: `0` for a completed exchange with both children successful, `1` for a refusal or connection failure, `2` for invalid arguments.

## Offline checks

```text
blood check
blood test --engine native src/relay_tests.blood
blood lint
blood build --target windows-x64 --emit ir -o join-ir
```

The protocol tests use synthetic frames. The macOS native pipe test uses disposable local pipes and does not start SSH or the receiver. Cross-compilation to IR does not test Windows process creation or console behavior.
