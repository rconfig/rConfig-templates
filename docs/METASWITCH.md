# Metaswitch

Metaswitch Perimeta SBC, CFS and MVS log in to a numbered menu called the Craft menu, not to a
command line. Perimeta also has a tree CLI, entered from that menu. Neither behaves like a
show-command CLI, so rConfig talks to them with their own protocol, `metaswitch`.

| Device | Template | Status |
| --- | --- | --- |
| Perimeta SBC | [`metaswitch/metaswitch-perimeta-craft-ssh.yml`](../metaswitch/metaswitch-perimeta-craft-ssh.yml) | `untested-starter` |
| CFS and MVS | [`metaswitch/metaswitch-craft-ssh.yml`](../metaswitch/metaswitch-craft-ssh.yml) | `untested-starter` |

`metaswitch` is a **Pro-only** protocol, from rConfig Pro V8.5.1. See [EDITIONS.md](EDITIONS.md).

## The Craft menu and the tree CLI

**The Craft menu is a tree of numbered options.** Each screen has a header showing where you
are, such as `[Main->Admin->System config] [=2 8]`, then one option per line: a number, a label,
and a `>` after the label when it opens a submenu. An option with no `>` is an action. Choosing
an action shows a confirm screen (`1 *OK`, `2 Cancel`, sometimes `3 Modify`), then the result,
then `Press ENTER to get list of commands:`. `0` goes back one level, or logs off at Main.

**Option numbers differ between devices. Labels do not.** So commands name labels, and rConfig
reads each screen to find the number for that label on that device. You never type a number.

**The tree CLI is Perimeta only.** It opens from the Main menu's `CLI` action. Its prompt is
`HOST#` at the top and `HOST(node)#` inside the configuration tree, where `show config here`
prints the node you are in.

