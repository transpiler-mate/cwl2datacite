<!--
Copyright 2026 Terradue

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

### Changed

### Deprecated

### Removed

### Fixed

### Security

### Added

## [0.2.0] - 2026-12-03

### Changed

- Bump the package minor version from 0.1.1 to 0.2.0.
- Require Python 3.11 or newer, remove the Python 3.10 classifier, and add the Python 3.15 classifier.
- Set the Hatch test matrix and package workflow Python matrix to Python 3.11–3.15.
- Remove the local editable `transpiler-mate-api` override from `[tool.uv.sources]`.
- Document Python version support in the README and documentation landing page with notices for version 0.2.0.

## [0.1.1] - 2026-09-27

### Changed

* Improve type annotations and internal code quality by addressing mypy, Ruff, and Bandit findings, without changing public APIs or runtime behavior.

## [0.1.0] - 2026-09-09

### Added

- Initial project release.

[Unreleased]: https://github.com/Transpiler-Mate/cwl2datacite/compare/0.2.0...HEAD
[0.2.0]: https://github.com/Transpiler-Mate/cwl2datacite/compare/0.1.1...0.2.0
[0.1.1]: https://github.com/Transpiler-Mate/cwl2datacite/compare/0.1.0...0.1.1
[0.1.0]: https://github.com/Transpiler-Mate/cwl2datacite/releases/tag/0.1.0
