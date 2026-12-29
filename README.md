# munch-group library template

A [Copier](https://copier.readthedocs.io) template for munch-group Python
libraries: packages that others install with pixi, conda or pip. (For an
analysis project, use
[munch-group-project](https://github.com/munch-group/munch-group-project);
for a gwf workflow that projects reuse,
[munch-group-tool](https://github.com/munch-group/munch-group-tool).) A new
library gets:

- packaging with pixi, setuptools and `src/` layout, MIT licence;
- tests (pytest) and linting (ruff), run by CI on Python 3.11–3.14;
- releases to PyPI (Trusted Publishing) and to the munch-group conda channel:
  `pixi run release minor` commits the new version, and pushing `main` makes
  CI tag it once the tests pass, which starts the package builds;
- a Quarto documentation site with an API reference, deployed to GitHub Pages
  from Actions;
- the same pixi tasks as the other munch-group templates (`test`, `lint`,
  `format`, `docs`, `notebooks`, `commit`, `release-check`, `release`);
- a Claude Code review kit (`/review`, `/review-apply`) and a devcontainer;
- a weekly workflow that opens a pull request when the template has a new
  release.

The project files are in [`project/`](project/); `copier.yml` holds the
questions. Everything else in this repository is about the template itself.

## Create a library

In the folder that should hold it, on the cluster or your own computer:

```bash
pixi exec --spec "copier>=9.4,<10" copier copy gh:munch-group/munch-group-library my-lib
cd my-lib
git init -b main
pixi install                # creates pixi.lock, which CI requires
pixi run test
git add -A && git commit -m "Create my-lib from template"
gh repo create munch-group/my-lib --public --source . --push
```

Copier asks for the project name (the name on GitHub, PyPI and conda;
lowercase letters, digits and hyphens; defaults to the folder name), the
package name (what Python imports; defaults to the project name with
underscores), a one-line description, your name and email, and the copyright
year. Check first that the name is free on [PyPI](https://pypi.org).

In a walls box, create the repository outside the box (`gh repo create
munch-group/my-lib --public`), then inside: `git remote add origin
https://github.com/munch-group/my-lib.git`, and outside: `walls push --setup
https://github.com/munch-group/my-lib.git` and `walls push main`. A box that
cannot reach GitHub can use a local checkout of the template (see
[Updating libraries](#updating-libraries)).

Then, once, on GitHub and PyPI:

1. **Pages**: Settings → Pages → Source: "GitHub Actions" (or
   `gh api -X POST repos/munch-group/my-lib/pages -f build_type=workflow`).
   "Render and Publish" deploys the site from a workflow artifact; there is
   no `gh-pages` branch. Its runs fail until this is set: rerun it then.
2. **PyPI**: add a Trusted Publisher for the repository and the
   `pypi-release.yml` workflow on pypi.org (a "pending" one, as the package
   does not exist yet).
3. **Conda**: the `ANACONDA_TOKEN` secret, if it is not an org secret already.
4. **Template updates and releases**: the `TEMPLATE_UPDATE_TOKEN` org secret
   must be available to the repository (see
   [Updating libraries](#updating-libraries)). The release job also uses it to
   create the tag: tags made with the default token do not start other
   workflows, and the tag must start the PyPI and conda builds.

### Replace the example code

The new library has one example module, so that everything works from the
start. Replace:

- `src/my_lib/modulename.py` and its tests in `test/test_modulename.py`, and
  the names that `src/my_lib/__init__.py` imports;
- the command under `[project.scripts]` in `pyproject.toml` (or delete it, if
  the library has no command-line program);
- the `sections` under `quartodoc` in `docs/_quarto.yml`: they list the
  functions in the API reference, which is made from their docstrings;
- the pages `docs/pages/overview.ipynb` (the site's front page) and
  `docs/pages/example.ipynb`.

Packages that the library imports go in `dependencies` under `[project]` in
`pyproject.toml`, from where both pip and the conda recipe take them; then run
`pixi install` and commit `pixi.lock` too. `pixi add NAME` only adds to the
development environment. If a package has another name on conda than on PyPI,
edit `conda-build/meta.yaml`.

### Work on it

| Task | Command |
|:---|:---|
| Run the tests | `pixi run test` |
| Check code | `pixi run lint` (and `pixi run format`) |
| Rerun the documentation notebooks | `pixi run notebooks` (the site shows their saved outputs) |
| Render the site | `pixi run docs` (see `docs/_build/index.html`) |
| Review code with Claude Code | `/review FILE`, then `/review-apply` (see `review-kit/USAGE.md`) |
| Commit | `git add ...` then `pixi run commit` (a message written by Claude) or `git commit` |
| Release | `pixi run release minor` (or `major`, `patch`, an exact version; `--dry-run` only shows the version), then push `main` |

`pixi run release` checks that `main` is clean, runs lint and tests in a fresh
clone, and commits the new version in `pyproject.toml`. Pushing `main` then
makes CI tag it and create the GitHub release once the tests pass, and the tag
starts the PyPI and conda builds. Do not edit the version or push tags by hand.

## Moving an existing repository onto the template

For a repository made with "Use this template", or forked from this
repository, before it used Copier. This is done once; afterwards it updates
like any other. Everything happens on a branch, so nothing is lost.

**1. Merge the template in.** `tools/adopt.py`, run from a checkout of this
repository, renders the template with the repository's own names and merges it
into a new branch, `adopt-copier-template`, as the changes since the template
commit the repository started from. Use a fresh clone:

```bash
gh repo clone munch-group/my-lib /tmp/my-lib
pixi exec -s python=3.13 -s 'copier>=9.4,<10' python tools/adopt.py /tmp/my-lib
```

- It stops at placeholder metadata ("Project description", "Your Name");
  replace it with `--data description="..."`, `--data author_name="..."` and
  `--data author_email=...`.
- `--ref vX.Y.Z` picks another template version than the newest, and
  `--base COMMIT` gives the starting commit if it is not found.
- In a walls box, set the variables under
  [Updating libraries](#updating-libraries), and map the URL without `.git`
  too: `GIT_CONFIG_COUNT=2`, `GIT_CONFIG_KEY_1` the same as
  `GIT_CONFIG_KEY_0`, and
  `GIT_CONFIG_VALUE_1=https://github.com/munch-group/munch-group-library`.

**2. Resolve the rest.** The script resolves the conflicts that follow fixed
rules (files the repository deleted stay deleted; files that are generated now
are deleted; the repository's own code and documentation pages win), leaves
the merge uncommitted and lists the files to resolve by hand.

| Take the template's | Keep the repository's | Merge by hand |
|:---|:---|:---|
| `.github/workflows/`, `conda-build/meta.yaml`, `tools/`, `docs/README.md` | `src/`, `test/`, `docs/pages/`, `pixi.lock` (updated by `pixi install`) | `pyproject.toml`, `README.md`, `docs/_quarto.yml` |

- `pyproject.toml`: the template's structure, licence fields, tasks and tool
  settings, with the repository's version, description, dependencies, entry
  points and package data. Python 3.11 or newer. Drop the old `init` and
  `install-dev` tasks.
- `README.md`: the template's, with the repository's own content (usage,
  notes) under suitable headings.
- `docs/_quarto.yml`: keep the repository's site structure. If it has no API
  reference, remove `api/_sidebar.yml` from `metadata-files`.
- `conda-build/meta.yaml`: the template's reads the version, dependencies and
  entry points from `pyproject.toml`; add back only what it cannot find there.
- Delete the template's example module, its test and the example pages, unless
  the repository uses them.

**3. Check and commit:** `pixi install`, `pixi run lint`, `pixi run test` and
`pixi run docs`, then commit the merge, including `.copier-answers.yml` and
`pixi.lock`. Expect the checks to find problems the repository already had,
because before the migration CI neither linted nor tested it. Fix them in
separate commits:

- Lint errors in code that was never linted. `pixi run ruff check --fix .`
  fixes most of them; `pixi run ruff check --add-noqa .` marks the rest, to
  clean up later.
- Tests that fail on the repository's main branch too.
- Tests that fail only on some Python versions: CI also tests a plain pip
  install on Python 3.11–3.14.

**4. Push the branch and open a pull request:**

```bash
git push -u origin adopt-copier-template
gh pr create --fill
```

Once it is merged, go through the settings on GitHub and PyPI under
[Create a library](#create-a-library). The `gh-pages` branch can be deleted
when the site deploys from Actions.

## Updating libraries

The template is versioned with git tags (`v1.0.0`, `v1.1.0`, ...). Each
project records the version it was made from or last updated to in
`.copier-answers.yml`.

The project's "Template update" workflow checks every Monday for a newer
release and opens a pull request named "Update from template vX.Y.Z". Copier
merges the template's changes into the project's own: where both changed the
same lines, the pull request has conflict markers (`<<<<<<< before updating`
/ `>>>>>>> after updating`) to resolve on its branch. To update by hand:

```bash
pixi exec --spec "copier>=9.4,<10" copier update --defaults   # needs a clean working tree
pixi install && pixi run lint && pixi run test
git commit -am "Update from template"
```

In a walls box, which cannot reach the template on GitHub, point its URL at a
local checkout:

```bash
GIT_CONFIG_COUNT=1 \
  GIT_CONFIG_KEY_0=url.$HOME/path/to/munch-group-library/.git.insteadOf \
  GIT_CONFIG_VALUE_0=https://github.com/munch-group/munch-group-library.git \
  pixi exec --spec "copier>=9.4,<10" copier update --defaults
```

The same variables make `copier copy gh:munch-group/munch-group-library` work
in a box (the URL must end in `.git` as above). Copier uses the newest release
tag in the checkout, so fetch the tags outside the box first (`git fetch
--tags`).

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
  `[% if ... %]`, because the project files use <code>&#123;&#123; &#125;&#125;</code> themselves (conda
  recipe, GitHub Actions, pixi tasks, Quarto).
- Do not add generated files (`pixi.lock`, `docs/api/`, `docs/objects.txt`):
  projects generate their own.
- Keep changes to lines projects usually edit (`pyproject.toml` dependencies,
  the README) small: every such change is a likely conflict in every project.

## Testing the template

Render the working tree, uncommitted changes included, and test it:

```bash
pixi exec copier copy --vcs-ref HEAD --defaults \
    --data author_name=Test --data author_email=test@example.com . _render/demo-lib
cd _render/demo-lib && git init -q && pixi install && pixi run lint && pixi run test && pixi run docs
```

`pixi run docs` downloads the cross-reference inventories listed in
`docs/_quarto.yml` (docs.python.org, numpy.org, ...), so it stops in a walls
box that cannot reach those hosts. `cd docs && pixi run quarto render` after
it renders the site without them.

The "Template CI" workflow does the same on every pull request, and every
Monday, so that breakage from new package releases shows up here before it
does in projects.

## Releasing the template

In your checkout of `main`, with everything committed:

```bash
tools/release.sh minor --dry-run   # show the version it would release
tools/release.sh minor             # or major, patch, an exact version; --pre for an rc
walls push main                    # git push, if no walls box ever ran in this folder
```

`tools/release.sh` needs no network: it writes the new version to `VERSION`
and commits it as "Release vX.Y.Z". When that commit reaches GitHub,
Template CI's release job (`project/tools/publish-release.sh`) waits for the
render test to pass and creates the tag and the GitHub release; it does
nothing on pushes where `VERSION` is released already. Projects pick the
release up at their next weekly template update. Release candidates
(`--pre`, e.g. `v1.3.0rc1`) reach no project unless asked for:
`copier update --vcs-ref v1.3.0rc1`. Projects release the same way, with
the version in their `pyproject.toml` (`pixi run release minor`).

Use a minor version for ordinary changes, and a major version when projects
need manual work beyond resolving conflicts (say what in the tag message).
Tags must be versions: Copier uses the highest version tag as the latest
release. (The `v0.1.x` tags are from before the template used Copier.)

## Shared with the other templates

`project/tools/release.sh`, `release-check.sh`, `publish-release.sh`,
`git-commit.sh` and `project/.github/workflows/template-update.yml` are the
same files as munch-group-tool's and munch-group-project's. Change them in
munch-group-tool and copy them here: Template CI's `shared-files` job fails
until they match. The pixi task names also mean the same in all three.
