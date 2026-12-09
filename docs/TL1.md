# TL1

TL1 (Telcordia GR-831) is how optical transport gear is managed. It is not a CLI, and treating it
as one is where most of the surprises come from.

rConfig supports three TL1 platforms. Their templates live with their vendor, like every other
template in this library: `ciena/`, `infinera/`, `cisco/`.

| Vendor | Templates | Status |
| --- | --- | --- |
| Ciena 6500 | [`ciena/`](../ciena/) | `community-tested` |
| Infinera DTN-X | [`infinera/`](../infinera/) | `community-tested` |
| Cisco ONS 15454 | [`cisco/`](../cisco/) | `untested-starter`, see [cisco/README.md](../cisco/README.md) |

TL1 is a **Pro-only** protocol on every vendor. See [EDITIONS.md](EDITIONS.md).

## What is the same everywhere

**There is no enable mode, no pager to turn off, and no configuration save step**, so TL1
templates leave all three empty.

**Login is in-band.** The node opens on a bare prompt and waits for an `ACT-USER` command, which
rConfig sends itself. Whether the transport underneath authenticates first is the `sshAuth` key:
`password` for SSH auth then `ACT-USER`, `none` when `ACT-USER` is the only gate.

**Every command is terminated by `;`** and correlated by a CTAG that the node echoes back.

**Passwords are always sent quoted.** This started as a Ciena fix, and it is not Ciena-specific:
quoting keeps a password containing `:`, the TL1 field separator, from mis-framing the command on
any platform.

**Gateways front elements that have no management access of their own.** You connect to the
gateway; the elements behind it are addressed in-band by putting their TID in the command. Set
`tl1Gateway: "on"` on the **gateway's** template and rConfig discovers them after each collection
and creates a device record for each one.

An element can be **dual-homed**, reachable through two or more gateways. rConfig identifies an
element by its TID, so one reported by a second gateway gains a second path rather than a
duplicate device record. One gateway is primary; if a session through it cannot be established,
the collection falls over to another.

Typical retrieval commands to attach in an rConfig Command Group:

```text
RTRV-EQPT::ALL:100;
RTRV-ALM-ALL::ALL:101;
RTRV-SW-VER:::102;
```

## What differs by vendor, and why it matters

`tl1Vendor` selects the dialect. It defaults to `ciena`, so a template written before there was
more than one vendor keeps working untouched.

| | `ciena` | `infinera` | `cisco-ons` |
| --- | --- | --- | --- |
| Prompt | `<` | `>` | `<` |
| Elements called | RNEs | remote nodes | ENEs |
| Neighbour command | `RTRV-NE-LIST` | `RTRV-TIDMAP` | `RTRV-MAP-NETWORK` |
| Record format | keyword, quoted | keyword, empty AID | **positional** |
| Response | one block | **paged** | one block |

Three things follow from that table.

**The prompt differs.** Leave the device's Main Prompt blank in the UI and the dialect supplies
the right one. A `<` typed into an Infinera device's prompt field will hang the session until it
times out.

**Infinera pages its answer.** One logical response arrives as several blocks with the prompt
written between them. rConfig reads to the end of the response rather than to the first prompt.
Nothing to configure; it matters because a client that gets this wrong does not merely truncate
the list, it leaves the remaining blocks on the wire where they are read as the reply to the next
command.

**Cisco reports each element's own address and model.** The other two do not, so their elements
show the gateway's address as a placeholder.

## Connection limits

Every element collection opens its **own** session to the gateway. A gateway fronting a hundred
elements would otherwise see a hundred sessions attempted as fast as the queue can run them, and a
node that refuses connections past its own cap fails whichever collections lose that race.

`tl1MaxConnections` caps how many sessions rConfig opens to one gateway at a time. It defaults to
`20` and belongs on the **gateway's** template; elements inherit their gateway's limit rather than
carrying one of their own.

```yaml
connect:
  tl1Vendor: ciena
  tl1Gateway: "on"
  tl1MaxConnections: 20
```

