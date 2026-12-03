# Plugins in this project

LocalHarness never loads plugin code from a project folder — it does not look for plugins in this
folder, or anywhere else in this project. Plugins come from your machine: an installed package that
declares a `localharness.plugins` entry point, or a folder `plugins/<name>/` in your machine-level
config directory (`~/.localharness/` by default).

What a project CAN do is switch a plugin that ships with LocalHarness on or off for itself:

    localharness plugins enable <name> --workspace
    localharness plugins disable <name> --workspace

A plugin you brought yourself is turned on only in your machine-level settings
(`localharness plugins enable <name>`, without `--workspace`).

To write a plugin, copy the example plugin: `examples/plugin-template/` in the LocalHarness
repository (https://github.com/ahwurm/localharness/tree/main/examples/plugin-template).
