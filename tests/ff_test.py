#!/usr/bin/env python3
"""ff: картинка и текст влезают в окно любого размера и перерисовываются вместе с ним."""
import fcntl, os, pty, re, select, shutil, signal, struct, sys, tempfile, termios, time, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()=>][0B]?")

def logo(name):
    with open(f"{REPO}/fastfetch/{name}.txt") as f:
        return f.read().split()

BIG, MEDIUM, SMALL = logo("logo"), logo("logo-medium"), logo("logo-small")

@unittest.skipUnless(shutil.which("fish") and shutil.which("fastfetch"), "нет fish или fastfetch")
class FF(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        conf = f"{self.home.name}/.config"
        shutil.copytree(f"{REPO}/fastfetch", f"{conf}/fastfetch")
        shutil.copytree(f"{REPO}/fish/conf.d", f"{conf}/fish/conf.d")

    def start(self, cols, rows):
        env = {"HOME": self.home.name, "PATH": os.environ["PATH"], "TERM": "xterm-kitty",
               "LANG": "C.UTF-8", "fish_features": "no-query-term"}
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            os.execvpe("fish", ["fish", "-i"], env)
        self.addCleanup(self.stop, self.pid, self.fd)
        self.read()

    def stop(self, pid, fd):
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
        os.close(fd)

    def read(self, quiet=0.7):
        out = b""
        while select.select([self.fd], [], [], quiet)[0]:
            try:
                out += os.read(self.fd, 65536)
            except OSError:
                break
        return out.decode(errors="replace")

    def type(self, text):
        os.write(self.fd, text.encode() + b"\r")
        return self.read()

    def resize(self, cols, rows):
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        return self.read()

    def picture(self, out):
        """Какая картинка нарисована и не шире ли окна строки с ней."""
        plain = ANSI.sub("", out)
        found = [n for n, l in (("big", BIG), ("medium", MEDIUM), ("small", SMALL))
                 if all(any(row in s for s in plain.splitlines()) for row in l)]
        return found, plain

    def check(self, out, name, cols):
        found, plain = self.picture(out)
        self.assertEqual(found, [name])
        rows = [s.rstrip() for s in plain.splitlines() if re.search("[⠁-⣿]|  ->  ", s)]
        self.assertLessEqual(max(map(len, rows)), cols)
        self.assertIn("Kernel", plain)
        self.assertIn("Uptime", plain)

    def test_sizes(self):
        for cols, rows, name in ((140, 45, "big"), (105, 45, "medium"), (91, 45, "small"),
                                 (60, 50, "small"), (140, 30, "medium"), (140, 22, "small")):
            with self.subTest(cols=cols, rows=rows):
                self.start(cols, rows)
                self.check(self.type("ff"), name, cols)

    def test_wrap_is_off_while_drawing(self):
        self.start(40, 24)
        out = self.type("ff")
        self.assertLess(out.index("\x1b[?7l"), out.index(SMALL[0]))
        self.assertGreater(out.rindex("\x1b[?7h"), out.index("Uptime"))

    def test_redraws_on_resize(self):
        self.start(140, 45)
        self.type("ff")
        self.check(self.resize(91, 45), "small", 91)
        self.check(self.resize(140, 45), "big", 140)

    def test_no_redraw_after_another_command(self):
        self.start(140, 45)
        self.type("ff")
        self.type("echo hi")
        self.assertEqual(self.picture(self.resize(91, 45))[0], [])

    def test_typed_text_survives_redraw(self):
        self.start(140, 45)
        self.type("ff")
        os.write(self.fd, b"echo a''bc")
        self.read()
        self.resize(91, 45)
        self.assertIn("\nabc", ANSI.sub("", self.type("")).replace("\r", ""))

    def test_pipe_and_arguments_go_to_fastfetch(self):
        self.start(91, 45)
        self.assertNotIn("\x1b[2J", self.type("ff | string match '*Kernel*'"))
        out = self.type("ff --version")
        self.assertIn("fastfetch", out)
        self.assertNotIn("Kernel", out)

if __name__ == "__main__":
    unittest.main()
