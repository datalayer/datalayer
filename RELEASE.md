<!--
  ~ Copyright (c) 2023-2026 Datalayer, Inc.
  ~
  ~ BSD 3-Clause License
-->

# Making a release

A tag releases `datalayer` to PyPI, with no stored token: PyPI trusts
`.github/workflows/release.yaml` through OIDC (trusted publishing, GitHub
environment `pypi`). The version lives in `datalayer/__version__.py`, which
hatch reads too.

## Steps

1. **Update versions.** Run the `Update versions` workflow (Actions, Run
   workflow, pick `patch`, `minor` or `major`), or from a shell:

   ```bash
   gh workflow run update-versions.yaml -f bump=patch
   ```

   It raises every requirement of `pyproject.toml` to its latest public PyPI
   release (`dev/pin_latest.py`; upper bounds such as `<5` are kept, and a
   latest release outside them stops the run), checks that the whole set
   resolves together, bumps `VERSION` and opens a pull request listing the
   changes. Locally, `python dev/pin_latest.py --check` prints the same list
   without writing.

1. **Release.** Merge the pull request, then tag the merge commit and push
   the tag:

   ```bash
   git fetch origin
   git tag vX.Y.Z origin/main
   git push origin vX.Y.Z
   ```

   The `Release` workflow checks that the tag names the version, builds the
   wheel and the sdist, publishes them unless PyPI already has that version,
   and creates a GitHub release with generated notes.

## Trusted publishing

PyPI project `datalayer`: owner `datalayer`, repository `datalayer`, workflow
`release.yaml`, environment `pypi`. The registry matches the repository,
the workflow filename and the environment exactly; renaming any of them
means re-registering.