**Both sit next to actions that change the device.** The Admin menu holds Reboot, Power-off and
Protection Switch beside the read-only options, and the CLI tree is walked in configuration mode.
rConfig only ever reads from these devices, and the protocol is built around that. See
[The read-only safety rules](#the-read-only-safety-rules).

## Commands

Every command for a Metaswitch device starts with one of two prefixes. A command with no prefix
is refused. Put Metaswitch commands in their own Command Group.

| Prefix | What it does |
| --- | --- |
| `metaswitch:menu:` | Walks the Craft menu by label, separated by `>`, and runs the last label, which must be an action |
| `metaswitch:cli:` | Runs a `show` command in the Perimeta tree CLI. A node path before a `\|` is entered first |

```text
metaswitch:menu: Admin > System config > Time > List NTP
metaswitch:cli: show version
metaswitch:cli: sbc > diagnostics > snmp | show config here
metaswitch:cli: sbc > signaling > sip timer | show config here defaults-included
```

The prefixes ignore case and leading spaces. Labels and nodes are trimmed, and runs of spaces
inside them count as one. The CLI command is split on the first `|` only.

**Labels must match exactly**, apart from case and spacing. `Time` does not match `Timezone`, and
there is no partial or fuzzy matching. Copy labels from the device's own screens.

The CFS and MVS template has no `cli` section, so a `metaswitch:cli:` command on those devices
fails with "this template has no CLI".

## How a run goes

All of a device's commands run in **one SSH session**, menu commands first, then CLI commands.

Before any session opens, rConfig checks every command against the rules below. A command that
fails a check is recorded as failed and never sent. If no command passes, no session opens.

Then rConfig logs in with the device's username and password, and the first screen must be the
Main menu. If it is not, the run stops there as a connection failure.

### A menu command

For `metaswitch:menu: Admin > System config > Time > List NTP`:

1. At Main, find the one option labelled `Admin`. It must be a submenu. Send its number.
2. The next screen must be the menu `Main->Admin`, reached by that number. Repeat for
   `System config` and `Time`.
3. At `Time`, find `List NTP`. It must be an action, must not be blocked and must match the
   allow-list. Send its number.
4. The next screen must be a confirm screen titled `List NTP` (or `List NTP - ...`). Send the
   number of its one `OK` option.
5. The next screen must be a result screen. Its body is the output.
6. Send Enter. The next screen must be a menu.
7. Send the back key, one level at a time, until rConfig is at Main again.
8. If the body has a `Result:` line that does not say success, the command fails with that line
   as the reason. Otherwise the body is saved, `Result:` line included.

A command that fails in a way rConfig can recover from (a label not found, a label on more than
one option, a submenu where an action was expected, a different menu than expected) walks back
to Main and the next command runs.

### A CLI command

When at least one `metaswitch:cli:` command passed the checks, rConfig enters the CLI once:

1. At Main, find the one `CLI` option, send its number, and choose `OK` on the confirm screen.
2. The next screen must be the top-level prompt, `HOST#`. rConfig remembers the host name.
3. Send `paging-options disable`. It must return to the prompt with no output.

For `metaswitch:cli: sbc > diagnostics > snmp | show config here`:

1. Send `configuration`. The prompt must show a node.
2. Send `sbc`, `diagnostics` and `snmp`, one at a time. Each must return to a prompt with no
   output at all. Any output means the node was refused, and the command fails.
3. Send `show config location`. Its output must list `sbc`, `diagnostics`, `snmp`, one per line,
   in that order. If it does not, the command is never sent and the command fails, showing both
   paths. The check is needed because the prompt shows only the last node, and not always as
   typed: `sip timer` shows as `sip-timers`.
4. Send `show config here`. The prompt node must not change. The output, without the echo of the
   command, is saved with its indentation.
5. Send `end`. The prompt must be back at `HOST#`.

A command with no path, such as `metaswitch:cli: show version`, is sent at the top-level prompt
and its output saved.

After the last CLI command, rConfig sends `exit`, which must land on a Craft menu, and walks back
to Main. Then it logs off with the back key and disconnects.

## The read-only safety rules

rConfig only reads from Metaswitch devices. These rules hold whatever the template says, except
where a rule names a template key.

**Before the session opens**, every command is checked:

- It must start with `metaswitch:menu:` or `metaswitch:cli:`.
- No label, node or command may contain a line break or other control character.
- **Menu:** no label anywhere in the path may be a blocked label. The built-in list is `Reboot`,
  `Power-off`, `Protection Switch`, `Restart Component`, `Start/stop`, `Software`,
  `Commissioning`, `Partnering` and `Hardware Upgrade`. `craft.blockedLabels` adds to it; it
  cannot remove the built-in entries.
- **Menu:** the last label must match `craft.allowedActionPattern`, by default labels starting
  with `List`, `Query`, `Show`, `Status`, `Display` or `View`. Widening it is your responsibility.
- **CLI:** the template must have a `cli` section with `enabled` on.
- **CLI:** the command must match `cli.allowedCommandPattern`, by default `show` commands only,
  and must not contain `;`.
- **CLI:** `show config` with no node path is refused unless `cli.allowTopLevelShowConfig` is on.
  It is off by default because a full config dump can load the device.
- **CLI:** every node must match `cli.nodePattern`, by default letters, digits, spaces, `.`, `_`
  and `-`. A node whose first word is `no` is always refused.

**During the session:**

- Nothing is sent until the screen on show has been identified.
- A label must match exactly one option on the screen. The blocked list and the allow-list are
  checked again against the label as the device prints it.
- On a confirm screen, rConfig chooses `OK` (`craft.confirmLabel`) by its number and nothing
  else. It never chooses `Modify`, and never relies on Enter picking the default.
- A bare Enter is sent only on a result screen.
- Inside the CLI, rConfig sends only `paging-options disable`, `configuration`, a checked node, `show
  config location`, a checked command, `end` and `exit` (each as set in `cli`).
- The `show config location` check must pass before a command runs at a node path.
- **An unknown screen or a timeout closes the session at once, with nothing more sent**: no back
  key, no Enter, no logout. A question from the device, such as a prompt for a value or to commit
  changes, is an unknown screen and is never answered. Every command not yet run fails with
  "session closed".

## Failure behaviour

**One command failing never fails the others.** Each command is saved as its own config, and a
failed command is recorded as a failed config with its reason.

| Outcome | Device status |
| --- | --- |
| At least one command saved | Successful backup, as for any device. The failed commands appear as failed configs |
| No command saved | Failed, with how many commands failed and the first reason |
| Login fails, or the first screen is not the Main menu | Failed, as a connection failure |

## Timing

**Each screen read takes at least one second.** After a screen looks complete, rConfig waits
`craft.settleMs` for more data, rounded up to whole seconds. A menu command walks several
screens and a CLI path command takes about seven, so size `craft.maxRunTime` (default 1200
seconds for the whole session) to fit your command list.

`craft.timeout` is how long a read waits with no data at all, and `craft.maxCommandTime` caps one
read even while data keeps arriving.

## File names and diff exclusions

**Set `alternate_filename` on every Metaswitch command.** Without it, the file name is the
command text with everything but letters, digits and hyphens removed, so
`metaswitch:menu: Admin > System config > Time > List NTP` is saved as
`metaswitchmenuAdminSystemconfigTimeListNTP`. Names such as `ntp-servers`, `version`,
`sbc-snmp` and `sbc-sip-timers` are easier to find.

**Diff exclusion blocks are keyed on the full command text**, prefix included, exactly as stored.
The rule line below is a placeholder; replace it with a regex for the line that changes:

```text
// Description: Perimeta NTP list
#[metaswitch:menu: Admin > System config > Time > List NTP]
/^Your changing line.*$/m
```

Exclusions only change what the comparison shows. To keep a changing line out of the stored
config itself, use `craft.stripLinePatterns`.

## Debugging

Run one device by hand with debug output:

```text
php artisan rconfig:download-device {id} -d
```

The output is the full session transcript, with the password masked. Lines rConfig sent start
with `>>>` and its notes with `###`. It ends with a summary:

```text
### summary:
### saved "metaswitch:menu: Admin > System config > Time > List NTP": 6 lines
### failed "metaswitch:cli: sbc > diagnostics > snmp | show config here": ...
### 1 saved, 1 failed
```

A `connection failed:` line appears when the session could not open or start. The failure
reasons are the same text stored on the failed config.

## Known limits

- **`cli.errorPattern` and `craft.stripLinePatterns` ship empty.** Until `errorPattern` is set,
  a `show` command the device rejects is saved as if its error text were output. A rejected node
  is still caught, because any output from a node fails the command. Until `stripLinePatterns`
  is set, a line that changes on every run, such as a timestamp in a result, shows as a change.
- **SSH only.** No telnet, and no jump host.
- **Collection runs from the rConfig server only.** Do not assign a Vector agent to a
  Metaswitch device.
- **Not yet run against real hardware.** Both templates are `untested-starter`, built and tested
  against screens typed from a real device. Real captures may change the defaults.
- **A pair answers on a shared address.** The CLI check closes the session if the prompt's host
  name changes during a run, which is what a switchover would look like.

See [TEMPLATES.md](TEMPLATES.md#craft-1) for every `craft` and `cli` key,
[ORDER-OF-OPERATIONS.md](ORDER-OF-OPERATIONS.md#metaswitch) for when each one is used, and
[CONTRIBUTING.md](CONTRIBUTING.md) before submitting a change.
