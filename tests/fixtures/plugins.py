"""CLI plugin discovery fixtures."""

import importlib.metadata
import sys

import pytest

from chemsmart.cli import plugins
from chemsmart.utils.mixins import RegistryMixin


@pytest.fixture(autouse=True)
def clear_cache():
    plugins.discover.cache_clear()
    yield
    plugins.discover.cache_clear()


@pytest.fixture
def shared_plugin(tmp_path, monkeypatch):
    """Real modules exercise Python's package cache and shared class identity."""
    name = "fixture_shared_plugin"
    package = tmp_path / name
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "shared.py").write_text(
        "from chemsmart.utils.mixins import RegistryMixin\n"
        "class Shared(RegistryMixin):\n"
        "    pass\n"
    )
    (package / "good.py").write_text(
        "from . import shared\n"
        "import click\n"
        "good = click.Command('good')\n"
        "good.chemsmart_classes = (shared.Shared,)\n"
    )
    before = list(RegistryMixin._REGISTRY)
    monkeypatch.syspath_prepend(str(tmp_path))

    def discover(names, strict=False):
        entries = importlib.metadata.EntryPoints(
            importlib.metadata.EntryPoint(
                name=entry,
                value=f"{name}.{entry}:{entry}",
                group=plugins.JOB_COMMANDS,
            )
            for entry in names
        )
        monkeypatch.setattr(
            plugins.importlib.metadata, "entry_points", lambda: entries
        )
        plugins.discover.cache_clear()
        return plugins.discover(plugins.JOB_COMMANDS, strict=strict)

    yield name, package, discover
    RegistryMixin._REGISTRY[:] = before
    for module in list(sys.modules):
        if module == name or module.startswith(name + "."):
            sys.modules.pop(module)
