"""Generic plugin bootstrapping and installer discovery."""

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import click
from click.testing import CliRunner

from chemsmart.cli.install import install


class TestInstall(unittest.TestCase):
    @patch("chemsmart.cli.install.entry_points", return_value=[])
    def test_bootstrap(self, entries):
        with patch("chemsmart.cli.install.subprocess.run") as run:
            result = CliRunner().invoke(install, ["ml"])
        self.assertEqual(result.exit_code, 0, result.output)
        run.assert_called_once_with(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "git+https://github.com/TIntt0/chemsmart-ml.git",
            ],
            check=True,
        )

    def test_plugin_command(self):
        @click.command(name="example")
        def custom():
            click.echo("plugin-owned help and behavior")

        entry = SimpleNamespace(name="example", load=lambda: custom)
        with patch("chemsmart.cli.install.entry_points", return_value=[entry]):
            result = CliRunner().invoke(install, ["example"])
            help_result = CliRunner().invoke(install, ["--help"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("plugin-owned", result.output)
        self.assertIn("example", help_result.output)

    @patch("chemsmart.cli.install.entry_points", return_value=[])
    def test_uninstalled_plugin_is_listed_without_installing(self, entries):
        with patch("chemsmart.cli.install.subprocess.run") as run:
            result = CliRunner().invoke(install, ["--help"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("ml", result.output)
        self.assertIn("Molecular energy", result.output)
        run.assert_not_called()

    @patch("chemsmart.cli.install.entry_points", return_value=[])
    def test_unknown_plugin_is_rejected(self, entries):
        with patch("chemsmart.cli.install.subprocess.run") as run:
            result = CliRunner().invoke(install, ["unknown"])
        self.assertNotEqual(result.exit_code, 0)
        run.assert_not_called()

    def test_broken_installed_ml_can_be_upgraded(self):
        entry = SimpleNamespace(
            name="ml", load=Mock(side_effect=ImportError("missing dependency"))
        )
        with patch("chemsmart.cli.install.entry_points", return_value=[entry]):
            with patch("chemsmart.cli.install.subprocess.run") as run:
                result = CliRunner().invoke(install, ["ml", "--upgrade"])
        self.assertEqual(result.exit_code, 0, result.output)
        entry.load.assert_called_once()
        self.assertIn("--upgrade", run.call_args.args[0])

    def test_invalid_installer_is_rejected(self):
        for command in (object(), click.Command("wrong")):
            entry = SimpleNamespace(name="example", load=lambda: command)
            with patch(
                "chemsmart.cli.install.entry_points", return_value=[entry]
            ):
                result = CliRunner().invoke(install, ["example"])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("Cannot load example installer", result.output)

    def test_installed_ml_keeps_model_options(self):
        callback = Mock()
        command = click.Command(
            "ml",
            callback=callback,
            params=[click.Option(["--model", "-m"])],
        )
        entry = SimpleNamespace(name="ml", load=lambda: command)
        with patch("chemsmart.cli.install.entry_points", return_value=[entry]):
            with patch("chemsmart.cli.install.subprocess.run") as run:
                result = CliRunner().invoke(install, ["ml", "-m", "mace"])
        self.assertEqual(result.exit_code, 0, result.output)
        callback.assert_called_once_with(model="mace")
        run.assert_not_called()
