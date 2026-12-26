"""Exercise the built CLI through pipes and a one-shot local socket, never a desktop action."""

import os
from pathlib import Path
import secrets
import select
import socket
import subprocess
import time
import unittest
from contextlib import contextmanager


LINK = Path(__file__).resolve().parents[2] / "build" / "link"
LOOPBACK = socket.inet_ntoa(socket.INADDR_LOOPBACK.to_bytes(4, "big"))
ENV = {**os.environ, "SSH_CONNECTION": f"{LOOPBACK} 50000 {LOOPBACK} 22"}
CHALLENGE = b"0123456789abcdef0123456789abcdef"


@contextmanager
def process(*args):
    with subprocess.Popen(
        [LINK, *args],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=ENV,
        bufsize=0,
    ) as child:
        try:
            yield child
        finally:
            if child.poll() is None:
                child.kill()


@contextmanager
def pairing(*steps):
    label = secrets.token_hex(8)
    path = Path("/tmp") / f"scubadive-{os.geteuid()}-{label.encode().hex()}"
    with process("--to", f"windows:{label}", *steps) as sender:
        deadline = time.monotonic() + 2
        while not path.is_socket():
            if sender.poll() is not None or time.monotonic() >= deadline:
                raise AssertionError("The sender did not publish a socket")
            time.sleep(0.005)
        with process("--join", label) as relay:
            yield sender, relay
    if path.exists():
        raise AssertionError("The one-shot socket survived pairing")


def frame(child):
    if not select.select([child.stdout], [], [], 2)[0]:
        raise AssertionError("No frame arrived")
    return child.stdout.readline(97)


class Loopback(unittest.TestCase):
    def test_mac_ping_and_rejection(self):
        def receive(data, env=ENV):
            return subprocess.run(
                [LINK, "--receive"], input=data, env=env, capture_output=True, timeout=3
            )

        check = receive(b"LINK/1 PING\n")
        self.assertIn(
            (check.returncode, check.stdout),
            [(0, b"LINK/1 PONG\n"), (1, b"LINK/1 UNAVAILABLE\n")],
        )
        missing = receive(b"LINK/1 PING\n", {**ENV, "SSH_CONNECTION": ""})
        self.assertEqual((missing.returncode, missing.stdout), (1, b""))
        for data in [
            b"LINK/1 PING\r\n",
            b"LINK/1 PING\nLINK/1 PING\n",
            b"LINK/2 TASK 9\n",
            b"LINK/1 Open Notepad\n",
        ]:
            bad = receive(data)
            self.assertEqual((bad.returncode, bad.stdout), (1, b"LINK/1 INVALID\n"))

    def test_two_checks_and_clean_eof(self):
        with pairing("--check", "--check") as (sender, relay):
            self.assertEqual(frame(relay), b"LINK/2 TASK 2\n")
            for _ in range(2):
                self.assertEqual(frame(relay), b"LINK/1 PING\n")
                relay.stdin.write(b"LINK/1 CONSOLE\n")
            self.assertEqual(relay.communicate(timeout=2), (b"", b""))
            self.assertEqual(relay.returncode, 0)
            self.assertEqual(
                sender.communicate(timeout=2), (b"1/2 CONSOLE\n2/2 CONSOLE\n", b"")
            )
            self.assertEqual(sender.returncode, 0)

    def test_decline_stops_the_batch(self):
        with pairing("Open Notepad", "--check") as (sender, relay):
            self.assertEqual(frame(relay), b"LINK/2 TASK 2\n")
            self.assertEqual(frame(relay), b"LINK/1 Open Notepad\n")
            self.assertEqual(relay.communicate(b"LINK/1 DENIED\n", timeout=2)[0], b"")
            out, err = sender.communicate(timeout=2)
            self.assertEqual((sender.returncode, out), (1, b""))
            self.assertIn(b"declined", err)

    def test_unexpected_or_premature_reply_stops_before_live(self):
        for reply in [
            b"LINK/1 READY bad\n",
            b"LINK/1 FRONT\n",
            b"LINK/1 READY " + CHALLENGE + b"\nLINK/1 FRONT\n",
        ]:
            with pairing("Open Notepad") as (sender, relay):
                self.assertEqual(frame(relay), b"LINK/1 Open Notepad\n")
                self.assertEqual(relay.communicate(reply, timeout=2)[0], b"")
                out, err = sender.communicate(timeout=2)
                self.assertEqual((sender.returncode, out), (1, b""))
                self.assertNotIn(b"after release", err)

    def test_loss_after_live_is_not_a_refusal(self):
        with pairing("Open Notepad", "--check") as (sender, relay):
            self.assertEqual(frame(relay), b"LINK/2 TASK 2\n")
            self.assertEqual(frame(relay), b"LINK/1 Open Notepad\n")
            relay.stdin.write(b"LINK/1 READY " + CHALLENGE + b"\n")
            self.assertEqual(frame(relay), b"LINK/1 LIVE " + CHALLENGE + b"\n")
            self.assertEqual(relay.communicate(timeout=2)[0], b"")
            out, err = sender.communicate(timeout=2)
            self.assertEqual((sender.returncode, out), (1, b""))
            self.assertIn(b"unverified after release", err)


if __name__ == "__main__":
    unittest.main()
