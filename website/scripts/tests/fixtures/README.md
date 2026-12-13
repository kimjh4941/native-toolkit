# The versions already published

- `contract-1/`: a small version written by hand, in the shape that contract 1 (`scripts/site_common.py`) promises:
  the pages, the empty notice, one canonical link and one `og:url` each.
- `site-1.2.0-1.tar.gz`: the same version as an archive with its records and a small API reference, made by
  `assemble_version.py` on 2026-12-13.

Both stand for what is already in a release that nobody can change. Never change them or make them again, not even
when the look of the site, the records or the tools change: the tools must go on reading them. A new contract gets
files of its own, next to these.
