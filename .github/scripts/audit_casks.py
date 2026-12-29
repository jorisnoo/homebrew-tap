"""Run the full Homebrew audit, allowing only unrelated newer tags on PRs."""

import os
import re
import subprocess
import sys
from pathlib import Path


SUMMARY = "::error::1 problem in 1 cask detected."
# On Linux, Homebrew silently skips macOS casks unless a macOS version is named.
PLATFORM = ["--os=tahoe", "--arch=arm"]
# These audits open the disk image, which only works on a Mac. See RELEASING.md.
MAC_ONLY = "--except=artifact_case,min_os,rosetta"


def newer_tag_only(result, cask):
    # Homebrew also calls livecheck from hosting_with_livecheck, so excluding
    # livecheck_version would still fail. Require exactly one reported problem.
    errors = [line for line in result.stderr.splitlines() if line.startswith("::error")]
    if result.returncode != 1 or errors != [SUMMARY]:
        return False
    lines = result.stdout.splitlines()
    if len(lines) < 2 or lines[-2] != cask:
        return False
    version = r"([0-9]+\.[0-9]+\.[0-9]+)"
    match = re.fullmatch(
        rf"  \* Version '{version}' differs from '{version}' retrieved by livecheck\.", lines[-1]
    )
    if not match:
        return False
    current, latest = (tuple(map(int, value.split("."))) for value in match.groups())
    return latest > current


def main():
    files = sorted(Path("Casks").glob("*.rb"))
    if not files:
        sys.exit("No casks found")
    unchanged = set()
    if os.environ["GITHUB_EVENT_NAME"] == "pull_request":
        base = os.environ["PR_BASE_SHA"]
        if not re.fullmatch("[0-9a-f]{40}", base):
            sys.exit("Missing or invalid PR base")
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--", "Casks/"]
        ).split(b"\0")
        unchanged = {path for path in files if os.fsencode(path) not in changed}

    casks = []
    failed = False
    for path in files:
        cask = f"jorisnoo/tap/{path.stem}"
        casks.append(cask)
        result = subprocess.run(
            ["brew", "audit", "--cask", "--strict", "--online", *PLATFORM, MAC_ONLY, cask],
            capture_output=True, text=True,
        )
        print(result.stdout, end="")
        if path in unchanged and newer_tag_only(result, cask):
            warning = f"::warning::{cask} is unchanged and has a newer upstream tag."
            print(result.stderr.replace(SUMMARY, warning), end="", file=sys.stderr)
        else:
            print(result.stderr, end="", file=sys.stderr)
            failed |= result.returncode != 0
    if failed:
        sys.exit(1)
    subprocess.run(["brew", "fetch", "--cask", *PLATFORM, *casks], check=True)


if __name__ == "__main__":
    main()
