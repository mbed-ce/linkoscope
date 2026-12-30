# Link-o-scope Changelog

All notable changes to this project will be documented in this file.

The format is based on [CHANGELOG.md][CHANGELOG.md]
and this project adheres to [Semantic Versioning][Semantic Versioning].

<!-- 
TEMPLATE

## [major.minor.patch] - yyyy-mm-dd

A message that notes the main changes in the update.

### Added

### Changed

### Deprecated

### Fixed

### Removed

### Security

_______________________________________________________________________________
 
 -->

<!--
EXAMPLE

## [0.2.0] - 2021-06-02

Lorem Ipsum dolor sit amet.

### Added

- Cat pictures hidden in the library
- Added beeswax to the gears

### Changed

- Updated localisation files

-->

_______________________________________________________________________________

## [0.3.2] - 2026-12-30

- Correctly parse output section names that do not begin with a dot

_______________________________________________________________________________

## [0.3.1] - 2026-12-27

- Fix 0 being used instead of None for `vma_to_lma_offset` (not complying with the type annotation).
- Don't manually override `vma_to_lma_offset` to 0 for non-.data sections, prefer to document this limitation

_______________________________________________________________________________

## [0.3.0] - 2026-12-23

- Add support for parsing object and archive file full paths, if present in the map file.

_______________________________________________________________________________

## [0.2.0] - 2026-12-17

- Handle input sections with the same name in different object files

_______________________________________________________________________________

## [0.1.1] - 2026-12-15

- Added `py.typed`
- Fixed missing exports in `__init__.py`

_______________________________________________________________________________

## [0.1.0] - 2026-12-15

Initial release. Supports parsing input and output sections from GNU-style map files.

[CHANGELOG.md]: https://keepachangelog.com/en/1.1.0/
[Semantic Versioning]: http://semver.org/

<!-- markdownlint-configure-file {
    "MD022": false,
    "MD024": false,
    "MD030": false,
    "MD032": false
} -->
<!--
    MD022: Blanks around headings
    MD024: No duplicate headings
    MD030: Spaces after list markers
    MD032: Blanks around lists
-->
