"""Every new value-taking CLI option requires a routing-policy disposition."""
import re
import subprocess
import unittest

from omp_strata.layout import Layout
from omp_strata.ompcfg import FORBIDDEN_OMP_OPTIONS, LauncherError, isolated_env, omp_argv
import tests.mock.test_remote_client as fixtures


class RemoteCliPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.RemoteClientTests.setUpClass()

    def test_native_parser_rejects_glued_clustered_and_abbreviated_policy_options(self):
        f = fixtures.RemoteClientTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        environment = isolated_env(Layout(f.root, f.profile), api_key=f.key)
        help_result = subprocess.run([str(f.binary), "--help"], stdin=subprocess.DEVNULL, capture_output=True,
                                     text=True, timeout=20, cwd=f.root, env=environment)
        self.assertEqual(0, help_result.returncode)
        known = set(re.findall(r"--[\w-]+", help_result.stdout)) | FORBIDDEN_OMP_OPTIONS
        prefixes = {"--ext", "--extens", "--mod", "--prof"}
        for option in FORBIDDEN_OMP_OPTIONS:
            if not option.startswith("--"):
                continue
            prefix = option[:-1]
            while prefix in known:
                prefix = prefix[:-1]
            prefixes.add(prefix)
        value = str(f.root / "untrusted-extension.js")
        probes = []
        for option in sorted(FORBIDDEN_OMP_OPTIONS):
            if not option.startswith("--"):
                probes.extend([[option + value], ["-p" + option[1:], value]])
        probes.extend([prefix, value] for prefix in sorted(prefixes))
        probes.extend([prefix + "=" + value] for prefix in sorted(prefixes))
        for arguments in probes:
            with self.subTest(arguments=arguments):
                result = subprocess.run([str(f.binary), *arguments, "-p", "--max-time", "2s", "fixture"],
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10,
                                        cwd=f.root, env=environment)
                self.assertEqual(2, result.returncode, "the native parser must reject rather than interpret the policy escape")
                self.assertIn("unknown flag", (result.stdout + result.stderr).lower())

    def test_pinned_help_has_no_unreviewed_value_option_or_short_alias(self):
        f = fixtures.RemoteClientTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        layout = Layout(f.root, f.profile)
        result = subprocess.run([str(f.binary), "--help"], stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, timeout=20, env=isolated_env(layout, api_key=f.key))
        self.assertEqual(0, result.returncode, result.stderr)
        # These affect prompts, trusted workspace/storage, display, effort, approval or spend thresholds;
        # none chooses a provider/model/config or explicitly loads code extensions.
        # --restore (18.10.3+) resumes a session as --resume does, then continues its unfinished turn and subagents.
        # --warn-cost/--max-cost (18.13+) parse USD thresholds and override session cost gates at runtime only
        # (v18.13.2 cli/flag-tables.ts and main.ts); they cannot change routing, credentials or discovery.
        # --spinner-interval/--max-fps/--motion (18.17+) are ephemeral tui.spinnerInterval/maxFps/motion overrides
        # for this run (v18.18.3 cli/args.ts:98-103, cli/flag-tables.ts:193-213): display only.
        # 18.18.3's --strip/--strip-after-days belong only to `omp gc`, not this root argv surface.
        # 19.0.0 adds --no-judge, --no-spotlight and --offline; none takes a value or selects a new provider.
        # 19.3.0's --prepaint changes display only.
        # 19.4.x adds rule scoping, a session ID and MCP narrowing, not routing overrides.
        allowed = {"--goal", "--system-prompt", "--system-prompt-template", "--append-system-prompt",
                   "--cwd", "--mode", "--add-dir", "-r", "--resume", "--restore", "--session-dir", "--tools",
                   "--thinking", "--service-tier", "--export", "--max-time", "--approval-mode",
                   "--warn-cost", "--max-cost", "--spinner-interval", "--max-fps", "--motion",
                   "--prepaint", "--agent-name", "--session-id", "--only-mcp"}
        pattern = re.compile(r"^\s*((?:--[\w-]+|-[A-Za-z])(?:,\s*(?:--[\w-]+|-[A-Za-z]))*)"
                             r"(?:=|\s+)(<[^>]+>|\[[^]]+\])\s*(.*)$")
        seen, unreviewed = set(), []
        for line in result.stdout.splitlines():
            match = pattern.match(line)
            if not match:
                continue
            flags = re.findall(r"--[\w-]+|-[A-Za-z]", match[1])
            for flag in flags:
                seen.add(flag)
                try:
                    omp_argv(layout, extra=[flag, "fixture"], binary=f.binary)
                except LauncherError:
                    continue
                if flag not in allowed:
                    unreviewed.append(flag + ": " + match[3])
        self.assertLessEqual({"--model", "--profile", "--extension", "-e"}, seen,
                             "the help parser must see the pinned routing options and short aliases")
        self.assertTrue(seen.isdisjoint({"--strip", "--strip-after-days"}),
                        "gc's subcommand-only flags must not enter the root launcher surface")
        self.assertEqual([], unreviewed, "new value-taking flags need an explicit launcher-policy review")


if __name__ == "__main__":
    unittest.main()