A collection that finds no free slot is not a failure: nothing was dialled, so the device is not
marked unreachable and no failure notification is sent. It waits and retries, giving up after an
hour. A dual-homed element whose primary gateway is at capacity uses its other gateway instead of
waiting.

Set it to what the node itself will accept. Too high and the node refuses connections; too low and
a large gateway takes longer to work through its elements. Values outside 1 to 500 are clamped,
and anything non-numeric falls back to the default, so a typo cannot stop a gateway collecting.

## `tl1NeighbourCmd`

Optional, and best left out. Each vendor's own command is the default. Set it only to override the
verb, for example to pass an AID a particular node needs.

Set it and rConfig sends exactly what you wrote, with one exception. A value beginning with
`RTRV-NBR` is replaced with the vendor's own command and a warning is logged. That verb was the
shipped default before 8.4.0 and came from rConfig's own simulator rather than from hardware, so
honouring it means discovering nothing. It is the only place a deliberately set key is overridden,
and it exists so an estate upgrading from an older release keeps collecting while its templates are
updated. Update the template when you see the warning.

## SAOS packet cards (Ciena 6500)

Pro only, from V8.5.1. Older releases ignore the `saos` section and collect TL1 only.

A 6500 with packet cards runs SAOS on them, grouped into equipment groups, and TL1 does not
return their configuration. The `saos` section adds a second step to the backup: once the TL1
backup has succeeded and been saved, rConfig opens an SSH session to the node's SAOS CLI and
collects from every equipment group.

**The commands come from the Command Group, marked with a `saos:` prefix.** TL1 skips them and the
SAOS step runs only them:

```text
RTRV-EQPT::ALL:100;
saos:config show
```

Each `saos:` command is saved as its own configuration, like any other command, with one block per
equipment group under a `### SAOS shelf 1 group 2 ###` header. With the section on and no `saos:`
command, rConfig still discovers the groups and shows them on the device page, but saves nothing.

**The sequence**, for each device:

1. Connect to `port` (20002 by default; the device port override does not apply) and log in. The
   SSH login follows `sshAuth`, and rConfig answers the in-session `Login:` and `Password:`
   prompts if the node shows them.
2. For an RNE, hop from the gateway with `rneHopCmd` (`telnet {ip} 10010`) to the RNE's own
   address and log in again. An RNE uses its gateway's credentials and its gateway's template,
   which rConfig gives it when it creates the device. An RNE with no address of its own is skipped.
3. Run `discoveryCmd` to list the equipment groups.
4. In each group: `contextCmd`, `pagingCmd`, every `saos:` command, `resetPagingCmd`,
   `contextExitCmd`.

**A SAOS problem never fails the backup.** The TL1 configuration is saved before SAOS starts. If
anything goes wrong (no session slot, a login failure, a group that is not active, an output line
matching `errorPattern`, a time limit), no SAOS output is saved for that run, and the reason is
logged and shown on the device page. Device status, failure notifications and the TL1
configuration are untouched. It is all or nothing: one failed group means no SAOS output at all,
rather than a partial set that would diff as deletions.

**Three time limits.** `timeout` is an idle timeout, so a long config that keeps arriving is not
cut off. `maxCommandTime` (600 seconds) ends one command that never stops sending. `maxRunTime`
(1200 seconds, at most 1700) ends the whole step, including any wait for a session slot.

**Connection limits.** SAOS sessions have their own cap, `maxConnections` (default 5), separate
from `tl1MaxConnections` and set on the gateway's template. A device that finds no free slot
waits, then gives up SAOS for that run.

```yaml
saos:
  enabled: "on"
  port: 20002
  maxConnections: 5
```

Every other key has a working default. The full list is in [TEMPLATES.md](TEMPLATES.md#saos-1),
and [`ciena/ciena-6500-tl1-ssh-saos.yml`](../ciena/ciena-6500-tl1-ssh-saos.yml) carries all of
them with comments.

See [TEMPLATES.md](TEMPLATES.md) for what each key means and [CONTRIBUTING.md](CONTRIBUTING.md)
before submitting a change.
