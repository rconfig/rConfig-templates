# Changelog

All notable changes to the rConfig connection template library are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

A major version here means paths changed. Every rename and deletion is mapped in
[docs/MIGRATION.md](docs/MIGRATION.md).

## [Unreleased]

## [2.5.0] - 2026-12-18

No paths changed. Nothing to re-point.

### Added
- `brocade/brocade-netiron-ssh-enable.yml`: Brocade NetIron (MLXe, CER, CES), enable with username and password. Core and Pro (RCO-1305).

## [2.4.0] - 2026-12-10

No paths changed. Nothing to re-point.

### Added
- `metaswitch/metaswitch-perimeta-craft-ssh.yml`: Metaswitch Perimeta SBC, Craft menu and tree CLI. Pro V8.5.1+.
- `metaswitch/metaswitch-craft-ssh.yml`: Metaswitch CFS and MVS, Craft menu only. Pro V8.5.1+.
- The `metaswitch` protocol and the `craft` (18 keys) and `cli` (12 keys) sections, documented and validated (RCO-2439).

## [2.3.0] - 2026-12-09

No paths changed. Nothing to re-point.

### Added
- `ciena/ciena-6500-tl1-ssh-saos.yml`: Ciena 6500 TL1 plus SAOS packet-card config. Pro V8.5.1+.
- The `saos` section (19 keys), documented and validated (RCO-2432).

## [2.2.2] - 2026-11-16

No paths changed. Nothing to re-point.

### Fixed
- `fortinet/fortinet-fortios-ssh-noenable-banner.yml`: the header said the template only works on
  rConfig Pro V8.1 and above. Every rConfig V8 Core release also reads the `vt100` section, so it
  now says Core 8.0.0 or later, or Pro V8.1 or later.
- `CLAUDE.md` described `master` as frozen at `3f162e7`. It has been a mirror of `main` since
  2026-09-12, as `README.md` says, and the release steps now include syncing it and `dev`.

## [2.2.1] - 2026-11-15

No paths changed. Nothing to re-point.

### Changed
- `docs/TEMPLATES.md` re-checked against rConfig Pro V8.4.2 and Core 8.2.20. Switch values: the
  strict and loose comparison list is replaced by a per-key table for each edition, since Pro
  V8.3.2 (RCO-1293) reads several keys tolerantly and Core 8.2.16 normalises every switch key.
  `connect.protocol` is lowercased before dispatch from Pro V8.3.2 and Core 8.2.16.
  `connect.idleTimeout` is now a documented key: Pro V8.3.2 and later read it when `idletimeout`
  is absent. The legend now covers 54 keys, 18 of them Pro only.
- `docs/ORDER-OF-OPERATIONS.md` debugging rows for protocol case, `enable` and `paging` updated to
  match.
- `docs/CONTRIBUTING.md`: the reformat caution applies to Pro before V8.4.1 and Core before 8.2.16
  only. Later releases keep sections the reformatter does not annotate.
- `docs/noninteractive-ssh.md` rewritten as a reference: what the mode changes, how each edition
  reads the value (Pro treats the string `off` as on, so leave the key out to turn it off), and the
  current template names.
- `fortinet/README.md`, `palo-alto/README.md` and `hp/README.md` rewritten to match the templates
  they describe.
- `config.linebreak` comments in every template now say the key has no effect and point at
  `commandLinebreak`.
- `scripts/validate_templates.py`: `connect.idleTimeout` is a recognised key, so the two
  allowlist warnings for it are gone.

### Fixed
- `config.linebreak` set to `"n"`, the repository standard, in the Juniper, MikroTik, Palo Alto
  Vector and Siemens templates (`"r"`, `".*"` and `""` before). The key has no runtime effect on
  any release, so behaviour does not change.
- Palo Alto `options` comments no longer say "(v6 only)". The keys are read on SSH on every
  release.
- `pro-features/xftp/README.md` and `docs/MIGRATION.md` said `xftp` needs a Pro release newer than
  8.3.2. It is accepted from V8.3.2 (RCO-1301), as the template comment and `docs/EDITIONS.md`
  already said.

## [2.2.0] - 2026-11-13

### Added
- `ip-infusion/ip-infusion-ocnos-ssh-enable.yml` and `ip-infusion/ip-infusion-ocnos-ssh-noenable.yml`,
  for IP Infusion OcNOS over SSH. Enable needs no password on OcNOS, so `enablePassPrmpt` matches
  the privileged prompt. The no enable template is for devices without an installed license. Both
  never save on backup and carry `snippet_errors` for OcNOS errors, including uncommitted
  transactions. Shipped `rconfig-verified` against OcNOS-SP 7.0.0 to 7.1.0 and OcNOS-DC 6.6.1 to
  7.0.1.
- `ip-infusion/README.md`, explaining which OcNOS template to use, the device prompts, and the
  `commit` requirement for snippets.
