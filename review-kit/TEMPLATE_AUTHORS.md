# Maintaining review-kit in a template

This guide is for maintainers of a template repository that ships the kit.
To **use** the kit, see `USAGE.md`.

---

## What ships

```
.claude/
├── agents/
│   ├── code-python-reviewer.md
│   └── code-api-consistency-reviewer.md
└── commands/
    ├── review.md
    └── review-apply.md
review-kit/            (documentation)
```

and this line in `.gitignore`:

```
.claude/review-reports/
```

The ignore rule matters: `/review-apply` requires a clean working tree, and
untracked reports and progress files would make it dirty.

The kit has no placeholders and no setup step. The files are identical in
every repository made from the template, so improvements to the kit can be
merged into forks with `git merge upstream/main` without conflicts (as long
as a fork hasn't edited the same files).

---

## Adapting the kit

### Test and lint commands

They are set in the **Configuration** section of
`.claude/commands/review-apply.md` (`pixi run test` and `pixi run lint`).
Change them there if your template uses other commands.

Do **not** remove the test gate: the safety of Part 2 depends on it. And
make sure the template ships real tests of its example code, so the first
`/review-apply` in a new fork has something to check against.

### Severity rubric and checks

Each reviewer's `## What to check` and `## Severity rubric` sections are
plain markdown. Edit them to suit your codebase. The orchestrator does not
depend on their content, only on the finding format:

```
[🔴|🟡|🟢] <short title> — <path>:<line>
Problem: ...
Suggestion: ...
```

### Adding a reviewer

1. Create `.claude/agents/code-<name>-reviewer.md` with this frontmatter:
   ```
   ---
   name: code-<name>-reviewer
   description: "Review-kit specialist, run by /review. Reviews <what> in the file named in its task. Read-only; reports findings in a fixed format."
   tools: Glob, Grep, Read
   model: sonnet
   ---
   ```
2. Have it review the file (and optional scope) named in its task prompt,
   and report findings in the format above, ending with a cross-cutting
   themes section.
3. `/review` runs every `code-*-reviewer.md` it finds, with `<name>` as the
   tag and its upper-cased first word as the ID prefix. Add a row to the
   table in `.claude/commands/review.md` if you want a different tag or
   prefix.
4. Document the tag in the "What each reviewer looks at" table in
   `USAGE.md`.

Projects with a user interface may want reviewers for frontend code or
usability. Earlier versions of this kit had frontend, theming and
UI-heuristics reviewers; they are in this repository's git history.

---

## Versioning

The kit has no version number of its own. Changes are tracked in the
template's git history, and forks pick them up by merging from the template.
