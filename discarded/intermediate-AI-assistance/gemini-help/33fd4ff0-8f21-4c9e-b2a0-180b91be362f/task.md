# Tasks

## Research
- [x] List files in the root directory.
- [x] Search for "Agent Manager" and "workspaces" in the codebase.
- [x] Examine `README.md` for project context.
- [x] Look for GUI-related code in `AI/` and `showast/`.
- [x] Check `setup.py` and `pyproject.toml` for dependencies and entry points.
- [x] Explore the `test/` directory for example scripts or mock UIs.
- [x] Investigate `AI/render_notebook_diff.py` for UI components.
- [x] Search for "Agent" or "Manager" in the larger notebooks.
- [x] Check parent directory for configuration files.

## Refactoring TikZ Rendering
- [x] Plan the separation of core rendering logic and test code.
- [/] Create `exprTreeRendering` package in the root.
- [/] Move core logic from `test/generatedByAI.py` to `exprTreeRendering`.
- [ ] Update `test/view_demo.ipynb` and create `test/test_rendering.py`.
- [ ] Verify the new package structure works as expected.

## TikZ Rendering Enhancement
- [ ] Implement requested enhancements (e.g., math mode labels, custom colors).
- [ ] Update documentation/demo notebooks.

## Verification
- [ ] Generate a sample TikZ tree using the new `exprTreeRendering` package.
- [ ] Confirm PDF/SVG output matches expectations.
