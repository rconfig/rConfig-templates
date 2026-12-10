# rConfig connection template legend

Complete reference for every key rConfig reads from a connection template.

A connection template describes **how rConfig talks to a device**: which protocol, which port,
which prompts to expect, how to get into enable mode, how to turn paging off, how to close the
session. That is all it describes.

A connection template does **not** hold the commands whose output you want to capture. Retrieval
commands attach to devices in rConfig through Command Groups, not through the template. If you
are looking for where `show running-config` lives, it is a Command Group, not this file.

This document covers what each key means. For when each key fires during a session, see
[ORDER-OF-OPERATIONS.md](ORDER-OF-OPERATIONS.md). For which capabilities need Pro, see
[EDITIONS.md](EDITIONS.md).

---

## Switch values: use on and off

**Write `on` and `off` for every switch key. Use `yes` where a key documents that spelling.**
Quoted or unquoted is equivalent, so pick one style and keep to it.

rConfig parses templates with `symfony/yaml` v8.1.2, which follows YAML 1.2:

```yaml
paging: on       # string "on"
paging: "on"     # string "on"     - identical to the line above
enable: yes      # string "yes"
paging: off      # string "off"
paging: no       # string "no"

enable: true     # boolean true, not the string "true"
```

`on`, `off`, `yes` and `no` are read as **strings** whether or not you quote them. `true`, `false`,
`null` and `~` are read as their YAML types.

How tolerant rConfig is of other spellings depends on the edition and version:

- **Core 8.2.16 and later** normalise every switch key to `on` or `off` when the template is
  loaded, accepting `on`, `yes`, `true`, `y`, `1`, `enable`, `enabled` (and their opposites) in any
  case, and YAML booleans.
- **Pro V8.3.2 and later** accept `on`, `yes`, `true` and `1` for some keys (`enable`,
  `kexOverride`, `syncToPromptOnLogin`, and `paging` when enable mode is off), but still compare
  other keys against one exact string. `paging: true` on an enable template leaves paging on, and
  `AnsiHost` and `isMikrotik` only work as `yes`.
- **Pro before V8.3.2 and Core before 8.2.16** compare most keys strictly, so `paging: true` leaves
  paging on everywhere.

