import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".github/scripts"))
import audit_casks


GDS = "jorisnoo/tap/gds-fm"
HARVIE = "jorisnoo/tap/harvie"
EXPORTER = "jorisnoo/tap/real-exporter"
CASKS = [GDS, HARVIE, EXPORTER]
PLATFORM = ["--os=tahoe", "--arch=arm"]
AUDIT = ["brew", "audit", "--cask", "--strict", "--online", *PLATFORM, "--except=artifact_case,min_os,rosetta"]


def mismatch(cask, current, latest):
    message = f"Version '{current}' differs from '{latest}' retrieved by livecheck."
    return subprocess.CompletedProcess(
        AUDIT + [cask], 1, f"audit for {cask.split('/')[-1]}: failed\n - {message}\n{cask}\n  * {message}\n",
        "::error::1 problem in 1 cask detected.\n",
    )


class CaskAudit(unittest.TestCase):
    def check_audit(self, changed, failures, *, event="pull_request", passes=True):
        def brew(command, **kwargs):
            return failures.get(command[-1], subprocess.CompletedProcess(command, 0, "", ""))

        paths = [Path("Casks", name.split("/")[-1] + ".rb") for name in CASKS]
        diff = b"".join(os.fsencode(path) + b"\0" for name, path in zip(CASKS, paths) if name in changed)
        env = {"GITHUB_EVENT_NAME": event, "PR_BASE_SHA": "a" * 40}
        with patch.dict(os.environ, env), patch.object(Path, "glob", return_value=paths), \
                patch("subprocess.check_output", return_value=diff) as git, \
                patch("subprocess.run", side_effect=brew) as run, \
                patch("sys.stdout", io.StringIO()), patch("sys.stderr", io.StringIO()) as stderr:
            if passes:
                audit_casks.main()
                self.assertEqual(stderr.getvalue().count("::warning::"), len(failures))
                self.assertNotIn("::error::", stderr.getvalue())
            else:
                with self.assertRaises(SystemExit):
                    audit_casks.main()
            if event == "pull_request":
                git.assert_called_once_with([
                    "git", "diff", "--name-only", "--no-renames", "-z", "a" * 40, "HEAD", "--", "Casks/"
                ])
            else:
                git.assert_not_called()
            expected = [call(AUDIT + [name], capture_output=True, text=True) for name in CASKS]
            if passes:
                expected.append(call(["brew", "fetch", "--cask", *PLATFORM, *CASKS], check=True))
            self.assertEqual(run.call_args_list, expected)

    def test_overlapping_releases_and_unrelated_pr(self):
        gds = mismatch(GDS, "0.2.9", "0.2.10")
        harvie = mismatch(HARVIE, "0.9.0", "0.10.0")
        self.check_audit([GDS], {HARVIE: harvie})
        self.check_audit([HARVIE], {GDS: gds})
        self.check_audit([], {GDS: gds, HARVIE: harvie})

    def test_stalled_build(self):
        failures = {HARVIE: mismatch(HARVIE, "0.9.0", "0.10.0")}
        self.check_audit([EXPORTER], failures)
        self.check_audit([], failures)

    def test_changed_casks_and_main_remain_strict(self):
        failures = {HARVIE: mismatch(HARVIE, "0.9.0", "0.10.0")}
        self.check_audit([GDS, HARVIE], failures, passes=False)
        self.check_audit([], failures, event="push", passes=False)

    def test_other_failures_block_even_on_unchanged_casks(self):
        mixed = mismatch(HARVIE, "0.9.0", "0.10.0")
        mixed.stdout = mixed.stdout.replace("  * Version", "  * Invalid signature\n  * Version")
        mixed.stderr = "::error::2 problems in 1 cask detected.\n"
        for failure in (mixed, mismatch(HARVIE, "0.9.0", ""), mismatch(HARVIE, "0.9.0", "0.8.0"),
                        subprocess.CompletedProcess([], 1, "", "audit failed")):
            with self.subTest(failure=failure):
                self.check_audit([GDS], {HARVIE: failure}, passes=False)

    def test_missing_base_blocks_pr(self):
        with patch.dict(os.environ, GITHUB_EVENT_NAME="pull_request", PR_BASE_SHA=""):
            with self.assertRaisesRegex(SystemExit, "base"):
                audit_casks.main()
