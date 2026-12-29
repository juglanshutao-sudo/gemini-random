# JSON i18n Locale Drift & Placeholder Consistency Auditor CLI (`i18n-locale-drift-cli--gem3f9e--p10`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P10` · **Category**: `D`
- **Entrypoint**: `i18n_audit.py` · **Independent Reviews**: `1`

## Overview
Zero-dependency Python CLI auditing nested JSON/array i18n locale bundles for missing/orphan keys, type mismatches, empty strings, and Mustache/ICU/printf placeholder drift with multiplicity tracking.

## Real-World Demand Evidence
Real-world engineering demand: Localization PRs frequently drop or rename runtime interpolation variables ({count}, {{name}}, %1$.2f, ICU plural args) or leave empty strings, causing silent UI corruption or runtime crashes in multi-locale web/mobile apps.

## Independent Audit & V3 Iteration
Reviewer C caught 1 CRITICAL bug (missed ICU MessageFormat and extended printf specifiers) and 2 MAJOR bugs (ignored nested JSON arrays and dropped duplicate placeholder multiplicity); all fixed in V3 with Counter-based multiplicity, recursive array flattening, and 3/3 regression tests.

## References
- [Unicode ICU MessageFormat User Guide](https://unicode-org.github.io/icu/userguide/format_parse/messages/)
- [i18next JSON Format & Interpolation Specification](https://www.i18next.com/translation-function/interpolation)
- [FormatJS / react-intl Extraction & Validation Tools](https://formatjs.io/)
