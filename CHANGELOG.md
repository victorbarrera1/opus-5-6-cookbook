# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-22

### Added

- Recipes: `basic`, `agent`, `structured`, `steer`, `caching`, `refusals`, `progress` and `sweep`.
- `python -m opus_cookbook` prints the request each recipe builds, with no API call.
- Offline tests with a fake client, a check of every request against the model's rules, and a check that the installed SDK accepts every argument.
- `facts.json`, `SOURCES.md` and `tools/verify_sources.py` to check every source.
- Issue and pull request templates, and a CI workflow that runs only when started by hand.

