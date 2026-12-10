#!/usr/bin/env python3
"""Regression tests for scripts/validate_templates.py.

Usage:
    python3 -m unittest discover -s scripts -p "test_*.py"
"""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yaml  # noqa: E402

import validate_templates as vt  # noqa: E402

TEMPLATE = "vendor/vendor-os-ssh-noenable.yml"


def connection_doc(protocol):
    """A minimal template carrying every key mandatory for ssh and telnet."""
    return {
        "main": {"name": "Test", "desc": "Test"},
        "connect": {"protocol": protocol, "port": 22, "timeout": 30},
        "auth": {
            "username": "Username:",
            "password": "Password:",
            "enable": "off",
            "enableCmd": "enable",
            "enablePassPrmpt": "Password:",
            "hpAnyKeyStatus": "off",
        },
        "config": {
            "linebreak": "n",
            "paging": "off",
            "pagingCmd": "terminal length 0",
            "resetPagingCmd": "terminal length 40",
            "saveConfig": "wr mem",
            "exitCmd": "quit",
        },
    }


def without_linebreak(doc):
    doc = copy.deepcopy(doc)
    del doc["config"]["linebreak"]
    return doc


def check(doc):
    protocol = doc["connect"]["protocol"]
    rep = vt.Report()
    vt.check_keys(TEMPLATE, doc, rep)
    vt.check_mandatory(TEMPLATE, doc, protocol, rep)
    vt.check_values(TEMPLATE, doc, rep)
    return rep


class LegacyLinebreakTest(unittest.TestCase):
    """config.linebreak has no runtime effect, but rConfig Pro before V8.3.2 and Core before
    8.2.16 fail every job on a template without it. It must stay mandatory. See RCO-1588."""

    def test_ssh_and_telnet_templates_without_linebreak_are_rejected_with_the_reason(self):
        for protocol in ("ssh", "telnet"):
            with self.subTest(protocol=protocol):
                rep = check(without_linebreak(connection_doc(protocol)))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn("missing mandatory key 'config.linebreak'", rep.errors[0])
                self.assertIn("Pro before V8.3.2 and Core before 8.2.16", rep.errors[0])
                self.assertIn("config.commandLinebreak", rep.errors[0])

    def test_template_with_linebreak_and_command_linebreak_is_clean(self):
        doc = connection_doc("ssh")
        doc["config"]["commandLinebreak"] = "n"

        rep = check(doc)

        self.assertEqual(rep.errors, [])
        self.assertEqual(rep.warnings, [])

    def test_linebreak_is_not_flagged_as_deprecated(self):
        self.assertIn("linebreak", vt.ALLOWED["config"])
        self.assertNotIn("linebreak", vt.DEPRECATED.get("config", set()))

    def test_linebreak_stays_mandatory_for_ssh_and_telnet(self):
        self.assertIn("config.linebreak", vt.MANDATORY["ssh"])
        self.assertIn("config.linebreak", vt.MANDATORY["telnet"])

    def test_protocols_that_never_read_it_do_not_require_it(self):
        for protocol in ("tl1", "script", "xftp", "ftp"):
            with self.subTest(protocol=protocol):
                rep = vt.Report()
                vt.check_mandatory(TEMPLATE, without_linebreak(connection_doc(protocol)), protocol, rep)

                self.assertEqual(rep.errors, [])

    def test_starter_template_keeps_linebreak(self):
        with open(os.path.join(vt.REPO, "_base", "base.yml")) as f:
            doc = yaml.load(f, Loader=vt.RConfigLoader)

        self.assertEqual(doc["config"].get("linebreak"), "n")


