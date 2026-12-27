# Refactoring TikZ Rendering into `exprTreeRendering`

This plan details how to move the expression tree rendering logic from the `test/` directory into a clean, standalone package in the root directory.

## Proposed Changes

### [New Package: `exprTreeRendering`]
I will create a new directory for the rendering logic to improve project structure and usability.

#### [NEW] [__init__.py](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/exprTreeRendering/__init__.py)
- Expose the `sympy_to_tikz_pdf` function for easy access via `from exprTreeRendering import sympy_to_tikz_pdf`.

#### [NEW] [renderer.py](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/exprTreeRendering/renderer.py)
- Move the core `sympy_to_tikz_pdf` logic and all helper functions from `test/generatedByAI.py`.
- Remove the `if __name__ == "__main__":` block to keep the core library clean.

---

### [Test Subsystem]
Maintain existing tests and demos while updating them to point to the new package.

#### [NEW] [test_rendering.py](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/test/test_rendering.py)
- A dedicated test script that replaces the `if __name__ == "__main__":` block from the original file.
- Verifies that the new package structure is working correctly.

#### [MODIFY] [view_demo.ipynb](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/test/view_demo.ipynb)
- Update import statements from `from generatedByAI import ...` to `from exprTreeRendering import ...`.

#### [DELETE] [generatedByAI.py](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/test/generatedByAI.py)
- Remove the temporary file once refactoring and verification are complete.

## Verification Plan

### Automated Tests
- Run `python test/test_rendering.py` to ensure the .tex and .pdf generation still works.
- Verify that `dot2tex` and `pdflatex` dependencies are correctly found by the new package.

### Manual Verification
- Open `test/view_demo.ipynb` and run the cells to confirm the inline PDF/SVG display still functions.
