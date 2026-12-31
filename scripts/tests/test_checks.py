import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from check_licences import problem, web_packages
from check_private_files import content_problem, find_problems, name_problem


class PrivateFiles(unittest.TestCase):
    def test_blocks_media_and_secrets(self) -> None:
        for path in (
            *("a/IMG_1.HEIC", "x.MOV", "song.mp3", "trip.mpg", "clip.wmv", "a.jfif"),
            *(".env", ".env.local", "apps/web/.env.production", ".envrc", "k/server.pem"),
            *("client_secret_1.apps.googleusercontent.com.json", "token.json", "id_ecdsa"),
            "gcp-service-account.json",
        ):
            self.assertIsNotNone(name_problem(path), path)

    def test_allows_normal_files(self) -> None:
        for path in (
            *(".env.example", "docs/MUSIC.md", "apps/web/app/page.tsx", "keyboard.ts"),
            *("docs/mp3.md", "icon.svg", "apps/web/vitest.config.mts", "design-token.json"),
        ):
            self.assertIsNone(name_problem(path), path)

    def test_sees_through_a_changed_name(self) -> None:
        camera = bytearray(200)
        camera[4] = camera[196] = 0x47
        for head in (
            *(b"\xff\xd8\xff\xe0", b"\0\0\0\x18ftypheic", b"\xff\xfb\x90", b"\0\0\x01\xba"),
            bytes(camera),
        ):
            self.assertIsNotNone(content_problem(head, 200), head[:12])
        self.assertIsNone(content_problem(b"# A normal file\n", 16))
        self.assertIsNotNone(content_problem(b"text", 6_000_000))


class History(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init")
        self.commit("readme.md", b"hello")
        self.assertEqual(find_problems(self.root), [])

    def git(self, *args: str) -> None:
        who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
        subprocess.run(["git", *who, *args], cwd=self.root, check=True, capture_output=True)

    def commit(self, name: str, content: bytes) -> None:
        (self.root / name).write_bytes(content)
        self.git("add", "-f", ".")
        self.git("commit", "-m", name)

    def test_finds_files_deleted_later(self) -> None:
        for name, content in (
            ("beach day.jpg", b"photo"),
            ("notes.txt", b"\xff\xd8\xff\xe0" + bytes(20)),
            ("dump.bin", b"x" * 6_000_000),
        ):
            self.commit(name, content)
            self.git("rm", name)
            self.git("commit", "-m", "delete")
        found = [line.split(":")[0] for line in find_problems(self.root)]
        self.assertEqual(found, ["beach day.jpg", "dump.bin", "notes.txt"])

    def test_finds_staged_files_before_they_are_committed(self) -> None:
        (self.root / ".env").write_text("KEY=1")
        self.git("add", "-f", ".env")
        self.assertEqual(len(find_problems(self.root)), 1)


class Licences(unittest.TestCase):
    def test_asks_about_risky_missing_or_unusual_licences(self) -> None:
        for licence in (
            *("CC BY-NC-SA 4.0", "CC-BY-NC-4.0", "Free for non-commercial use", "UNLICENSED"),
            *("AGPL-3.0-or-later", "GNU Affero General Public License v3", "GPL-3.0-only"),
            *("BUSL-1.1", "LicenseRef-NVIDIA-SOLA", "All rights reserved", "NOASSERTION"),
            *("Apache-2.0 AND AGPL-3.0-only", "BSD-3-Clause AND CC-BY-NC-4.0"),
            *("(MIT OR Apache-2.0) AND AGPL-3.0-only", "", "UNKNOWN", "MIT AND"),
        ):
            self.assertIsNotNone(problem("pkg", [licence]), licence)

    def test_allows_common_licences(self) -> None:
        for licence in (
            *("MIT", "MIT License", "Apache-2.0 OR BSD-2-Clause", "MPL-2.0", "ISC", "PSF-2.0"),
            *("LGPL-3.0-or-later", "CC-BY-4.0", "MIT OR AGPL-3.0", "(MIT AND Zlib)"),
            *("Apache Software License", "Apache-2.0 WITH LLVM-exception"),
        ):
            self.assertIsNone(problem("pkg", [licence]), licence)

    def test_one_blocked_field_is_enough(self) -> None:
        text = "Provided AS IS, EXPRESS OR IMPLIED, BY THE AUTHORS OR COPYRIGHT HOLDERS"
        agpl = "GNU Affero General Public License v3"
        self.assertIsNotNone(problem("pkg", [text, agpl]))
        self.assertIsNotNone(problem("pkg", ["MIT", agpl]))
        self.assertIsNone(problem("pkg", [text, "MIT License"]))

    def test_reads_the_pnpm_report(self) -> None:
        report = {"MIT": [{"name": "a"}, {"name": "b"}]}
        self.assertEqual(web_packages(report), [("a", ["MIT"]), ("b", ["MIT"])])


if __name__ == "__main__":
    unittest.main()
