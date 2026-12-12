# munch-group library template

A [Copier](https://copier.readthedocs.io) template for munch-group Python
libraries. A new project gets:

- packaging with pixi, setuptools and `src/` layout, MIT licence;
- tests (pytest) and linting (ruff), run by CI on Python 3.11–3.14;
- releases to PyPI (Trusted Publishing) and to the munch-group conda channel;
- a Quarto documentation site with an API reference, published to GitHub Pages;
- a Claude Code review kit (`/review`, `/review-apply`) and a devcontainer;
- a weekly workflow that opens a pull request when the template has a new
  release.

The project files are in [`project/`](project/); `copier.yml` holds the
questions. Everything else in this repository is about the template itself.

## Create a project

```bash
pixi exec copier copy gh:munch-group/munch-group-library my-lib
cd my-lib
git init -b main
pixi install                # creates pixi.lock, which CI requires
pixi run test
git add -A && git commit -m "Create my-lib from template"
gh repo create munch-group/my-lib --public --source . --push
```

Copier asks for the project name (defaults to the folder name), package name,
description, author and copyright year. Then, once, on GitHub:

1. **Pages**: Settings → Pages → deploy from the `gh-pages` branch (created by
   the first run of "Render and Publish").
2. **PyPI**: add a Trusted Publisher for the repository and the
   `pypi-release.yml` workflow on pypi.org.
3. **Conda**: the `ANACONDA_TOKEN` secret, if it is not an org secret already.
4. **Template updates**: the `TEMPLATE_UPDATE_TOKEN` org secret must be
   available to the repository (see [Updating projects](#updating-projects)).

## Updating projects

The template is versioned with git tags (`v1.0.0`, `v1.1.0`, ...). Each
project records the version it was made from or last updated to in
`.copier-answers.yml`.

The project's "Template update" workflow checks every Monday for a newer
release and opens a pull request named "Update from template vX.Y.Z". Copier
merges the template's changes into the project's own: where both changed the
same lines, the pull request has conflict markers (`<<<<<<< before updating`
/ `>>>>>>> after updating`) to resolve on its branch. To update by hand:

```bash
pixi exec copier update     # needs a clean working tree
pixi install && pixi run lint && pixi run test
git commit -am "Update from template"
```

`TEMPLATE_UPDATE_TOKEN` is an org secret holding a fine-grained personal
access token (or a GitHub App token) with access to the project repositories
and these permissions: Contents, Pull requests and Workflows, all read and
write. The default `GITHUB_TOKEN` cannot be used: it may not change files in
`.github/workflows/`, and pull requests it opens do not start CI. Fine-grained
tokens expire, so renew it before its expiry date.

## Changing the template

- Edit files under `project/`. Files ending in `.jinja` are rendered, with
  the suffix removed; all other files are copied as they are. File and folder
  names are rendered too (`src/[[ package_name ]]`).
- Template variables use square brackets, `[[ project_name ]]` and
  `[% if ... %]`, because the project files use `{{ }}` themselves (conda
  recipe, GitHub Actions, pixi tasks, Quarto).
- Do not add generated files (`pixi.lock`, `docs/api/`, `docs/objects.txt`):
  projects generate their own.
- Keep changes to lines projects usually edit (`pyproject.toml` dependencies,
  the README) small: every such change is a likely conflict in every project.

Render the working tree, uncommitted changes included, and test it:

```bash
pixi exec copier copy --vcs-ref HEAD --defaults \
    --data author_name=Test --data author_email=test@example.com . _render/demo-lib
cd _render/demo-lib && git init -q && pixi install && pixi run lint && pixi run test && pixi run api
```

The "Template CI" workflow does the same on every pull request, and every
Monday, so that breakage from new package releases shows up here before it
does in projects.

## Releasing the template

Merge to `main` and push it. Once "Template CI" has passed on it, release:

```bash
tools/release.sh minor --dry-run   # check, and show the version it would release
tools/release.sh minor             # or major, patch, an exact version; --pre for an rc
```

The script checks that `main` is clean, pushed and passed CI, then creates
a GitHub release, and with it the version tag, at the tip of `main` on
GitHub. Projects pick the release up at their next weekly template update.
Release candidates (`--pre`, e.g. `v1.3.0rc1`) reach no project unless asked
for: `copier update --vcs-ref v1.3.0rc1`.

Use a minor version for ordinary changes, and a major version when projects
need manual work beyond resolving conflicts (say what in the tag message).
Tags must be versions: Copier uses the highest version tag as the latest
release. (The `v0.1.x` tags are from before the template used Copier.)

## Moving an existing repository onto the template

Repositories made with "Use this template", or forked from this repository,
before it used Copier can be migrated once. `tools/adopt.py` renders the
template with the repository's own names and merges it into a new branch,
`adopt-copier-template`, as the changes since the template commit the
repository started from:

```bash
gh repo clone munch-group/my-lib /tmp/my-lib
pixi exec -s python=3.13 -s 'copier>=9.4,<10' python tools/adopt.py /tmp/my-lib
```

It resolves the conflicts that follow fixed rules (files the repository
deleted stay deleted; files that are generated now are deleted; the
repository's own code wins) and lists the rest. Resolve those, then run
`pixi install`, `pixi run lint`, `pixi run test` and `pixi run api`, commit,
push the branch and open a pull request. Placeholder metadata ("Project
description", "Your Name") must be replaced with `--data key=value`.

Expect the checks to find problems the repository already had, because
before the migration CI neither linted nor tested it:

- Lint errors in code that was never linted. `pixi run ruff check --fix .`
  fixes most of them; `pixi run ruff check --add-noqa .` marks the rest, to
  clean up later.
- Tests that fail on the repository's main branch too.
- A docs site that needs files the repository no longer has, now that the
  API reference is generated (e.g. `api/_sidebar.yml` in `metadata-files`).
