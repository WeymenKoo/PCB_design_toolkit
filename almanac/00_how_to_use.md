# How this almanac works

The almanac records how Weymen Koo designs PCBs: what he asks for, what he rejects, how his own boards are
actually drawn and laid out, and what every project taught. Claude reads it before PCB work and adds to it after.

## Tags on every entry

| Tag | Meaning | Who may change it |
|---|---|---|
| `[stated YYYY-MM-DD]` | Weymen said it. Quote or close paraphrase. | Only Weymen. A newer statement supersedes it; keep both, mark the old one `superseded by` |
| `[rejected YYYY-MM-DD]` | Weymen rejected an output. Says what, and what he wanted instead. | Only Weymen. Dislikes are permanent until he reverses them |
| `[measured YYYY-MM-DD]` | A number taken from one of his own boards or sheets, with the tool that measured it | Re-measure on a new board; keep the old row |
| `[learned YYYY-MM-DD]` | Claude's lesson from a project (what failed, what worked). Not a preference | Claude, with evidence |
| `[source]` | A fact from a datasheet, standard or fab page, with the section | Anyone, with a better source |

**Stated beats measured beats learned.** When his practice (measured) differs from what he stated, record both and
apply the stated rule, unless the project's `hwkit.toml` declares otherwise. Never turn a learned lesson into a
stated preference.

## Old material

His older notes and guides were written before automation and AI. When importing or applying one: keep the
principle, the decision and the reason; drop the click-by-click procedure if a tool or Claude now does that step;
and let a newer statement win over an older one. Say in the changelog what was dropped.

## Files

| File | Holds |
|---|---|
| `01_profile.md` | Tools, fab, parts sources, how he wants to work with Claude |
| `02_likes.md` | Everything he asked for: process, schematic, layout, routing, documentation |
| `03_dislikes.md` | Everything he rejected, with the output that triggered it |
| `04_schematic_style.md` | His schematic standard in checkable form, and how his own sheets measure |
| `05_layout_and_routing.md` | His layout and routing rules, and how his own boards measure |
| `06_parts_fab_stackup.md` | Fab floors, stackups, impedance, parts he has used with LCSC numbers |
| `07_engineering_checks.md` | Failure-mode checks, sourcing rules, isolation method |
| `08_lessons.md` | What automating his work taught (Claude's lessons) |
| `09_projects.md` | One entry per board: what it was, what it taught, where the files are |
| `10_library.md` | His books and standards, and which stage each one serves |
| `CHANGELOG.md` (repo root) | One line per update |

## His notes inside the skills

His EE logbook notes (concepts, procedures, parts, FoC design notes) and his "How To Altium" guide are stored inside
the skills that use them, under `skills/<skill>/references/`. The almanac holds the rules distilled from them; the
notes hold the reasoning and worked examples.
