# PCB Design Toolkit

> **This is an AI-run project.**
> It is an experiment to see what Claude (Anthropic's AI model) can do on a real
> hardware-tooling project. The design decisions, code, templates and documentation
> in this repository are written by Claude. A human (Weymen Koo) sets the goals,
> reviews the results and does the final polish on boards, but does not write the
> tooling by hand.
>
> Treat everything here as experimental. Nothing in this repository has been
> validated for production use. Check any output (schematics, layouts, fabrication
> files) yourself before you build or order anything from it.

## What this is meant to become

A personal KiCad 10 toolkit that turns repeatable PCB work into templates and scripts:

- a KiCad project template (design rules, net classes, stackups, title block, colour code)
- a library of reusable circuit blocks, each with a schematic sheet and a hand-routed layout
- a command-line tool to generate a project from a short spec, place the blocks, route between them and run the checks
- skills and rules that an AI model (Claude, or a small local model running offline) follows to drive the tool

The idea: scripts and solvers do the repeatable work, the AI only makes choices from
fixed menus, and the human does the critical routing and makes it look good.

## Status

No general tooling yet. The pilot project and the scripts written for it are in
[`pilots/multiprotocol_debugger/`](pilots/multiprotocol_debugger/): an isolated SWD/JTAG/UART +
dual CAN FD debug tool. Schematic is done; layout is about 85% routed and not fab-ready.

Agents: start with [`CLAUDE.md`](CLAUDE.md). The lessons that should shape the toolkit are in
[`pilots/multiprotocol_debugger/docs/05_toolkit_lessons.md`](pilots/multiprotocol_debugger/docs/05_toolkit_lessons.md).

## How to read the commit history

Commits made by Claude carry a `Co-Authored-By: Claude` line. Commits without it
were made by a human.
