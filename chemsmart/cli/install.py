"""Generic plugin installation and entry-point command discovery."""

import subprocess
import sys
from importlib.metadata import entry_points

import click

# Public plugin catalogue. Model-specific options belong to each plugin.
AVAILABLE_PLUGINS = {
    "ml": {
        "requirement": "git+https://github.com/TIntt0/chemsmart-ml.git",
        "description": "Molecular energy models and descriptors",
    },
}


def bootstrap_command(name):
    """Install a plugin before its own installation command is available."""

    @click.command(name=name)
    @click.option(
        "--source",
        type=click.Path(exists=True, file_okay=False, resolve_path=True),
    )
    @click.option("--upgrade", is_flag=True)
    def bootstrap(source, upgrade):
        requirement = source or AVAILABLE_PLUGINS[name]["requirement"]
        command = [sys.executable, "-m", "pip", "install"]
        if upgrade:
            command.append("--upgrade")
        command.append(requirement)
        try:
            subprocess.run(command, check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise click.ClickException(
                "Plugin installation failed; see pip output."
            ) from exc
        click.echo(f"Installed {name}. Use --upgrade to update this plugin.")

    bootstrap.help = (
        AVAILABLE_PLUGINS[name]["description"]
        + ". Install from "
        + AVAILABLE_PLUGINS[name]["requirement"]
        + ". "
        "Use --upgrade to update or --source DIRECTORY for local source."
    )
    return bootstrap


class PluginInstallGroup(click.Group):
    """Load installation commands supplied by installed plugins."""

    def list_commands(self, ctx):
        discovered = entry_points(group="chemsmart.install_commands")
        return sorted(
            set(super().list_commands(ctx))
            | set(AVAILABLE_PLUGINS)
            | {ep.name for ep in discovered}
        )

    def get_command(self, ctx, name):
        command = super().get_command(ctx, name)
        if command is not None:
            return command
        matches = [
            ep
            for ep in entry_points(group="chemsmart.install_commands")
            if ep.name == name
        ]
        if len(matches) > 1:
            raise click.ClickException(
                f"Multiple install commands registered for {name}"
            )
        if matches:
            try:
                command = matches[0].load()
                if not isinstance(command, click.Command):
                    raise TypeError("installer must be a Click Command")
                if command.name != name:
                    raise ValueError(
                        "installer command name must match entry point"
                    )
                return command
            except Exception as exc:
                if name in AVAILABLE_PLUGINS:
                    click.echo(
                        f"Cannot load {name} installer: {exc}. "
                        "Using host installer for package repair.",
                        err=True,
                    )
                    return bootstrap_command(name)
                raise click.ClickException(
                    f"Cannot load {name} installer: {exc}"
                ) from exc
        if name not in AVAILABLE_PLUGINS:
            return None
        return bootstrap_command(name)


@click.group(cls=PluginInstallGroup)
def install():
    """Install plugins: chemsmart install PLUGIN [OPTIONS].

    Available plugins are listed even before installation. Select a plugin
    to install from its registered source, e.g. chemsmart install ml.
    Installed plugins supply their own options and help.
    If a catalogue plugin cannot load, the host installer supports repair.
    """
