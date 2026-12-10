# Metaswitch

Covers Metaswitch Perimeta SBC, CFS and MVS, which log in to a numbered Craft menu rather than a
conventional CLI. Pro V8.5.1 and later.

| Template | Use for |
| --- | --- |
| `metaswitch-perimeta-craft-ssh.yml` | Perimeta SBC: the Craft menu and the tree CLI |
| `metaswitch-craft-ssh.yml` | CFS and MVS: the Craft menu only |

**Read [docs/METASWITCH.md](../docs/METASWITCH.md) first.** It covers the command prefixes, how
a run goes, the read-only safety rules, failure behaviour and debugging, none of which differs
between the three products. What follows is only what is particular to each.

## Perimeta has the CLI, CFS and MVS do not

Perimeta's Main menu has a `CLI` action that opens the tree CLI, so its template carries a `cli`
section and accepts both `metaswitch:menu:` and `metaswitch:cli:` commands.

CFS and MVS have no such option. Their template has no `cli` section, so a `metaswitch:cli:`
command on them fails before the session opens with "this template has no CLI".

## Option numbers differ, labels do not

The same option can have a different number on two devices: `Admin` is option 2 on one Main menu
and option 3 on another. Labels stay the same, which is why commands name labels and rConfig
looks up the number on each screen. Write labels exactly as the device shows them.

## Pairs answer on a shared address

A Perimeta pair runs as instance A and instance B, reached on one shared address. The Craft
header reports which instance is primary, and that text changes between runs. If lines like it
show up in stored output, drop them with `craft.stripLinePatterns`.

In the CLI, rConfig remembers the prompt's host name when it enters and closes the session if the
host name changes during the run, which is what a switchover would look like.

---

See [docs/TEMPLATES.md](../docs/TEMPLATES.md) for what each key means and
[docs/CONTRIBUTING.md](../docs/CONTRIBUTING.md) before submitting a change.
