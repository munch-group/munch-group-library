"""Move an existing repository onto the Copier template (one-time migration).

For a repository that was made from this template before it used Copier,
whether with GitHub's "Use this template" or by forking. After the migration,
the repository updates like any project created with `copier copy`.

How it works: the script finds the template commit the repository started
from (the base), renders the template with the repository's own names, and
commits that render on top of the base. Merging that commit into the
repository then applies exactly the template's changes since the base, and
keeps the repository's own changes. The script resolves the mechanical
conflicts (see resolve_mechanical) and leaves the merge uncommitted, for you
to resolve the rest, run the checks and commit.

Run it from the template repository, in an environment with Copier:

    pixi exec -s python=3.13 -s 'copier>=9.4,<10' python tools/adopt.py <repo>

Options: --data key=value overrides an answer (repeatable), --ref picks the
template version, --base the base commit, --template the template source.
The repository must have a clean working tree.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

TEMPLATE = "gh:munch-group/munch-group-library"
BRANCH = "adopt-copier-template"

# Files earlier template versions shipped and the template no longer does.
# If a repository changed one of them, the template's deletion wins anyway:
# they are generated now, or obsolete.
REMOVED_FROM_TEMPLATE = (
    re.compile(r"^docs/api/"),
    re.compile(r"^docs/_inv/"),
    re.compile(r"^docs/objects\.txt$"),
    re.compile(r"^scripts/rename\.py$"),
    re.compile(r"^scripts/bump_changelog\.py$"),
)

# Files changed on both sides that have a fixed answer: the documentation
# pages are the repository's own; docs/README.md documents the template's
# docs setup, which repositories only changed by renaming.
KEEP_REPOSITORY_VERSION = (re.compile(r"^docs/pages/.*\.ipynb$"),)
TAKE_TEMPLATE_VERSION = (re.compile(r"^docs/README\.md$"),)

PLACEHOLDERS = {"Project description", "Your Name", "your@email.com"}


def run(*cmd: str, cwd: Path | None = None, check: bool = True) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        sys.exit(f"error: {' '.join(cmd)}\n{result.stderr.strip()}")
    return result.stdout.strip()


def git(repo: Path, *args: str, check: bool = True) -> str:
    return run("git", *args, cwd=repo, check=check)


def template_url(src: str) -> str:
    return re.sub(r"^gh:", "https://github.com/", src)


def find_base(repo: Path, template_src: str) -> str:
    """Return the repository commit that equals the template state it started from."""
    git(
        repo,
        "fetch",
        "--quiet",
        template_url(template_src),
        "+main:refs/adopt/template",
    )
    shared = git(repo, "merge-base", "HEAD", "refs/adopt/template", check=False)
    if shared:  # a fork: shared history
        return shared
    # Made with "Use this template": no shared history, but the repository's
    # first commit(s) have the exact file tree of some template commit.
    template_trees = set(git(repo, "log", "--format=%T", "refs/adopt/template").split())
    matches = [
        line.split()[0]
        for line in git(
            repo, "log", "--format=%H %T", "--topo-order", "HEAD"
        ).splitlines()
        if line.split()[1] in template_trees
    ]
    if not matches:
        sys.exit(
            "error: no commit matches a template commit; give the base with --base"
        )
    return matches[0]  # the newest matching commit


def read_answers(repo: Path, base: str) -> dict[str, str]:
    project = tomllib.loads((repo / "pyproject.toml").read_text())["project"]
    author = (project.get("authors") or [{}])[0]
    packages = [
        p.name
        for p in (repo / "src").iterdir()
        if p.is_dir() and (p / "__init__.py").exists()
    ]
    if len(packages) != 1:
        sys.exit(
            f"error: expected one package in src/, found {packages}; use --data package_name=..."
        )
    return {
        "project_name": project["name"],
        "package_name": packages[0],
        "description": project.get("description", ""),
        "author_name": author.get("name", ""),
        "author_email": author.get("email", ""),
        "copyright_year": git(
            repo, "log", "-1", "--format=%ad", "--date=format:%Y", base
        ),
    }


def render(
    template_src: str, ref: str | None, answers: dict[str, str], dest: Path
) -> None:
    cmd = [
        sys.executable,
        "-m",
        "copier",
        "copy",
        "--quiet",
        "--defaults",
        "--skip-tasks",
    ]
    if ref:
        cmd += ["--vcs-ref", ref]
    for key, value in answers.items():
        cmd += ["--data", f"{key}={value}"]
    run(*cmd, template_src, str(dest))


def commit_render(repo: Path, base: str, rendered: Path, version: str) -> str:
    """Commit the render on top of base, keeping base's pixi.lock; return the commit."""
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        git(repo, "worktree", "add", "--quiet", "--detach", str(tree), base)
        try:
            git(tree, "rm", "-rq", ".")
            shutil.copytree(rendered, tree, dirs_exist_ok=True)
            # Each project keeps its own lock. Keeping the base's lock here
            # means the merge leaves the repository's lock alone.
            git(tree, "checkout", base, "--", "pixi.lock", check=False)
            git(tree, "add", "-A")
            git(
                tree,
                "-c",
                "user.name=copier-adopt",
                "-c",
                "user.email=copier-adopt@localhost",
                "commit",
                "--quiet",
                "--no-verify",
                "-m",
                f"Template {version}, rendered for this project",
            )
            return git(tree, "rev-parse", "HEAD")
        finally:
            git(repo, "worktree", "remove", "--force", str(tree))


