"""Round-trip mixed Click types through generated job arguments."""

import unittest
from datetime import datetime
from pathlib import Path

import click

from chemsmart.utils.cli import CtxObjArguments


class TestTupleReplay(unittest.TestCase):
    def test_mixed_tuple_defaults_and_repeated_options(self):
        for parameter in (
            click.Option(["--pair"], type=(click.DateTime(["%Y-%m-%d"]), int)),
            click.Argument(["pair"], type=(click.DateTime(["%Y-%m-%d"]), int)),
            click.Option(
                ["--pair"],
                multiple=True,
                type=(click.DateTime(["%Y-%m-%d"]), int),
            ),
        ):
            with self.subTest(parameter=parameter):
                value = (datetime(2026, 1, 1), 2)
                if parameter.multiple:
                    value = (value, value)
                record = {
                    "name": "example",
                    "parameters": [parameter],
                    "raw_values": {"pair": value},
                }
                arguments = CtxObjArguments([])._reconstruct_plugin_command(
                    record
                )
                command = click.Command("example", params=[parameter])
                with command.make_context("example", arguments[1:]) as ctx:
                    self.assertEqual(ctx.params["pair"], value)

    def test_tuple_path_is_absolute(self):
        parameter = click.Option(
            ["--pair"], type=(click.Path(resolve_path=True), int)
        )
        record = {
            "name": "example",
            "parameters": [parameter],
            "raw_values": {"pair": ("input.xyz", 2)},
        }
        arguments = CtxObjArguments([])._reconstruct_plugin_command(record)
        self.assertEqual(arguments[2], str(Path("input.xyz").resolve()))
        command = click.Command("example", params=[parameter])
        with command.make_context("example", arguments[1:]) as ctx:
            self.assertEqual(ctx.params["pair"], (arguments[2], 2))
