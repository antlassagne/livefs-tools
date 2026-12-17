import contextlib
import importlib.machinery
import importlib.util
import io
import subprocess
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "livefs-tool"
LOADER = importlib.machinery.SourceFileLoader("livefs_tool", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
livefs_tool = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(livefs_tool)


class LivefsToolTests(unittest.TestCase):
    def setUp(self):
        self.run = mock.patch.object(livefs_tool.subprocess, "run").start()
        self.login = mock.patch.object(livefs_tool.Launchpad, "login_with").start()
        self.addCleanup(mock.patch.stopall)

        self.lp = self.login.return_value
        self.distro = self.lp.distributions.__getitem__.return_value
        self.series = self.distro.getSeries.return_value
        self.distro_arch_series = self.series.getDistroArchSeries.return_value
        self.livefs = self.lp.livefses.getByName.return_value
        self.livefs.requestBuild.return_value.web_link = (
            "https://launchpad.net/build/123"
        )
        self.base_args = [
            "--livefs=~testuser/+livefs/ubuntu/resolute/test",
        ]

    def call_main(self, extra_args=None):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result = livefs_tool.main(self.base_args + (extra_args or []))
        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "https://launchpad.net/build/123\n")

    def test_requests_build_without_creating_livefs_by_default(self):
        self.call_main()

        self.run.assert_not_called()
        self.login.assert_called_once_with(
            "sru-scanner", "production", version="devel"
        )
        self.lp.distributions.__getitem__.assert_called_once_with("ubuntu")
        self.distro.getSeries.assert_called_once_with(name_or_version="resolute")
        self.series.getDistroArchSeries.assert_called_once_with(archtag="amd64")
        self.lp.livefses.getByName.assert_called_once_with(
            distro_series=self.series,
            owner=self.lp.people.__getitem__.return_value,
            name="test",
        )
        self.livefs.requestBuild.assert_called_once_with(
            archive=self.distro.main_archive,
            distro_arch_series=self.distro_arch_series,
            pocket="Release",
            metadata_override={},
        )

    def test_creates_livefs_and_uses_build_options(self):
        self.call_main(
            [
                "--create-livefs",
                "--ppa=~testuser/ubuntu/livecd",
                "--arch=arm64",
                "--pocket=proposed",
                "--project=ubuntu:desktop",
                "--metadata=subarch=nvidia",
                '--metadata=extra_ppas=["owner/archive"]',
            ]
        )

        self.run.assert_called_once_with(
            [
                "lp-shell",
                "production",
                "devel",
                "-c",
                livefs_tool.CREATE_LIVEFS_COMMAND,
                "https://api.launchpad.net/devel/~testuser",
                "test",
                "/ubuntu/resolute",
            ],
            check=True,
        )
        self.lp.archives.getByReference.assert_called_once_with(
            reference="~testuser/ubuntu/livecd"
        )
        self.series.getDistroArchSeries.assert_called_once_with(archtag="arm64")
        self.livefs.requestBuild.assert_called_once_with(
            archive=self.lp.archives.getByReference.return_value,
            distro_arch_series=self.distro_arch_series,
            pocket="Proposed",
            metadata_override={
                "project": "ubuntu",
                "subproject": "desktop",
                "subarch": "nvidia",
                "extra_ppas": ["owner/archive"],
            },
        )

    def test_does_not_log_in_or_build_if_creation_fails(self):
        self.run.side_effect = subprocess.CalledProcessError(1, "lp-shell")

        with self.assertRaises(subprocess.CalledProcessError):
            livefs_tool.main(self.base_args + ["--create-livefs"])

        self.login.assert_not_called()
        self.livefs.requestBuild.assert_not_called()

    def test_rejects_an_invalid_livefs_path(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            livefs_tool.main(["--livefs=not-a-livefs-path"])

        self.assertEqual(error.exception.code, 2)
        self.assertIn("--livefs must be in the form", stderr.getvalue())
        self.login.assert_not_called()

    def test_requires_livefs_path(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            livefs_tool.main([])

        self.assertEqual(error.exception.code, 2)
        self.assertIn("--livefs is required", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