def resolve_mechanical(repo: Path) -> tuple[list[str], list[str]]:
    """Resolve conflicts that follow fixed rules; return (resolved, remaining)."""
    resolved, remaining = [], []
    for line in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines():
        status, path = line[:2], line[3:]
        if status == "DU":  # the repository deleted it, the template changed it
            git(repo, "rm", "--quiet", "--", path)
            resolved.append(f"{path}: kept deleted")
        elif status == "UD":  # the repository changed it, the template deleted it
            if any(p.search(path) for p in REMOVED_FROM_TEMPLATE):
                git(repo, "rm", "--quiet", "--", path)
                resolved.append(f"{path}: deleted (generated or obsolete now)")
            else:
                git(repo, "add", "--", path)
                resolved.append(f"{path}: kept (the repository's own file)")
        elif (status == "AA" and path.startswith(("src/", "test/", "tests/"))) or (
            status == "UU" and any(p.search(path) for p in KEEP_REPOSITORY_VERSION)
        ):
            git(repo, "checkout", "--ours", "--", path)
            git(repo, "add", "--", path)
            resolved.append(f"{path}: kept the repository's version")
        elif status == "UU" and any(p.search(path) for p in TAKE_TEMPLATE_VERSION):
            git(repo, "checkout", "--theirs", "--", path)
            git(repo, "add", "--", path)
            resolved.append(f"{path}: took the template's version")
        elif status in ("UU", "AA", "AU", "UA", "DD"):
            remaining.append(f"{status} {path}")
    return resolved, remaining


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "repo", type=Path, help="local clone of the repository to migrate"
    )
    parser.add_argument(
        "--template", default=TEMPLATE, help=f"template source (default {TEMPLATE})"
    )
    parser.add_argument("--ref", help="template version (default: the latest release)")
    parser.add_argument("--base", help="base commit (default: found automatically)")
    parser.add_argument(
        "--data",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="override an answer, e.g. --data description='Plots tracks'",
    )
    args = parser.parse_args(argv)

    repo = args.repo.resolve()
    if git(repo, "status", "--porcelain"):
        sys.exit("error: the working tree is not clean")
    if git(repo, "rev-parse", "--verify", "--quiet", BRANCH, check=False):
        sys.exit(f"error: branch {BRANCH} exists already; delete it to start over")

    base = args.base or find_base(repo, args.template)
    answers = read_answers(repo, base)
    for item in args.data:
        key, _, value = item.partition("=")
        answers[key] = value
    placeholders = [k for k, v in answers.items() if v in PLACEHOLDERS or not v]
    if placeholders:
        sys.exit(
            f"error: placeholder or empty answers {placeholders}; set them with --data"
        )

    print(f"base: {git(repo, 'log', '-1', '--format=%h %ad %s', '--date=short', base)}")
    for key, value in answers.items():
        print(f"  {key}: {value}")

    with tempfile.TemporaryDirectory() as tmp:
        rendered = Path(tmp) / "render"
        render(args.template, args.ref, answers, rendered)
        version = re.search(
            r"^_commit: (.+)$", (rendered / ".copier-answers.yml").read_text(), re.M
        )[1]
        commit = commit_render(repo, base, rendered, version)

    git(repo, "switch", "--quiet", "-c", BRANCH)
    git(repo, "merge", "--no-ff", "--no-commit", commit, check=False)
    resolved, remaining = resolve_mechanical(repo)
    git(repo, "update-ref", "-d", "refs/adopt/template", check=False)

    print(f"\nMerged template {version} into branch {BRANCH} (not committed).")
    if resolved:
        print("\nResolved by rule:\n  " + "\n  ".join(resolved))
    added = git(
        repo, "diff", "--cached", "--name-only", "--diff-filter=A", "HEAD"
    ).splitlines()
    if added:
        print("\nNew from the template (check you want them):\n  " + "\n  ".join(added))
    if remaining:
        print("\nResolve by hand:\n  " + "\n  ".join(remaining))
    print(
        "\nThen: pixi install && pixi run lint && pixi run test && pixi run docs, and commit."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
