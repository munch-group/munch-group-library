# munch-group-library

The munch-group Copier template for Python libraries. Everything under
`project/` is the template; `copier.yml`, `README.md` and `tools/` at the top
level are for the template itself. See README.md for how the template is used,
updated, released (`tools/release.sh`) and how repositories are migrated
(`tools/adopt.py`).

Never `git push` branches or tags, and never create releases: Kasper does
that. Give the commands instead.

## Releases and shared conventions

Releases work as in munch-group-tool (see its CLAUDE.md, "Releases"): the
template's version is in `VERSION`, a project's in `pyproject.toml`
(`[project] version`, which also feeds the conda recipe); `tools/release.sh`
and `pixi run release` commit it, and the release job after the tests tags
it. In projects the job creates the tag with `TEMPLATE_UPDATE_TOKEN`, so
that the tag starts the PyPI and conda workflows. Projects write release
candidates `X.Y.Z.rcN` (the tag patterns accept `rcN` too).

Shared with munch-group-tool, identical (Template CI's `shared-files` job
compares them with munch-group-tool's main): `project/tools/release.sh`,
`release-check.sh`, `publish-release.sh`, `git-commit.sh` and
`project/.github/workflows/template-update.yml`. Task names mean the same in
all templates: `test`, `lint`, `format`, `docs` (API reference and site),
`notebooks` (re-run the doc notebooks), `commit`, `release-check` (here:
lint and test), `release`. Docs deploy to Pages from Actions artifacts.

## Migrating the remaining repositories

Status on 2026-12-13: template v1.0.0 is tagged and main is pushed. The pilot,
slurm-code, is pull request munch-group/slurm-code#1 (branch
`adopt-copier-template`); CI passes. Its commit messages show how a finished
migration looks.

To continue, paste this prompt:

> Migrate the next munch-group repositories to the Copier template with
> `tools/adopt.py`, following "Migrating the remaining repositories" in
> CLAUDE.md. Do: <repos, or "all remaining">.

### Repositories

Chosen for migration, still to do, most active first:

- crossrepo, vscodenb, im-course-tools
- sandbox-widget, im-pytest, snippet-cast, steps-widget
- tspaint, turtle-widget, codelens-widget, arg-dashboard
- forks: walls, pd-lfs
- itrails-workflow: probably skip. It has become a gwf workflow project with
  no pyproject.toml, so the library template does not fit. Ask Kasper to
  confirm before skipping or migrating it.

Not chosen, leave alone: munch-group-project, chrom-tracks. Do not archive
anything.

Before starting, check what happened to slurm-code#1 (merged? review
comments?) and whether a newer template tag than v1.0.0 exists. Carry any
lessons from either into the remaining repositories.

### Procedure for each repository

1. Work in a fresh clone or worktree of the repository's default branch, never
   in an existing checkout Kasper uses. For example, im-course-tools has a
   local clone in ~/im-course-tools that is on another branch (`uv`); leave
   it alone. If a repository has open branches that will touch the same files,
   mention them.
2. Run `pixi exec -s python=3.13 -s 'copier>=9.4,<10' python tools/adopt.py
   <clone>`. It finds the template commit the repository started from, renders
   v1.0.0 with the repository's names, and merges that into the branch
   `adopt-copier-template` without committing. For placeholder metadata, pass
   `--data description="<the GitHub description>"` and `--data
   author_name="Kasper Munch"`; take the email from Kasper's other repos.
3. Resolve the files it lists, following the slurm-code decisions:
   - Take the template's version of `.github/workflows/conda-release.yml` and
     `conda-build/meta.yaml` (the recipe reads entry points from
     `[project.scripts]` and builds the checked-out tree).
   - `pyproject.toml`: the template's structure, licence fields and tool
     config, with the repository's version, description, dependencies, entry
     points and package data. Python >= 3.11. Drop the old `init` and
     `install-dev` pixi tasks. MIT licence everywhere.
   - `README.md`: the template's README, keeping the repository's own content
     (usage, notes, wish lists) under suitable headings.
   - `docs/_quarto.yml`: keep the repository's site structure. If its API
     reference is switched off, remove `api/_sidebar.yml` from
     `metadata-files`.
   - Delete the template's example module, its test stub
     (`test/test_modulename.py`) and example pages unless the repository uses
     them.
4. Run `pixi install` (which updates pixi.lock), then `pixi run lint`, `pixi
   run test` and `pixi run docs`. Also run the tests the way the CI matrix does:
   a plain pip install with the test extras on Python 3.11 and 3.14, using uv.
   Commit the merge with a message like slurm-code's. Put fixes in separate
   commits:
   - code that never passed lint: first `pixi run ruff check --fix .`, then
     `pixi run ruff check --add-noqa .`;
   - tests that were already broken on main: fix them only if the fix is
     small and obvious, otherwise report them;
   - pre-existing flaky tests: report them, don't hide them.
5. Check the build: `uv build` the wheel and inspect its metadata, entry
   points and package data. Render the conda recipe only, with the render API
   or `--no-anaconda-upload`, because `~/.condarc` has `anaconda_upload: true`.
6. Do not push. Report per repository: what was kept, what changed, the check
   results, and the commands to push the branch and open the pull request
   (`git push -u origin adopt-copier-template`, then `gh pr create --fill`).

Work through the repositories one at a time, and finish each before starting
the next. Kasper decides whether to use sub-agents for this.

### Known per-repository notes

From a trial run of adopt.py: every base was found automatically. Typically
README, meta.yaml, _quarto.yml, pyproject.toml and conda-release.yml need
resolving by hand. vscodenb has the most conflicts (12).
