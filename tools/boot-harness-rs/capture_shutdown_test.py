"""QMP shutdown after a verified capture."""
from pathlib import Path
from subprocess import TimeoutExpired
import unittest
from unittest.mock import Mock

import capture


class CaptureShutdownTests(unittest.TestCase):
    def test_clean_exit_after_lost_quit_reply(self):
        for response in (b"", ConnectionResetError()):
            with self.subTest(response=response):
                stream = Mock()
                stream.readline.side_effect = [response]
                process = Mock()
                process.poll.return_value = None
                process.wait.return_value = 0
                capture.finish_capture(stream, process, Path("logs"))
                stream.write.assert_called_once_with(b'{"execute": "quit"}\n')
                process.wait.assert_called_once_with(timeout=30)

    def test_lost_quit_reply_requires_clean_host_exit(self):
        stream = Mock()
        stream.readline.return_value = b""
        process = Mock()
        process.poll.return_value = None
        process.wait.return_value = 2
        with self.assertRaisesRegex(RuntimeError, "QEMU exited with status 2"):
            capture.finish_capture(stream, process, Path("logs"))
        process.wait.side_effect = TimeoutExpired("qemu", 30)
        with self.assertRaises(TimeoutExpired):
            capture.finish_capture(stream, process, Path("logs"))

    def test_protocol_errors_and_early_disconnects_propagate(self):
        stream = Mock()
        stream.readline.return_value = b'{"error": "rejected"}\n'
        process = Mock()
        process.poll.return_value = None
        with self.assertRaisesRegex(RuntimeError, "QMP quit"):
            capture.finish_capture(stream, process, Path("logs"))
        stream.readline.return_value = b""
        with self.assertRaises(capture.QmpDisconnected):
            capture.command(stream, "screendump")