- `sonicwall/sonicwall-sonicos-ssh-noenable-nousername.yml`, for SonicOS devices that ask for the
  password inside the session with no username prompt. Sets `sshInteractive: on` and
  `username: ""`. Shipped `untested-starter`. Needs rConfig Pro V8.4.2 or later to skip the
  username step; older versions log one failed login per connection (RCO-2010, RCO-2009).
- `sonicwall/README.md`, explaining which SonicWall template to use and how to spot an in-band
  password login.

### Changed
- `docs/TEMPLATES.md` and `docs/ORDER-OF-OPERATIONS.md` document that an empty `auth.username`
  skips the SSH interactive username step from Pro V8.4.2, and add a troubleshooting row for
  commands that all return `Access denied`.

## [2.1.0] - 2026-10-26

### Added
- **`snippet_errors`**, the 8th section, with keys 52 and 53: `error_patterns` and
  `warning_patterns`. Read by rConfig Pro V8.4.1 and later on SSH snippet sends, which then go one
  line at a time and fail when the device rejects a line. Plain text or `re:` regex, checked per
  reply line. Core, earlier Pro and telnet ignore the section without an error. Documented in
  `docs/TEMPLATES.md`, `docs/EDITIONS.md` and `docs/ORDER-OF-OPERATIONS.md` (RCO-1534).
- `cisco/cisco-ios-ssh-enable.yml` and `cisco/cisco-ios-ssh-noenable.yml` carry a
  `snippet_errors` block for the four IOS rejection messages and `% Warning`. Explained in
  `cisco/README.md`.
- The validator accepts the `snippet_errors` section and fails a pattern list that is not a list
  of non-empty strings, which rConfig would otherwise drop without an error.
- `alcatel-lucent/alcatel-lucent-aos-ssh-noenable-promptsync.yml`, a Pro only OmniSwitch AOS
  template using prompt sync on login, shipped `rconfig-verified` on rConfig V8 Pro. The first
  shipped template to use `syncToPromptOnLogin`.
- `extreme/extreme-nos-ssh-noenable.yml`, for the Brocade derived NOS and SLX-OS CLIs, which
  disable paging with `terminal length 0` rather than the EXOS `disable clipaging`.
- `extreme/README.md`, explaining which of the two Extreme templates to use and how to tell the
  families apart.
- `juniper/juniper-junos-ssh-noenable-kex.yml`, adding the new `kexOverride` /
  `kexAlgorithms` connect keys to force a legacy KEX algorithm list for JunOS devices
  that don't negotiate cleanly against phpseclib's modern defaults.
- **Infinera DTN-X TL1 templates** (`infinera/infinera-dtnx-tl1-ssh.yml`,
  `infinera/infinera-dtnx-tl1-telnet.yml`) and an `infinera/README.md`. A DTN-X presents `>`
  rather than `<`, pages its neighbour response, and answers a routed command under its own
  system name instead of the TID addressed. All three break assumptions carried over from Ciena.
- **Cisco ONS 15454 TL1 templates** (`cisco/cisco-ons15454-tl1-ssh.yml`,
  `cisco/cisco-ons15454-tl1-telnet.yml`), shipped `untested-starter`. Built from the Cisco ONS
  SONET TL1 Command Guide R9.1 and Oracle's TL1 reference, **not from a session capture**. Its
  records are positional rather than keyword-based, and it is the one TL1 platform that reports a
  real model per element.
- **`connect.tl1Vendor`**, the 48th key: `ciena` (default), `infinera` or `cisco-ons`. Selects the
  neighbour verb, the record format, the prompt, and whether a routed reply's SID can be verified.
  An unrecognised value fails the collection rather than falling back.
- **`docs/TL1.md`**, a vendor-neutral guide to TL1: in-band login, gateways and dual-homed
  elements, connection limits, and a table of what actually differs between the three platforms.
- `cisco/README.md` rewritten from 15 lines of caveats into a full template table, the ONS 15454
  section, and the existing FTD and WLC guidance with its typos fixed.

- `dell/dell-ftos-ssh-enable.yml`, for Dell Force10 FTOS (Dell Networking OS9). It sets the new
  `commandLinebreak` config key to `n`, because FTOS ignores commands terminated with a bare
  carriage return. Requires an rConfig build that reads the key (RCO-1546).
- `config.commandLinebreak`, an optional key that sets the line ending for SSH commands: `r`
  (default), `n` or `rn`. The validator accepts it and rejects any other value.

### Changed
- `scripts/apply_headers.py` marks a template `Edition: pro` when it sets `syncToPromptOnLogin`
  or `promptSyncTimeout`, both Pro only keys. Restated in `CLAUDE.md` and `docs/CONTRIBUTING.md`.
- **The "TL1 templates live in `ciena/`" exception is gone.** TL1 templates live with their
  vendor, like every other template here, which makes `cisco/` a mixed-edition directory.
  Edition follows the capability a template uses, never the directory. Restated in
  `docs/EDITIONS.md` and `pro-features/README.md`.
- Ciena templates now carry `tl1Vendor: ciena` and no longer set `tl1NeighbourCmd`. The old
  default, `RTRV-NBR:ALL`, named a command no shipped node answers; each vendor's real command is
  the default now. rConfig substitutes it and logs a warning for templates still naming the old
  verb.