class SnippetErrorsTest(unittest.TestCase):
    """snippet_errors is read by rConfig Pro V8.4.1+ on SSH snippet sends. A pattern list that is
    not a list of non-empty strings is dropped by rConfig without an error, so the validator
    rejects it. See RCO-1534."""

    def with_snippet_errors(self, section):
        doc = connection_doc("ssh")
        doc["snippet_errors"] = section
        return doc

    def test_valid_section_is_clean(self):
        rep = check(self.with_snippet_errors({
            "error_patterns": ["% Invalid input detected", "re:^error:"],
            "warning_patterns": ["re:^% Warning"],
        }))

        self.assertEqual(rep.errors, [])
        self.assertEqual(rep.warnings, [])

    def test_pattern_lists_must_be_lists_of_non_empty_strings(self):
        for value in ("% Invalid input detected", ["ok", 5], ["ok", "  "], {"a": "b"}):
            with self.subTest(value=value):
                rep = check(self.with_snippet_errors({"error_patterns": value}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn("'snippet_errors.error_patterns' must be a list", rep.errors[0])

    def test_unknown_key_in_the_section_is_rejected(self):
        rep = check(self.with_snippet_errors({"fail_patterns": ["x"]}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("unknown key 'snippet_errors.fail_patterns'", rep.errors[0])

    def test_cisco_ios_ssh_templates_carry_the_block(self):
        for name in ("cisco-ios-ssh-enable.yml", "cisco-ios-ssh-noenable.yml"):
            with self.subTest(template=name):
                with open(os.path.join(vt.REPO, "cisco", name)) as f:
                    doc = yaml.load(f, Loader=vt.RConfigLoader)

                self.assertIn("% Invalid input detected", doc["snippet_errors"]["error_patterns"])


class SaosTest(unittest.TestCase):
    """saos is read by rConfig Pro V8.5.1+ after a TL1 backup on a Ciena 6500. rConfig falls back
    to the default for any unusable value without an error, so the validator rejects them. See
    RCO-2432."""

    def tl1_doc(self, saos):
        return {
            "main": {"name": "Test", "desc": "Test"},
            "connect": {"protocol": "tl1", "port": 22000, "timeout": 15},
            "saos": saos,
        }

    def test_shipped_template_is_clean_and_carries_every_key(self):
        with open(os.path.join(vt.REPO, "ciena", "ciena-6500-tl1-ssh-saos.yml")) as f:
            doc = yaml.load(f, Loader=vt.RConfigLoader)

        rep = check(doc)

        self.assertEqual(rep.errors, [])
        self.assertEqual(set(doc["saos"]), vt.ALLOWED["saos"])

    def test_enabled_must_be_the_string_on_or_off(self):
        for value in (True, "yes"):
            with self.subTest(value=value):
                rep = check(self.tl1_doc({"enabled": value}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn("'saos.enabled'", rep.errors[0])

    def test_ssh_auth_and_linebreak_are_restricted(self):
        for key, value in (("sshAuth", "keyboard"), ("linebreak", "rn")):
            with self.subTest(key=key):
                rep = check(self.tl1_doc({"enabled": "on", key: value}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'saos.{key}' is {value!r}", rep.errors[0])

    def test_commands_must_keep_their_placeholders(self):
        for key, value, missing in (
            ("rneHopCmd", "telnet 10.0.0.1 10010", "{ip}"),
            ("contextCmd", "equipmentgroup set shelf {shelf}", "{group}"),
        ):
            with self.subTest(key=key):
                rep = check(self.tl1_doc({"enabled": "on", key: value}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'saos.{key}' must contain {missing}", rep.errors[0])

    def test_unknown_key_in_the_section_is_rejected(self):
        rep = check(self.tl1_doc({"enabled": "on", "maxTime": 60}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("unknown key 'saos.maxTime'", rep.errors[0])


class MetaswitchTest(unittest.TestCase):
    """craft and cli are read by rConfig Pro V8.5.1+ for protocol metaswitch. rConfig falls back
    to the default for any unusable value without an error, so the validator rejects them. See
    RCO-2439."""

    def metaswitch_doc(self, craft=None, cli=None, connect=None):
        doc = {
            "main": {"name": "Test", "desc": "Test"},
            "connect": {"protocol": "metaswitch", **(connect or {})},
        }
        if craft is not None:
            doc["craft"] = craft
        if cli is not None:
            doc["cli"] = cli
        return doc

    def load(self, name):
        with open(os.path.join(vt.REPO, "metaswitch", name)) as f:
            return yaml.load(f, Loader=vt.RConfigLoader)

    def test_shipped_templates_are_clean_and_carry_every_key(self):
        perimeta = self.load("metaswitch-perimeta-craft-ssh.yml")
        craft_only = self.load("metaswitch-craft-ssh.yml")

        self.assertEqual(check(perimeta).errors, [])
        self.assertEqual(check(craft_only).errors, [])
        self.assertEqual(set(perimeta["craft"]), vt.ALLOWED["craft"])
        self.assertEqual(set(perimeta["cli"]), vt.ALLOWED["cli"])
        self.assertEqual(set(craft_only["craft"]), vt.ALLOWED["craft"])
        self.assertNotIn("cli", craft_only)

    def test_shipped_regexes_keep_their_backslashes(self):
        craft = self.load("metaswitch-craft-ssh.yml")["craft"]

        self.assertEqual(craft["separatorPattern"], r"^-{10,}\s*$")
        self.assertEqual(craft["allowedActionPattern"], r"^(List|Query|Show|Status|Display|View)\b")

    def test_only_main_and_protocol_are_mandatory(self):
        rep = check(self.metaswitch_doc())

        self.assertEqual(rep.errors, [])

    def test_unknown_key_in_craft_is_rejected(self):
        rep = check(self.metaswitch_doc(craft={"menuPrompt": ":", "maxTime": 60}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("unknown key 'craft.maxTime'", rep.errors[0])

    def test_unknown_key_in_cli_is_rejected(self):
        rep = check(self.metaswitch_doc(cli={"enabled": "on", "commitCmd": "commit"}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("unknown key 'cli.commitCmd'", rep.errors[0])

    def test_blocked_labels_must_be_a_list(self):
        rep = check(self.metaswitch_doc(craft={"blockedLabels": "Reboot"}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("'craft.blockedLabels' must be a list", rep.errors[0])

    def test_regex_that_does_not_compile_is_rejected(self):
        for section, key in (("craft", "headerPattern"), ("cli", "nodePattern"), ("cli", "errorPattern")):
            with self.subTest(key=key):
                rep = check(self.metaswitch_doc(**{section: {key: "^[unclosed"}}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'{section}.{key}' does not compile", rep.errors[0])

    def test_strip_line_pattern_items_must_compile(self):
        rep = check(self.metaswitch_doc(craft={"stripLinePatterns": ["^ok$", "(bad"]}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("'craft.stripLinePatterns' item 2 does not compile", rep.errors[0])

    def test_pcre_named_groups_are_accepted(self):
        rep = check(self.metaswitch_doc(cli={"promptPattern": r"(?<host>\w+)(?:\((?<node>[^)]*)\))?#"}))

        self.assertEqual(rep.errors, [])

    def test_empty_error_pattern_is_allowed_but_empty_required_pattern_is_not(self):
        self.assertEqual(check(self.metaswitch_doc(cli={"errorPattern": ""})).errors, [])

        rep = check(self.metaswitch_doc(cli={"nodePattern": ""}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("'cli.nodePattern' must be a non-empty quoted regex", rep.errors[0])

    def test_numbers_must_be_whole_and_in_range(self):
        for key, value, expected in (
            ("timeout", "30", "expected a whole number"),
            ("settleMs", True, "expected a whole number"),
            ("maxRunTime", 30, "clamps it to 60-7200"),
        ):
            with self.subTest(key=key):
                rep = check(self.metaswitch_doc(craft={key: value}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'craft.{key}'", rep.errors[0])
                self.assertIn(expected, rep.errors[0])

    def test_text_keys_must_be_non_empty_strings(self):
        for section, key, value in (("craft", "backKey", 0), ("cli", "pagingCmd", "")):
            with self.subTest(key=key):
                rep = check(self.metaswitch_doc(**{section: {key: value}}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'{section}.{key}' must be a non-empty quoted string", rep.errors[0])

    def test_on_off_and_linebreak_are_restricted(self):
        for section, key, value in (
            ("cli", "enabled", True),
            ("cli", "allowTopLevelShowConfig", "yes"),
            ("craft", "linebreak", "rn"),
        ):
            with self.subTest(key=key):
                rep = check(self.metaswitch_doc(**{section: {key: value}}))

                self.assertEqual(len(rep.errors), 1, rep.errors)
                self.assertIn(f"'{section}.{key}'", rep.errors[0])

    def test_ssh_auth_is_password_or_auto_for_metaswitch_only(self):
        rep = check(self.metaswitch_doc(connect={"sshAuth": "none"}))

        self.assertEqual(len(rep.errors), 1, rep.errors)
        self.assertIn("'connect.sshAuth' is 'none'", rep.errors[0])

        tl1 = {"main": {"name": "T", "desc": "T"}, "connect": {"protocol": "tl1", "port": 22, "timeout": 15, "sshAuth": "none"}}
        self.assertEqual(check(tl1).errors, [])


if __name__ == "__main__":
    unittest.main()
