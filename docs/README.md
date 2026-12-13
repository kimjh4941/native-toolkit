# Documentation up to 1.15.0

The documentation of the releases up to 1.15.0, as it was published then: one folder per version, with the API
references of each platform and the manual (`<version>/manual/`). `latest/` is a copy of 1.15.0.

Nothing is added here. From 1.16.0 the manual and the API references are published as a site,
https://kimjh4941.github.io/native-toolkit/ , which GitHub Actions makes from:

- the manual: `website/src/content/docs/`
- the API references: the sources of the libraries, with `website/scripts/build_api.py`

How a version is published: `agent-rules/workflows/publish-site/workflow.md`.
`scripts/common/verify_manual.sh` stops when a folder for a later version appears here.