- `ciena/README.md` keeps only what is Ciena-specific. The shared TL1 concepts it used to state as
  universal moved to `docs/TL1.md`.
- `scripts/validate_templates.py` now requires a vendor template's filename to start with its
  directory name. Every file in the library already did; it is worth enforcing now that one
  protocol spans three vendor directories.
- Key counts corrected to 48 across `docs/TEMPLATES.md`, `docs/EDITIONS.md`,
  `docs/CONTRIBUTING.md` and `README.md`, which disagreed with each other at 47/13/14.
- README badges corrected to 38 vendors and 74 templates. The template count was already one
  short before this change.
- `config.linebreak` stays mandatory, and the docs now say why. It has no runtime effect, but
  rConfig Pro before V8.3.2 and Core before 8.2.16 fail every job on a template without it. The
  `_base/base.yml` comment no longer claims it sets the line ending, and the validator explains
  the reason when the key is missing. `config.commandLinebreak` is the key that sets the line
  ending. No template behaviour changes (RCO-1588).
- `scripts/test_validate_templates.py` adds the repo's first validator tests, run in CI.
- `config.commandLinebreak`, `connect.kexOverride` and `connect.kexAlgorithms` now work on Core
  from 8.2.19, so their "Core and Pro" edition is accurate. The legend and `docs/EDITIONS.md` give
  the minimum version for each (`commandLinebreak` Pro V8.4.0, kex Pro V8.3.3), and the FTOS and
  JunOS kex templates state it in their header comment. Older versions ignore these keys without
  an error.
- The `commandLinebreak` row now says what the key does not cover: login always sends `\n`,
  telnet always sends `\r\n`, and the Vector agent always sends `\n`. It also tells authors to
  write the value in lowercase. `docs/ORDER-OF-OPERATIONS.md` gains a symptom row for commands
  that time out after a successful login.
- Key counts corrected to 51 (36 Core-capable, 15 Pro only) across `docs/TEMPLATES.md`,
  `docs/EDITIONS.md`, `docs/CONTRIBUTING.md` and `README.md`.

## [2.0.0] - 2026-08-16

The 2026 restructure. **Every template path changed.** Pin a tag rather than tracking a branch,
and consult `docs/MIGRATION.md` for old path to new path.

The `master` branch is frozen at the pre-restructure tree so existing baked-in URLs keep
resolving. It will not receive further updates.

### Added
- `docs/TEMPLATES.md`, the complete key legend. All 46 keys across 7 sections, verified against rConfig Pro V8.3.2 and Core 8.2.15 source.
- `docs/ORDER-OF-OPERATIONS.md`, when each key fires during a session, per protocol, with a symptom-to-stage debugging table.
- `docs/CONTRIBUTING.md`, naming, headers, content rules and submission.
- `docs/EDITIONS.md`, the Core and Pro support matrix.
- `docs/MIGRATION.md`, old path to new path for every rename and deletion.
- 9 starter templates across 7 new vendor directories: a10, alcatel-lucent, arista, f5, nokia, opengear, zyxel.
- `pro-features/sie/workflows/`, four worked Script Integration Engine examples covering REST backup, change snapshots, multi-step export and database dumps.
- `pro-features/xftp/`, xFTP documentation and device-side push command starters for nine platforms.
- `scripts/validate_templates.py`, enforces the legend in CI. Zero errors required.
- `scripts/apply_headers.py`, idempotent standard header tooling.
- Issue forms for new key requests and template test reports.
- A standard 7-line header on every template, recording edition, verification status, tested-on versions and the filename it replaced.

### Changed
- All vendor directories are lowercase. 25 directories renamed.
- All templates follow `<vendor>-<osfamily>[-<versionqualifier>]-<protocol>-<authmode>[-<variant>].yml`.
- `base/` moved to `_base/` so the starter sorts above the vendor listing.
- Pro-only material consolidated under `pro-features/`.
- `Mellanox/` merged into `nvidia/`. The Onyx template keeps `(Mellanox)` in its display name.
- Display names and descriptions corrected to match template content and the naming convention.
- All files use LF line endings, enforced by `.gitattributes`.

### Fixed
- Two templates were missing the mandatory `auth.hpAnyKeyStatus` key and raised `Undefined array key` at connect time: `hp/hp-comware-ssh-noenable.yml` and `palo-alto/palo-alto-panos-ssh-enable-vector.yml`.
- Five templates whose filename contradicted their content now follow the content.
- `pro-features/sie/*` templates carry `idletimeout` alongside `idleTimeout`, so the value rConfig reads is no longer the hard-coded default.

### Removed
- Deprecated `pagerPrompt` and `pagerPromptCmd` from all templates.
- Keys no code reads: `connect.ctrlYLogin` and a misplaced `auth.linebreak`.
- Two superseded v1 templates, `mikrotik-ssh-noenable.yml` and `panos-ssh.yml`.
