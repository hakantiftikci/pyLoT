import os
import shutil
from types import SimpleNamespace

import sympy


def _fake_run(*args, **kwargs):
    # pretend subprocess.run succeeded
    return SimpleNamespace(stdout="", stderr="")


def test_view_uses_ipython_display(monkeypatch, tmp_path):
    # Run the function in a temporary directory to avoid touching repo files
    monkeypatch.chdir(tmp_path)

    # Create a dummy PDF file that will be displayed
    pdf_path = tmp_path / "expression_test.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n% Dummy PDF\n")

    # Monkeypatch subprocess.run to avoid calling external tools (dot2tex/pdflatex)
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr("subprocess.run", _fake_run)

    # Capture IPython.display.display calls
    calls = []

    def fake_display(obj):
        calls.append(obj)

    monkeypatch.setattr("IPython.display.display", fake_display)
    monkeypatch.setattr("IPython.display.IFrame", lambda src, width, height: SimpleNamespace(src=src, width=width, height=height))

    from exprTreeRendering import sympy_to_tikz_pdf

    x, y = sympy.symbols('x y')
    expr = (x**2 + y) / (x - 1)

    # Call with compile_pdf=False but view=True (existing PDF should be displayed)
    sympy_to_tikz_pdf(expr, filename="expression_test", compile_pdf=False, view=True)

    assert len(calls) == 1
    iframe = calls[0]
    assert getattr(iframe, 'src', '') == 'expression_test.pdf'


def test_view_after_compile(monkeypatch, tmp_path):
    # Run in tmp dir
    monkeypatch.chdir(tmp_path)

    # Ensure no PDF exists initially
    pdf_path = tmp_path / "expression_test2.pdf"
    if pdf_path.exists():
        pdf_path.unlink()

    # Monkeypatch subprocess.run so dot2tex and pdflatex succeed
    def fake_run(cmd, check=False, capture_output=False, text=False):
        # If pdflatex is called, simulate creating the PDF output
        if isinstance(cmd, (list, tuple)) and len(cmd) and os.path.basename(cmd[0]).startswith('pdflatex'):
            pdf_path.write_bytes(b"%PDF-1.4\n% Dummy PDF from pdflatex\n")
        return SimpleNamespace(stdout="", stderr="")

    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr("subprocess.run", fake_run)

    # Capture display
    calls = []

    def fake_display(obj):
        calls.append(obj)

    monkeypatch.setattr("IPython.display.display", fake_display)
    monkeypatch.setattr("IPython.display.IFrame", lambda src, width, height: SimpleNamespace(src=src, width=width, height=height))

    from exprTreeRendering import sympy_to_tikz_pdf

    x, y = sympy.symbols('x y')
    expr = (x**2 + y) / (x - 1)

    # Call with compile_pdf=True and view=True; fake_run will create the PDF
    sympy_to_tikz_pdf(expr, filename="expression_test2", compile_pdf=True, view=True)

    assert len(calls) == 1
    iframe = calls[0]
    assert getattr(iframe, 'src', '') == 'expression_test2.pdf'
