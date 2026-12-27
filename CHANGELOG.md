# Changelog

## [1.4.1] - 2026-12-27

### Fixed
- Products that differ only in color or model ("Dog Bowl Red" and "Dog Bowl Blue") are no longer removed as duplicates.
- Two products with the same name and different SKUs are both kept.

## [1.4.0] - 2026-12-27

### Added
- The web demo explains what the tool does, what it doesn't do and how it's built.

## [1.3.0] - 2026-12-24

### Changed
- Prices in the CSV always have two decimals (`8000.00`, `6.50`).
- The sample price list is now in English, and the README images show its real output.

## [1.2.0] - 2026-12-24

### Added
- Web demo that runs the extractor in the browser and shows why each duplicate was removed.

## [1.1.0] - 2026-12-02

### Fixed
- Fuzzy dedup no longer removes size or volume variants; exact SKU dedup runs first.
- Prices with dot or comma decimals are parsed correctly; unreadable prices are left empty.
- Header rows repeated on every page of a PDF are removed.
- Warnings filter limited to openpyxl; `--sheets` handles missing credentials.

### Added
- Tests, CI workflow and MIT license.
