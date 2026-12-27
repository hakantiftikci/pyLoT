# Discarded / Deprecated tests

This folder contains deprecated or consolidated test files that were moved out of the active `test/` tree to keep the test suite focused and maintainable.

Files moved here:

- `test_generatedByAI_shape.py` — original single-case test (now skipped); replaced by the consolidated parameterized tests.
- `test_generatedByAI_shape_additional.py` — deprecated placeholder that originally contained additional shape tests (now consolidated).

Why these files were moved

- The tests were consolidated into `test/test_generatedByAI_shape_consolidated.py` which provides parametric coverage of multiple incoming shapes while remaining CI-friendly (uses mocks).
- Moving deprecated tests preserves history and context while preventing duplication and noisy CI output.

How to restore

- If you need to re-enable or expand these tests, copy the relevant file(s) back into the top-level `test/` directory and update them as needed. Prefer adding new, consolidated tests instead of re-introducing duplicates.

Contact

- If you have questions about this decision, open an issue or contact the repository maintainer.