`on` and `off` (and `yes` for `AnsiHost` and `isMikrotik`) are the only spellings that work on
every edition and version. See [Switch comparisons by key](#switch-comparisons-by-key) for the
detail. The switch
keys are `enable`, `paging`, `hpAnyKeyStatus`, `AnsiHost`, `isMikrotik`, `sshInteractive`,
`syncToPromptOnLogin`, `hasSplashScreen`, `hasSplashScreenEnterKey` and `enableUsername`.

---

## What "mandatory" means here

rConfig does not validate templates against a schema. It parses the YAML and then reads keys out
of the resulting array. How a key is read determines what happens when it is missing.

| Read style | Missing key behaviour | Shown in tables as |
| --- | --- | --- |
| Unguarded array access | Raises `Undefined array key`, value becomes `null`, connection continues with a null | **Mandatory** |
| Null-coalesced (`?? x`) | Falls back to the stated default | **Optional**, default shown |
| Guarded by `isset()` | Falls back to `null` | **Optional**, default `null` |

"Mandatory" here describes how the key is read rather than a schema rule rConfig enforces. A
mandatory key is read without a guard, so supplying it is what keeps the template's behaviour
defined. Include every mandatory key for the protocol you are writing, and the tables below tell
you which those are.

---

## Anatomy of a template

### The header block

Every template opens with the standard header applied by `scripts/apply_headers.py`. It carries
the edition the template targets, its verification status, which rConfig versions it has been
seen working on, the filename it replaced during the 2026 restructure, and the documentation
links. The header is comments only. rConfig never reads it.

### `main`

Identity. The template's unique name and the description shown in the rConfig UI. Neither value
influences the connection in any way, but `main.name` must be unique across the whole template
library because rConfig keys templates by it. Read on SSH, telnet and TL1; not read at all for
script templates.

### `connect`

Transport. Which protocol to speak, which port to dial, how long to wait. This is also where the
Pro-only extras live: the TL1 transport and gateway settings, the script idle timeout, and the
protocol fallback settings. `connect.protocol` is the one key that decides everything else,
because it selects which manager class runs and therefore which of the remaining sections are
read at all.

### `auth`

Getting logged in. Prompt strings for username and password, whether enable mode is needed and
how to reach it, the HP "press any key" quirk, and the flag that switches SSH to private key
authentication. Note that these are **prompt patterns**, not credentials. Real usernames,
passwords and keys come from the device record or a credential set, never from the template.
Read on SSH and telnet only.

### `vt100`

Splash screens. Some devices present a menu or banner that must be dismissed before a CLI prompt
appears. This section says whether that happens, what text to read up to, and which control code
to send to get past it. Read on SSH and telnet, with one key that is SSH only.

### `config`

Session behaviour. Paging on and off, the commands to disable and restore it, the command to save
configuration, the command to end the session, plus the MikroTik and prompt-sync workarounds.
This is the section with the most protocol asymmetry: several keys are read on both protocols but
acted on by only one.

### `options`

Terminal emulation for SSH. ANSI handling and terminal sizing, used mainly by HP and MikroTik
devices whose output carries VT100 escape codes. Read on telnet too, though acted on for SSH only.

### `failure_criteria`

Script templates only, Pro only. Decides whether a script run counts as a failure, by exit code,
by error patterns in the output, or by the absence of success patterns. Optional as a whole.

### `snippet_errors`

Snippet sends over SSH, Pro V8.4.1 and later. Lists the device replies that mean a line of a
snippet was rejected, or deserves a warning. When the section has a pattern, rConfig sends the
snippet one line at a time and checks the reply to each. Without it, snippets are sent as before
and reported as not checked. Optional as a whole. Not to be confused with `failure_criteria`,
which judges script runs and has different matching rules.

### `saos`

Ciena 6500 packet cards, Pro V8.5.1 and later, `tl1` templates only. After a successful TL1
backup, rConfig opens a second session to the node's SAOS CLI and runs the Command Group's
`saos:` commands in every equipment group. Optional as a whole: without the section, or with
`enabled` off, nothing changes. See [TL1.md](TL1.md#saos-packet-cards-ciena-6500).

### `craft`

Metaswitch Perimeta, CFS and MVS, Pro V8.5.1 and later, `metaswitch` templates only. How rConfig
reads the numbered Craft menu: what a menu, confirm and result screen look like, which actions it
may choose, and how long it waits. Every key has a default. See [METASWITCH.md](METASWITCH.md).

### `cli`

The Metaswitch Perimeta tree CLI, Pro V8.5.1 and later, `metaswitch` templates only. Without the
section, `metaswitch:cli:` commands are refused. With it, rConfig enters the CLI from the Craft
menu and runs only `show` commands. See [METASWITCH.md](METASWITCH.md).

---

## `main`

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `name` | string | free text | Mandatory | ssh, telnet, tl1 | Core and Pro | Must be unique across the library. Does not affect the connection. `SSH/Connect.php:85`, `Telnet/Connect.php:74`, `TL1/Connect.php:63`; Core `SSH/Connect.php:81`, `Telnet/Connect.php:71` |
| `desc` | string | free text | Mandatory | ssh, telnet, tl1 | Core and Pro | UI description only. `SSH/Connect.php:86`, `Telnet/Connect.php:75`, `TL1/Connect.php:64`; Core `SSH/Connect.php:82`, `Telnet/Connect.php:72` |

Script templates never build a connection object, so neither key is read for `protocol: script`.
A `metaswitch` session does not read either key, but importing a template from GitHub reads both
without a guard, so the validator requires them. `TemplateGithubController.php:148-149`

---

## `connect`

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `protocol` | string | `ssh`, `telnet`, `script`, `tl1`, `metaswitch`, `ftp` | Mandatory | dispatcher | Core: `ssh`, `telnet`. Pro: all six, `metaswitch` from V8.5.1 | `metaswitch` never uses the fallback manager, in either direction. Trimmed and lowercased before dispatch from Pro V8.3.2 and Core 8.2.16, so `SSH` works there. **Earlier releases match case-sensitively**, so write it in lowercase. `ftp` has no dispatcher branch; it is handled earlier in the download path. `MainConnectionManager.php:50,56,62,68`; Core `:25,29`; `ConnectionParams.php:33`; `ProtocolFallbackConnectionManager.php:220-229` |
| `port` | int | 1 to 65535 | Mandatory on ssh, telnet, tl1. Default `22` on metaswitch | ssh, telnet, tl1, metaswitch | Core and Pro | A device port override always wins over this value. The per-protocol classes apply no range check to the override; only the fallback manager does. On `metaswitch` an out-of-range value, here or in the override, is ignored. `SSH/Connect.php:90`, `Telnet/Connect.php:79`, `TL1/Connect.php:69`, `ProtocolFallbackConnectionManager.php:75-90`, `Metaswitch/MetaswitchConnectionManager.php` |
| `timeout` | int | seconds | Mandatory on ssh, telnet, tl1. Default `30` on script and metaswitch | all | Core and Pro | Passed straight to the SSH2 constructor, and restored after prompt sync. Script uses it as a process timeout with its own default. On `metaswitch` it is the SSH connect timeout only, clamped to 5 to 300; screen reads use `craft.timeout`. `SSH/Connect.php:157`, `SSH/Login.php:91`, `Script/ScriptConnectionManager.php:33`, `Metaswitch/MetaswitchParams.php` |
| `isNonInteractiveMode` | string | truthy value | Optional, default none | ssh | Core and Pro | Switches command sending to a non-interactive exec instead of prompt-driven reads. Pro treats any truthy value as on, including the string `off`, so leave the key out to turn it off. See [noninteractive-ssh.md](noninteractive-ssh.md). Combines with `sshPrivKey` in the read-strategy order below. `SSH/Connect.php:91`, `SSH/SendCommand.php:24-50` |
| `idletimeout` | int | seconds | Optional, default `30` | script | **Pro only** | Pro V8.3.2 and later also read the camelCase `idleTimeout`; when both are present the lowercase one wins. Earlier releases read only the lowercase spelling. `Script/ScriptConnectionManager.php` |
| `idleTimeout` | int | seconds | Optional | script | **Pro only**, V8.3.2+ | Alternative spelling of `idletimeout`, read only when the lowercase key is absent. Older releases ignore it. `Script/ScriptConnectionManager.php` |
| `sshAuth` | string | tl1: `none`, or anything else for password. metaswitch: `password`, `auto` | Optional, default `password` | tl1, metaswitch | **Pro only** | `none` skips transport authentication before the TL1 `ACT-USER` login. On `metaswitch` (V8.5.1+), `auto` tries a login without a password first, then with it; any other value means `password`. `TL1/Connect.php:70`, `Transport/SshTransport.php:33`, `Metaswitch/MetaswitchSession.php` |
| `tl1Transport` | string | `telnet`, or anything else for ssh | Optional, default `ssh` | tl1 | **Pro only** | Anything that is not literally `telnet` falls back to SSH. `TL1/Connect.php:71`, `Transport/Tl1TransportFactory.php:15-20` |
| `tl1Vendor` | string | `ciena`, `infinera`, `cisco-ons` | Optional, default `ciena` | tl1 | **Pro only** | Selects the TL1 dialect: the neighbour-discovery verb, the record format it returns, the node's prompt, and whether a routed reply's header SID can be compared to the addressed TID. An unrecognised value fails the collection with a readable message rather than falling back to Ciena, because a typo collecting as the wrong vendor would parse nothing, report no elements, and flag every element behind that gateway as missing on the next run. See [TL1.md](TL1.md). `TL1/Connect.php`, `TL1/Vendor/Tl1VendorRegistry.php` |
| `tl1Gateway` | boolean or string | `true`, `on`, `1`, `yes` | Optional, default `false` | tl1 | **Pro only** | The one key that accepts both a YAML boolean and the string forms, case-insensitively. Enables neighbour discovery. `TL1/Connect.php:93-95` |
| `tl1NeighbourCmd` | string | a TL1 command | Optional, defaults to the vendor's own | tl1 | **Pro only** | Only used when `tl1Gateway` is on, and best left unset: each `tl1Vendor` supplies its own command (`RTRV-NE-LIST`, `RTRV-TIDMAP`, `RTRV-MAP-NETWORK`). Set it only to override the verb, and rConfig sends exactly what you wrote. **One exception:** a value beginning with `RTRV-NBR` is replaced with the vendor's own command and a warning is logged. `RTRV-NBR:ALL` was the shipped default before 8.4.0, and that verb came from rConfig's simulator rather than from hardware, so honouring it discovers nothing. This is the only place a deliberately set key is overridden; each vendor README says so too. `TL1/Connect.php` |
| `tl1MaxConnections` | int | clamped to 1 to 500 | Optional, default `20` | tl1 | **Pro only** | Caps how many TL1 sessions rConfig opens to this gateway at once. Every RNE behind a GNE opens its own session, so without a cap a nightly run can open as many at one node as there are queue workers, and a node that refuses connections past its own limit fails the ones that lose the race. Collections that find no free slot wait and retry rather than failing, giving up after an hour. Values outside 1 to 500 are clamped, and anything non-numeric falls back to the default, so a typo cannot stop a gateway collecting. Set it on the GNE's template; RNEs inherit the gateway's limit. `TL1/Connect.php:108`, `TL1/Tl1GatewayConnections.php`, `TL1/Tl1ConnectionManager.php:38` |
| `fallbackProtocol` | string | `ssh`, `telnet` | Optional, default none | dispatcher | **Pro only** | Undocumented before this legend. Set it to the other protocol and rConfig resolves which one the device actually answers on, caches the result, then dispatches normally. Only activates when it differs from `protocol` and both are ssh or telnet. `ProtocolFallbackConnectionManager.php:28,50-55,64` |
| `fallbackPort` | int | 1 to 65535 | Optional, defaults to 22 for ssh or 23 for telnet | dispatcher | **Pro only** | Undocumented before this legend. Port used for the fallback attempt. A device port override still wins. `ProtocolFallbackConnectionManager.php:30,70-91` |
| `probeTimeout` | int | clamped to 1 to 10 | Optional, falls back to `timeout`, then `5` | dispatcher | **Pro only** | Undocumented before this legend. Seconds to wait when testing whether a port is open. Values outside 1 to 10 are clamped. `ProtocolFallbackConnectionManager.php:190-196` |
| `kexOverride` | string | tolerant on/off (`on`, `yes`, `true`, `1` and their negatives via `TemplateValues::isEnabled()`; this repo's authoring convention and validator still require the literal `on`/`off` string) | Optional, default off (no-op) | ssh | Core and Pro, from Pro V8.3.3 and Core 8.2.19 | No-op unless `kexAlgorithms` is also a non-empty list. Older versions ignore the key without an error. Pro: `SSH/Connect.php:97,181-188`; `TemplateValues.php:23-38`. Core: `SSH/Connect.php:92,207-237` |
| `kexAlgorithms` | list of strings | KEX algorithm names accepted by phpseclib3's `SSH2::setPreferredAlgorithms()` | Optional, default none | ssh | Core and Pro, from Pro V8.3.3 and Core 8.2.19 | Applied via `setPreferredAlgorithms(['kex' => ...])` immediately after the `SSH2` object is constructed, before the handshake. No-op if empty or `kexOverride` is off. Older versions ignore the key without an error. Pro: `SSH/Connect.php:98,164-165,187`. Core: `SSH/Connect.php:93,159,213` |

---

## `auth`

Every value here is a **prompt pattern** or a switch. No credential ever lives in a template.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `username` | string | prompt pattern | Mandatory | ssh, telnet | Core and Pro | On telnet, an empty value skips the username step entirely. On ssh it is only read when `sshInteractive` is on, and from Pro V8.4.2 an empty value skips the username step there too, for devices that ask only for a password inside the session. Older Pro and Core still send the username, which the device takes as a wrong password. `SSH/Connect.php:94`, `SSH/Login.php:136-141`, `Telnet/Connect.php:81`, `Telnet/Login.php:30-33` |
| `password` | string | prompt pattern | Mandatory | ssh, telnet | Core and Pro | `SSH/Connect.php:95`, `Telnet/Connect.php:82` |
| `enable` | string | `on`, `off` | Mandatory | ssh, telnet | Core and Pro | Use `on` or `off`. Every current release also accepts `yes`, `true` and `1`; see [Switch comparisons by key](#switch-comparisons-by-key). `SSH/Login.php:46`, `Telnet/Login.php:37`; Core `SSH/Login.php:41`, `Telnet/Login.php:38` |
| `enableCmd` | string | CLI command | Mandatory | ssh, telnet | Core and Pro | Sent after reading the enable prompt. On SSH, any `~` in the value is escaped before use. `SSH/Login.php:253,281-287`, `Telnet/Login.php:68` |
| `enablePassPrmpt` | string | prompt pattern | Mandatory | ssh, telnet | Core and Pro | On SSH, any `~` is escaped before use. `SSH/Login.php:260,281-287`, `Telnet/Login.php:69` |
| `enableUsername` | string | `on` | Optional, default none | **ssh only** | Core and Pro | Pro accepts only `on`. Telnet has no equivalent branch, so a telnet device that asks for a username at enable time cannot be handled. `SSH/Login.php:255-258` |
| `enableUsernamePrmpt` | string | prompt pattern | Optional, default none | **ssh only** | Core and Pro | Only used when `enableUsername` is on. `SSH/Connect.php:99`, `SSH/Login.php:256` |
| `hpAnyKeyStatus` | string | `on` | Mandatory | ssh, telnet | Core and Pro | Pro accepts only `on`. On SSH it sends two newlines after login, and also selects a VT100 character-scrubbing read path. `SSH/Login.php:274`, `SSH/SendCommand.php:127`; Core `SSH/Login.php:193`, `SSH/SendCommand.php:88` |
| `hpAnyKeyPrmpt` | string | prompt string | Mandatory | **no runtime effect** | Core and Pro | Read on both protocols, not acted on. `SSH/Connect.php:102`, `Telnet/Connect.php:87` |
| `sshInteractive` | string | `on` or `yes` | Optional, default none | **ssh only** | Core and Pro | The only key that accepts both spellings. Forces a manual read-and-write login after the library login: read `username`, send the username, read `password`, send the password. From Pro V8.4.2 an empty `username` skips the first two steps. `SSH/Login.php:134-147,205`; Core `:109`, `:52-57` |
| `sshPrivKey` | boolean or string | any truthy value | Optional, default none | **ssh only** | Core and Pro | A flag, not key material. When truthy, rConfig loads the actual private key and passphrase from the credential set attached to the device. Telnet reads this key and ignores it. `SSH/Login.php:142-146,162-173`, `Telnet/Connect.php:89` |

---

## `vt100`

For devices that show a menu or banner before the CLI prompt.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `hasSplashScreen` | string | `on` | Optional, default none | ssh, telnet | Core and Pro | Pro accepts only `on` on SSH. See [Switch comparisons by key](#switch-comparisons-by-key). `SSH/Login.php:192`, `Telnet/Login.php:23` |
| `hasSplashScreenEnterKey` | string | `on` | Optional, default none | **ssh only** | Core and Pro | Sends a newline before reading the splash text. SSH only, so a telnet splash screen has no initial Enter step. `SSH/Login.php:196-199` |
| `splashScreenReadToText` | string | text to read up to | Optional, default none | ssh, telnet | Core and Pro | `SSH/Login.php:201`, `Telnet/Login.php:26` |
| `splashScreenSendControlCode` | string | control code to send | Optional, default none | ssh, telnet | Core and Pro | `SSH/Login.php:202`, `Telnet/Login.php:27` |

---

## `config`

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `paging` | string | `on` | Mandatory | ssh (telnet reads, does not act) | Core and Pro | Use `on` or `off`: on Pro, the enable-mode path and the teardown reset accept only `on`. **On SSH this gates whether `pagingCmd` is sent. On telnet it does not: telnet sends `pagingCmd` unconditionally.** `SSH/Login.php:241,264`, `SSHConnectionManager.php:108,118`, `Telnet/Login.php:44-45` |
| `pagingCmd` | string | CLI command | Mandatory | ssh, telnet | Core and Pro | On SSH, sent only when `paging` is on, and any `~` is escaped first. On telnet, always sent after login regardless of `paging`. `SSH/Login.php:239-247,281-287`, `Telnet/Login.php:44-45` |
| `resetPagingCmd` | string | CLI command | Mandatory | ssh, telnet | Core and Pro | **Different gates per protocol.** SSH sends it at disconnect only when `paging` is on. Telnet sends it whenever the value is non-empty, with no `paging` check. `SSHConnectionManager.php:106-112`, `SSH/SendCommand.php:164-168`, `Telnet/Quit.php:38-43` |
| `saveConfig` | string | CLI command | Mandatory | **telnet only** (ssh reads, does not act) | Core and Pro | Sent on telnet teardown when non-empty. Read into an SSH property and not sent. `Telnet/Quit.php:45-51`, `SSH/Connect.php:117` |
| `exitCmd` | string | CLI command | Mandatory | **telnet only** (ssh reads, does not act) | Core and Pro | Sent on telnet teardown when non-empty, and by the fallback probe (which deliberately skips `saveConfig`, because a probe must not write config). Read into an SSH property and not sent. `Telnet/Quit.php:53-58`, `PrimaryProtocolVerifier.php:83-95`, `SSH/Connect.php:118` |
| `isMikrotik` | string | `yes` | Optional, default none | **ssh only** | Core and Pro | Pro accepts only `yes`. Sends one Enter past the MikroTik banner at login, then blanks the device prompt for reads so output is captured with a match-anything pattern. `SSH/Login.php:97,95-128`, `SSH/SendCommand.php:43,45,67,68` |
| `linebreak` | string | `n` | Mandatory, for backward compatibility | **no runtime effect** | Core and Pro | Has never set the line ending on any version. It stays mandatory because rConfig Pro before V8.3.2 and Core before 8.2.16 read it without a fallback, so a template without it fails every job on those installs. Always set `"n"`. To change the line ending SSH commands are sent with, use `commandLinebreak`. `Telnet/Connect.php:91` |
| `commandLinebreak` | string | `r`, `n`, `rn` | Optional, default `r` | **ssh only** | Core and Pro, from Pro V8.4.0 and Core 8.2.19 | Line ending appended to every command written to the interactive shell after login: show commands, the ANSI path, `resetPagingCmd` and, on Pro, snippet lines (RouterOS snippets keep their own `\r\n`). Opt-in, so templates without it keep sending `\r`. Set `n` for devices such as Dell Force10 FTOS that ignore a bare carriage return. **Older versions ignore the key without any error** and keep sending `\r`, so a template that needs it does not work on them. **Not covered:** the login steps always send `\n` whatever this key says (username, password, `enableCmd`, the enable password and `pagingCmd`); the exec channel used by `isNonInteractiveMode` always sends `\r`; telnet always sends `\r\n`; the Vector agent always sends `\n`. Write the value in lowercase: rConfig matches it case-insensitively and falls back to `r` for anything else, but the validator accepts only `r`, `n` and `rn`. Pro: `SSH/Connect.php:116,197-206`, `SSH/Send.php:16`. Core: `SSH/Connect.php:112,245-254`, `SSH/Send.php:16` |
| `syncToPromptOnLogin` | string | `on` | Optional, default `off` | **ssh only** | **Pro only** | Undocumented before this legend. Set it when command output appears against the preceding command: it drains any prompt the login sequence left unread, so the first command waits for its own prompt. `SSH/Connect.php:113`, `SSH/Login.php:63-93` |
| `promptSyncTimeout` | int | seconds | Optional, default `2` | **ssh only** | **Pro only** | Undocumented before this legend. How long to wait for another prompt during the sync above before deciding the device is quiet. Capped at 10 reads. `SSH/Connect.php:114`, `SSH/Login.php:79` |
| `pagerPrompt` | string | any | Optional, default none | **no runtime effect** | Core and Pro | Deprecated. Must not appear in new templates. `SSH/Connect.php:115`, `Telnet/Connect.php:95` |
| `pagerPromptCmd` | string | any | Optional, default none | **no runtime effect** | Core and Pro | Deprecated. Must not appear in new templates. `SSH/Connect.php:116`, `Telnet/Connect.php:96` |

---

## `options`

Terminal emulation. Functional on SSH. Read on telnet but not acted on there: the telnet source
carries an explicit comment saying these are kept only for consistency.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `AnsiHost` | string | `yes` | Optional, default none | **ssh only** | Core and Pro | Pro accepts only `yes`. Selects the ANSI read path, which strips VT100 escape codes from output. Needed by HP and MikroTik devices. `SSH/SendCommand.php:39`; Core `:37` |
| `setWindowSize` | array | `[columns, rows]` | Optional, default none | **ssh only** | Core and Pro | Applied to the SSH session as a real window size. `SSH/Connect.php:136,158-160` |
| `setTerminalDimensions` | array | `[width, height]` | Optional, default none | **ssh only** | Core and Pro | Affects ANSI post-processing only, not the negotiated terminal. Used to size the ANSI screen when the ANSI read path runs. For very large configurations, raise the second value. `SSH/Connect.php:138,161-163`, `SSH/SendCommand.php:61-63` |

---

## `failure_criteria`

Script templates only. Pro only. The whole section is optional.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `exit_codes` | array of int | e.g. `[1, 2, 255]` | Optional, omitted | **script only** | **Pro only** | When listed, this is an allowlist: only these codes count as failure. An empty list `[]` opts out of exit-code checking entirely. Omitting the key means any non-zero exit code fails, the Unix convention. `Script/ScriptConnectionManager.php:64-73` |
| `error_patterns` | array of string | substrings | Optional, omitted | **script only** | **Pro only** | Matched against stdout and stderr combined. Any match fails the run. `Script/ScriptConnectionManager.php` |
| `success_patterns` | array of string | substrings | Optional, omitted | **script only** | **Pro only** | Any match means success. `Script/ScriptConnectionManager.php` |

---

## `snippet_errors`

Snippet sends over SSH only. Pro only, from V8.4.1. The whole section is optional. Core, earlier
Pro versions and telnet ignore it without an error, so a template that carries it works everywhere
and is only checked where it can be.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `error_patterns` | array of string | patterns, see below | Optional, omitted | **ssh only**, snippet sends | **Pro only**, V8.4.1+ | A reply line that matches fails the line, and the send is reported Failed. With the snippet's stop-on-error setting on (the default), the remaining lines are not sent. `Snippets/Execution/ExecutionErrorMatcher.php:68`, `SSH/SendSnippet.php:84,155-270` |
| `warning_patterns` | array of string | patterns, see below | Optional, omitted | **ssh only**, snippet sends | **Pro only**, V8.4.1+ | A reply line that matches marks the send Success with warnings. Checked only when no error pattern matched the same reply. `Snippets/Execution/ExecutionErrorMatcher.php:68` |

How a pattern matches:

- **Plain text** matches anywhere in a reply line, ignoring case. `*` and `?` are literal, not
  wildcards, because device output contains both.
- **`re:` prefix** makes it a PCRE regex, the same convention as compliance code blocks. Without
  delimiters it ignores case: `re:^error:`. With `/` delimiters its own flags apply: `re:/^ERROR/`.
- Each line of the reply is checked on its own, so `^` and `$` anchor to a line. The echoed command
  and the trailing prompt are removed first, so the snippet's own text never matches.
- A pattern that is not a valid regex stops the send before the first line, and the send is
  reported Failed. An empty pattern, or anything that is not a string, is dropped without an
  error. The validator rejects both.

Sending line by line waits for the device prompt after each line. The prompt is the device's main
prompt with its trailing `#`, `>`, `$` or `%` removed, followed by anything on the same line and
one of those characters, so config-mode prompts such as `router1(config-if)#` match with no extra
setting. A snippet's `#[config_prompt]` instruction adds a prompt rather than replacing this one.
A line with no prompt before `connect.timeout` is recorded as a warning and the send continues.
`Snippets/Execution/SnippetPromptPattern.php`

---

## `saos`

Ciena 6500 SAOS packet-card collection. Pro only, from V8.5.1, `tl1` templates only. The whole
section is optional, and so is every key in it. Core and earlier Pro versions ignore it without
an error, so a template that carries it still collects TL1 there.

rConfig never rejects a value in this section. Anything unusable (a non-number, a value out of
range, a regex that does not compile, a command missing its placeholder) falls back to the
default without an error, so a typo cannot stop the TL1 backup. The validator rejects the
mistakes it can see.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `enabled` | string | `on`, `off` | Optional, default `off` | tl1 | **Pro only**, V8.5.1+ | Turns the SAOS step on. Read tolerantly (`on`, `yes`, `true`, `1`), but write `on` or `off`. `Saos/SaosParams.php` |
| `port` | int | 1 to 65535 | Optional, default `20002` | tl1 | **Pro only**, V8.5.1+ | The node's SAOS CLI SSH port. Comes only from this key: the device port override applies to TL1, not here. `Saos/SaosParams.php` |
| `sshAuth` | string | `auto`, `password`, `none` | Optional, default `auto` | tl1 | **Pro only**, V8.5.1+ | SSH authentication on the SAOS port. `auto` tries without a password, then with it. `none` relies on the in-session `Login:` prompt, which rConfig answers in every mode if it appears. `Saos/SaosSession.php` |
| `timeout` | int | seconds | Optional, default `30` | tl1 | **Pro only**, V8.5.1+ | An idle timeout: a read gives up after this long with no output, and every new packet restarts the wait. Also the connect timeout. `Saos/SaosSession.php` |
| `contextTimeout` | int | seconds | Optional, default `30` | tl1 | **Pro only**, V8.5.1+ | Total wait for the prompt after entering or leaving an equipment group. `Saos/SaosSession.php` |
| `maxCommandTime` | int | seconds | Optional, default `600` | tl1 | **Pro only**, V8.5.1+ | Hard limit on one command, even while output keeps arriving. Never lower than `timeout`; a smaller value is raised to it. `Saos/SaosParams.php` |
| `maxRunTime` | int | clamped to 60 to 1700 | Optional, default `1200` | tl1 | **Pro only**, V8.5.1+ | Hard limit on the whole SAOS step: waiting for a session slot, connecting, logging in, the RNE hop, discovery and every group. Capped at 1700 so a run always ends inside the 1800-second slot lifetime. `Saos/SaosParams.php`, `Saos/SaosRunDeadline.php` |
| `maxConnections` | int | clamped to 1 to 50 | Optional, default `5` | tl1 | **Pro only**, V8.5.1+ | Caps concurrent SAOS sessions to one gateway, separately from `tl1MaxConnections`. Set it on the GNE's template; RNEs inherit it. A run that finds no free slot waits, then skips SAOS for that run. `Saos/SaosGatewayConnections.php` |
| `linebreak` | string | `r`, `n` | Optional, default `r` | tl1 | **Pro only**, V8.5.1+ | Line ending written after each SAOS command. Unrelated to `config.linebreak`. `Saos/SaosParams.php` |
| `loginPrompt` | string | prompt text | Optional, default `Login:` | tl1 | **Pro only**, V8.5.1+ | The in-session username prompt, on the gateway and after the RNE hop. Matched literally, ignoring case. `Saos/SaosSession.php` |
| `passwordPrompt` | string | prompt text | Optional, default `Password:` | tl1 | **Pro only**, V8.5.1+ | The in-session password prompt. Matched literally, ignoring case. `Saos/SaosSession.php` |
| `rneHopCmd` | string | command with `{ip}` | Optional, default `telnet {ip} 10010` | tl1 | **Pro only**, V8.5.1+ | Sent at the gateway's `#` prompt to reach an RNE. `{ip}` becomes the RNE's own address. A value without `{ip}` is ignored. `Saos/SaosSession.php` |
| `discoveryCmd` | string | command | Optional, default `equipmentgroup show` | tl1 | **Pro only**, V8.5.1+ | Lists the node's shelves and equipment groups. `Saos/EquipmentGroupParser.php` |
| `contextCmd` | string | command with `{shelf}` and `{group}` | Optional, default `equipmentgroup set shelf {shelf} group {group}` | tl1 | **Pro only**, V8.5.1+ | Enters one equipment group. A value missing either placeholder is ignored. `Saos/SaosSession.php` |
| `contextExitCmd` | string | command | Optional, default `exit` | tl1 | **Pro only**, V8.5.1+ | Leaves the group. `Saos/SaosSession.php` |
| `pagingCmd` | string | command, or empty | Optional, default `system shell session set more off` | tl1 | **Pro only**, V8.5.1+ | Sent in each group before its commands. An empty string skips it. `Saos/SaosCollector.php` |
| `resetPagingCmd` | string | command, or empty | Optional, default `system shell session set more on` | tl1 | **Pro only**, V8.5.1+ | Sent in each group after its commands. An empty string skips it. `Saos/SaosCollector.php` |
| `errorPattern` | string | PCRE, no delimiters | Optional, default `^SHELL PARSER FAILURE` | tl1 | **Pro only**, V8.5.1+ | An output line that matches fails the SAOS step. Checked line by line, so `^` anchors to a line. `Saos/SaosCollector.php` |
| `ignoreLinePattern` | string | PCRE, no delimiters | Optional, default `^! (Created\|On terminal):` | tl1 | **Pro only**, V8.5.1+ | Output lines that match are dropped before saving, so timestamps the node writes into its config do not show as changes. `Saos/SaosCollector.php` |

---

## `craft`

The Metaswitch Craft menu. Pro only, from V8.5.1, `metaswitch` templates only. The whole section
is optional, and so is every key in it. See [METASWITCH.md](METASWITCH.md).

rConfig never rejects a value in this section or in `cli`. Anything unusable (a non-number, an
empty string, a regex that does not compile) falls back to the default without an error, and
numbers outside their range are clamped. The validator rejects the mistakes it can see.

Regex values are PCRE with no delimiters. The repo writes them in double quotes, so every
backslash is doubled: `"^-{10,}\\s*$"` reaches rConfig as `^-{10,}\s*$`. The validator checks
them with Python's `re` after turning `(?<name>` into `(?P<name>`, so a PCRE-only construct
other than a named group is reported as not compiling.

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `headerPattern` | string | PCRE with groups `path` and `digits` | Optional, default `^\[(?<path>Main(?:->[^\]]*)?)\]\s*\[=(?<digits>[\d ]*)\]` | metaswitch | **Pro only**, V8.5.1+ | The menu header line, such as `[Main->Admin] [=2]`. `path` is split on `->`, `digits` on spaces. A menu screen must have exactly one header line. `Metaswitch/CraftScreenParser.php` |
| `optionPattern` | string | PCRE with group `num` | Optional, default `^\s*(?<num>\d+)\s+\*?(?<label>.+?)(?:\s+[<>]\s.*\|\s{2,}.*)?$` | metaswitch | **Pro only**, V8.5.1+ | Decides whether a line is an option and reads its number. rConfig reads the label, the `>` submenu and `<` back markers and the description itself. `Metaswitch/CraftScreenParser.php` |
| `menuPrompt` | string | prompt text | Optional, default `:` | metaswitch | **Pro only**, V8.5.1+ | The last line of a menu or confirm screen, compared trimmed and exactly. `Metaswitch/CraftScreenParser.php`, `Metaswitch/MetaswitchSession.php` |
| `backKey` | string | option number | Optional, default `0` | metaswitch | **Pro only**, V8.5.1+ | Sent to go back one menu, and once at Main to log off. Only sent when the option with that number is marked as a back option. `Metaswitch/CraftNavigator.php` |
| `confirmLabel` | string | label | Optional, default `OK` | metaswitch | **Pro only**, V8.5.1+ | The only option rConfig ever chooses on a confirm screen, by its number. Exactly one option must carry it. `Metaswitch/CraftNavigator.php` |
| `pressEnterText` | string | text | Optional, default `Press ENTER to get list of commands:` | metaswitch | **Pro only**, V8.5.1+ | The last line of a result screen, compared trimmed and exactly. The only screen where rConfig sends a bare Enter. `Metaswitch/CraftScreenParser.php` |
| `confirmText` | string | text | Optional, default `Please verify that this command is correct` | metaswitch | **Pro only**, V8.5.1+ | The line that marks a confirm screen, compared trimmed and exactly. `Metaswitch/CraftScreenParser.php` |
| `separatorPattern` | string | PCRE | Optional, default `^-{10,}\s*$` | metaswitch | **Pro only**, V8.5.1+ | The dashed line between screens. A menu or confirm screen is read from the last one; a result body from the first one. `Metaswitch/CraftScreenParser.php` |
| `allowedActionPattern` | string | PCRE, ignoring case | Optional, default `^(List\|Query\|Show\|Status\|Display\|View)\b` | metaswitch | **Pro only**, V8.5.1+ | The last label of a `metaswitch:menu:` command must match, checked before the session opens and again on the device's own label. Widening it is your responsibility. `Metaswitch/MetaswitchPreflight.php`, `Metaswitch/CraftNavigator.php` |
| `blockedLabels` | list of strings | labels | Optional, default empty | metaswitch | **Pro only**, V8.5.1+ | Labels never chosen at any point in a path. Added to the built-in list (`Reboot`, `Power-off`, `Protection Switch`, `Restart Component`, `Start/stop`, `Software`, `Commissioning`, `Partnering`, `Hardware Upgrade`), which always applies and cannot be removed. `Metaswitch/MetaswitchParams.php` |
| `stripLinePatterns` | list of strings | PCRE each | Optional, default empty | metaswitch | **Pro only**, V8.5.1+ | Output lines that match any pattern are dropped before saving, from menu results and CLI output, so a config does not change on every run. A pattern that does not compile is dropped. `Metaswitch/MetaswitchOutputCleaner.php` |
| `linebreak` | string | `r`, `n` | Optional, default `r` | metaswitch | **Pro only**, V8.5.1+ | Line ending written after every option number and CLI line. Unrelated to `config.linebreak`. `Metaswitch/MetaswitchParams.php` |
| `timeout` | int | clamped to 5 to 300 | Optional, default `30` | metaswitch | **Pro only**, V8.5.1+ | Idle timeout for one screen read: no data for this long ends the read, and the session closes. `Metaswitch/MetaswitchSession.php` |
| `maxCommandTime` | int | clamped to 30 to 3600 | Optional, default `600` | metaswitch | **Pro only**, V8.5.1+ | Hard limit on one screen read, even while data keeps arriving. Never lower than `timeout`; a smaller value is raised to it. `Metaswitch/MetaswitchParams.php` |
| `maxRunTime` | int | clamped to 60 to 7200 | Optional, default `1200` | metaswitch | **Pro only**, V8.5.1+ | Hard limit on the whole session, every command included. `Metaswitch/MetaswitchRunDeadline.php` |
| `settleMs` | int | clamped to 50 to 5000 | Optional, default `300` | metaswitch | **Pro only**, V8.5.1+ | Quiet time after a screen looks complete, in case more arrives. Rounded up to whole seconds, so every screen read takes at least one second. `Metaswitch/MetaswitchSession.php` |
| `resultLinePattern` | string | PCRE with group `text` | Optional, default `^Result:\s*(?<text>.*)$` | metaswitch | **Pro only**, V8.5.1+ | Finds the result line in a result screen. The line stays in the saved output. `Metaswitch/CraftNavigator.php` |
| `resultSuccessPattern` | string | PCRE, ignoring case | Optional, default `success` | metaswitch | **Pro only**, V8.5.1+ | Matched against the result line's `text`. No match fails that command, with the result line as the reason. `Metaswitch/CraftNavigator.php` |

---

## `cli`

The Metaswitch Perimeta tree CLI. Pro only, from V8.5.1, `metaswitch` templates only. Optional as
a whole: without the section, `metaswitch:cli:` commands are refused before the session opens.
Every key in it is optional. The `craft` rules on unusable values and regex quoting apply here
too. See [METASWITCH.md](METASWITCH.md).

| Key | Type | Values | Mandatory / Default | Protocols | Edition | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `enabled` | string | `on`, `off` | Optional. `off` without the section, `on` when the section exists without this key | metaswitch | **Pro only**, V8.5.1+ | Read tolerantly (`on`, `yes`, `true`, `1`), but write `on` or `off`. `Metaswitch/MetaswitchParams.php` |
| `entryLabel` | string | label | Optional, default `CLI` | metaswitch | **Pro only**, V8.5.1+ | The Main menu action that opens the CLI. The only action chosen outside `craft.allowedActionPattern`, and only for this. `Metaswitch/CliWalker.php` |
| `promptPattern` | string | PCRE with groups `host` and `node` | Optional, default `(?<host>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\((?<node>[^)]*)\))?#` | metaswitch | **Pro only**, V8.5.1+ | Matched against the whole last line. A change of `host` during the run closes the session. `Metaswitch/CraftScreenParser.php`, `Metaswitch/CliWalker.php` |
| `pagingCmd` | string | command | Optional, default `paging-options disable` | metaswitch | **Pro only**, V8.5.1+ | Sent once after entering the CLI. Any output from it closes the session. Write a command: an empty string is sent as a bare line ending. `Metaswitch/CliWalker.php` |
| `configModeCmd` | string | command | Optional, default `configuration` | metaswitch | **Pro only**, V8.5.1+ | Sent before the nodes of a path command. `Metaswitch/CliWalker.php` |
| `locationCmd` | string | command | Optional, default `show config location` | metaswitch | **Pro only**, V8.5.1+ | Its output must list the typed path, one node per line, before the command is sent. `Metaswitch/CliWalker.php` |
| `topCmd` | string | command | Optional, default `end` | metaswitch | **Pro only**, V8.5.1+ | Sent after every path command, and to recover from a failed one. `Metaswitch/CliWalker.php` |
| `exitCmd` | string | command | Optional, default `exit` | metaswitch | **Pro only**, V8.5.1+ | Leaves the CLI. The next screen must be a Craft menu. `Metaswitch/CliWalker.php` |
| `allowedCommandPattern` | string | PCRE, ignoring case | Optional, default `^show\s` | metaswitch | **Pro only**, V8.5.1+ | Every `metaswitch:cli:` command must match. The CLI runs in configuration mode, so widening it is your responsibility. `Metaswitch/MetaswitchPreflight.php`, `Metaswitch/CliWalker.php` |
| `nodePattern` | string | PCRE | Optional, default `^[A-Za-z0-9][A-Za-z0-9 ._-]*$` | metaswitch | **Pro only**, V8.5.1+ | Every path node must match. A node whose first word is `no` is refused whatever this says. `Metaswitch/MetaswitchPreflight.php` |
| `errorPattern` | string | PCRE, or empty | Optional, default empty | metaswitch | **Pro only**, V8.5.1+ | An output line that matches fails the command. Empty means not set: a rejected `show` command is then saved as its output. `Metaswitch/CliWalker.php` |
| `allowTopLevelShowConfig` | string | `on`, `off` | Optional, default `off` | metaswitch | **Pro only**, V8.5.1+ | Allows `show config` with no node path. Off because a full config dump can load the device. `Metaswitch/MetaswitchPreflight.php` |

---

## What each protocol actually reads

| Protocol | Sections read | Edition |
| --- | --- | --- |
| `ssh` | `main`, `connect`, `auth`, `vt100`, `config`, `options`, plus `snippet_errors` on snippet sends (Pro V8.4.1+) | Core and Pro |
| `telnet` | `main`, `connect`, `auth`, `vt100`, `config`, `options` (the last two only in part) | Core and Pro |
| `tl1` | `main` and `connect`, plus `saos` after a successful backup (Pro V8.5.1+). No `auth`, `config`, `options` or `vt100` key is read | Pro only |
| `metaswitch` | `connect` (`protocol`, `port`, `timeout`, `sshAuth`), `craft` and `cli` (V8.5.1+). No `auth`, `config`, `options` or `vt100` key is read; credentials come from the device | Pro only |
| `script` | `connect` and `failure_criteria` only. No connection object is built | Pro only |
| `ftp` | `connect.protocol` only. Handled in the download path, never dispatched | Pro only |

### SSH read-strategy order

When sending each command, SSH picks a read strategy. First match wins:

1. `sshPrivKey` and `isNonInteractiveMode` both set, use exec
2. `sshPrivKey` set, use the ANSI path
3. `isNonInteractiveMode` set, use exec
4. `AnsiHost` is `yes`, use the ANSI path
5. `isMikrotik` is `yes`, blank the prompt then use the standard path
6. Otherwise, the standard path

Evidence: `SSH/SendCommand.php:24-50`.

### Prompt matching differs by protocol

SSH matches prompts as regular expressions delimited by `~`, and pre-escapes any `~` found in
`pagingCmd`, `enableCmd`, `enablePassPrmpt` and the device prompt before use
(`SSH/Login.php:281-287`).

Telnet builds its pattern as `/<prompt>$/` and anchors the match to the end of the buffer
(`Telnet/Read.php:49`). From V8.3.2 it escapes its `/` delimiter before matching, in the same way
the SSH path escapes `~`, so a prompt containing `/` works on both protocols. Only the delimiter
is escaped, which keeps prompts deliberately written as patterns working. Core additionally tries
a literal tail match before the pattern, so a plain-text prompt containing regex metacharacters,
such as `[admin@MikroTik] /interface>`, matches as typed.

On releases before V8.3.2 the telnet prompt was interpolated unescaped, so keep the device prompt
free of `/` characters if you are running an earlier version.

### Switch comparisons by key

What each switch key accepts as "on" in the current releases. Core 8.2.16 and later normalise every
key in its column before use, so the Core column is the same for each. "Tolerant" means `on`,
`yes`, `true` or `1` in any case, or a YAML `true`.

| Key | Pro V8.3.2 to V8.4.2 | Core 8.2.16 and later |
| --- | --- | --- |
| `enable` | Tolerant, SSH and telnet | Normalised |
| `paging` | SSH, enable off: tolerant. SSH, enable on, and the reset at teardown: `on` only. Telnet: not checked | Normalised |
| `hpAnyKeyStatus` | `on` only | Normalised |
| `AnsiHost` | `yes` only | Normalised, so `yes` and `on` both work |
| `isMikrotik` | `yes` only | Normalised, so `yes` and `on` both work |
| `sshInteractive` | `on` or `yes` | Normalised |
| `enableUsername` | `on` only | Normalised |
| `hasSplashScreen` | SSH: `on` only. Telnet: `on` or YAML `true` | Normalised |
| `hasSplashScreenEnterKey` | `on` or YAML `true` | Normalised |
| `syncToPromptOnLogin` | Tolerant. Any other value that is set, such as `off`, opts out | Not read |
| `kexOverride` | Tolerant | Tolerant, from 8.2.19 |
| `isNonInteractiveMode` | Any truthy value, including the string `off`. Leave the key out to turn it off | Normalised |
| `tl1Gateway` | `true`, `on`, `1` or `yes`, any case | Not read |
| `sshPrivKey` | Any truthy value | Any truthy value (not supported on Core, see [EDITIONS.md](EDITIONS.md)) |

Pro before V8.3.2 and Core before 8.2.16 compared `enable` loosely (a YAML `true` worked, `yes`
did not) and most other keys strictly. Writing `on` and `off`, and `yes` where the table says so, works on all of them,
which is why the convention holds.

---

## Keys with no runtime effect

These keys are read but do not change the session, so a value set here has no effect to observe.
Knowing which they are saves time when tuning a template. Some remain in shipped templates for
history; removing them is handled separately from this document.

### Read by rConfig, no effect on the session

| Key | Section | Notes |
| --- | --- | --- |
| `linebreak` | `config` | Assigned to a property on telnet and not referenced again. SSH no longer reads it. Still mandatory, because rConfig Pro before V8.3.2 and Core before 8.2.16 fail without it. Use `commandLinebreak` to change the SSH command line ending. `Telnet/Connect.php:91` |
| `hpAnyKeyPrmpt` | `auth` | Assigned on both protocols and not referenced. The only remaining consumer is commented out. `SSH/Connect.php:102`, `Telnet/Connect.php:87` |
| `pagerPrompt` | `config` | Deprecated. Its consumer in the telnet read loop is commented out. `SSH/Connect.php:115`, `Telnet/Read.php:25,80-86` |
| `pagerPromptCmd` | `config` | Deprecated. No consumer in either codebase. `SSH/Connect.php:116`, `Telnet/Connect.php:96` |
| `saveConfig` on SSH | `config` | Read into an SSH property and not sent. Works normally on telnet. `SSH/Connect.php:117` |
| `exitCmd` on SSH | `config` | Read into an SSH property and not sent. Works normally on telnet. `SSH/Connect.php:118` |

### Present in templates, not read by rConfig

| Key | Section | Status | Notes |
| --- | --- | --- | --- |
| `ctrlYLogin` | `connect` | **Removed** from `avaya/avaya-ers-ssh-noenable-vector.yml` on 2026-08-16 | The name does not occur in either codebase. That device's control-code login is delivered by its `vt100` section, which now records this in a comment |
| `linebreak` inside `auth` | `auth` | **Removed** from `hp/hp-1920-ssh-enable.yml` on 2026-08-16 | rConfig reads `config.linebreak` only, and that key has no runtime effect either. The confirmation keystroke is carried inside `enableCmd` |
The two removed keys are no longer allowlisted in `scripts/validate_templates.py`, so validation
reports either as an unknown key if it reappears.

`idleTimeout` used to sit in this table. From Pro V8.3.2 rConfig reads both `idletimeout` and
`idleTimeout`, lowercase first, so the camelCase spelling is now a recognised key (see the
`connect` table) rather than an allowlisted one.

`vt100`, by contrast, is fully active. Four shipped templates use it and both editions read it:
`avaya/avaya-ers-ssh-noenable-vector.yml`, `avaya/avaya-ers-telnet-noenable.yml`,
`fortinet/fortinet-fortios-ssh-noenable-banner.yml`,
`siemens/siemens-ruggedcom-ros-ssh-noenable.yml`.

---

## Requesting a new key

Adding a key to the template format means adding code that reads it. That is an rConfig product
change, not a template change, so it starts before any pull request here.

1. **Work out the order of operations first.** Describe the exact point in the session where the
   new behaviour has to happen: after authentication but before paging, between enable mode and
   the first command, at teardown, and so on. The connection code is a fixed sequence, and a new
   key has to slot into it somewhere specific. If you cannot name that point, the request is not
   ready.
2. **Show why the existing keys cannot express it.** Work through this legend and say which keys
   you tried and how each fell short. Many device quirks are already covered by a key that is not
   obviously named for the symptom, so check `syncToPromptOnLogin`, `isMikrotik`, `AnsiHost`,
   `sshInteractive` and the `vt100` section before concluding nothing fits.
3. **Attach a sanitized session transcript.** Capture the real device session showing the
   behaviour, with hostnames, IP addresses, usernames, passwords, community strings and serial
   numbers removed. The transcript is what makes the request actionable: it shows exactly what
   the device sends and when.

Open a [new template key request](../.github/ISSUE_TEMPLATE/new-key-request.yml) and the form will
ask for each of these in turn.

---

## Validation

`scripts/validate_templates.py` will check templates against this legend: mandatory keys present,
values within the documented sets, no keys outside the legend, and `on` or `off` where a switch value is expected.

That script arrives in a later phase. This line is a forward reference. Until it exists, check
new templates against the tables above by hand.

---

## Verification record

This legend was compiled from a full read of the rConfig connection stack in both editions.

| | |
| --- | --- |
| Compiled | 2026-08-16 |
| rConfig Pro analysed | V8.3.2, commit `832e530` |
| rConfig Core analysed | branch `develop`, commit `cdcb518`, app version 8.2.15 |
| YAML parser | `symfony/yaml` v8.1.2 |
| Evidence file | `legend-evidence.md` |
| Updated | 2026-10-26: the `commandLinebreak`, `kexOverride` and `kexAlgorithms` rows, checked against rConfig Pro V8.4.1 and Core 8.2.19 |
| Updated | 2026-10-26: the `snippet_errors` section, checked against rConfig Pro V8.4.1 (RCO-1534) |
| Updated | 2026-11-15: switch value handling, protocol case and the `idleTimeout` spelling, checked against rConfig Pro V8.4.2 (RCO-1293, in V8.3.2) and Core 8.2.20 (`TemplateNormaliser`, in 8.2.16) |
| Updated | 2026-12-09: the `saos` section, checked against rConfig Pro V8.5.1 (RCO-2432) |
| Updated | 2026-12-10: the `craft` and `cli` sections and the `metaswitch` protocol, checked against rConfig Pro V8.5.1 (RCO-2439) |

Coverage: 103 keys across 11 top-level sections. Core reads 36 of them, set out row by row in
[EDITIONS.md](EDITIONS.md). The 67 that are Pro only are the four TL1 keys plus `tl1Vendor`, the
three fallback keys, `idletimeout` and `idleTimeout`, `sshAuth`, `syncToPromptOnLogin`, `promptSyncTimeout`, the
three `failure_criteria` keys, the two `snippet_errors` keys, the 19 `saos` keys, the 18 `craft`
keys and the 12 `cli` keys.

Line references point at the two codebases above. They are accurate as of those commits and will
drift as the code changes. Re-verify against the evidence file before relying on a specific line.
