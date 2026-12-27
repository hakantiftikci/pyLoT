import subprocess
import shutil
from pathlib import Path
import sympy
import os
from exprTreeRendering import sympy_to_tikz_pdf


def test_view_falls_back_to_data_uri(monkeypatch, tmp_path):
    """If IFrame display fails, the function should fall back to embedding the PDF as a base64 data-URI and pass it to display()."""
    # Pretend required executables exist
    monkeypatch.setattr(shutil, 'which', lambda name: f'/usr/bin/{name}')

    # Mock dot2tex subprocess.run to write a small figure file (not important for this test)
    def fake_run(cmd, check=True, capture_output=True, text=True):
        if '-o' in cmd:
            out_index = cmd.index('-o') + 1
            fig_temp = cmd[out_index]
            with open(fig_temp, 'w', encoding='utf-8') as f:
                f.write('\nnode[draw] (n1) {A};\n')
        return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')

    monkeypatch.setattr(subprocess, 'run', fake_run)

    # Create a small fake PDF file at the expected path
    out_base = tmp_path / 'view_demo'
    pdf_path = out_base.with_suffix('.pdf')
    pdf_path.write_bytes(b'%PDF-1.4\n%EOF\n')

    # Make IFrame raise to force fallback
    class BadIFrame(Exception):
        pass

    def fake_iframe(*args, **kwargs):
        raise RuntimeError('IFrame cannot be rendered')

    monkeypatch.setattr('IPython.display.IFrame', fake_iframe)

    # Make HTML return the raw HTML string so we can inspect it easily
    monkeypatch.setattr('IPython.display.HTML', lambda s: s)

    displayed = {}

    def fake_display(obj):
        displayed['obj'] = obj

    monkeypatch.setattr('IPython.display.display', fake_display)

    # Run function (skip pdflatex, view=True should attempt inline display)
    expr = sympy.sympify('x + y')
    sympy_to_tikz_pdf(expr, filename=str(out_base), compile_pdf=False, view=True)

    assert 'obj' in displayed, 'Expected display() to be called'
    assert isinstance(displayed['obj'], str)
    assert 'data:application/pdf;base64,' in displayed['obj'], 'Expected data-URI fallback to be used'