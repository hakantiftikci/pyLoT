import subprocess
import shutil
from pathlib import Path
import sympy
from exprTreeRendering import sympy_to_tikz_pdf


def test_pdf_to_svg_conversion_and_display(monkeypatch, tmp_path):
    """Simulate pdflatex -> pdf2svg conversion and verify SVG is created and displayed inline."""
    # Pretend required executables exist
    monkeypatch.setattr(shutil, 'which', lambda name: f'/usr/bin/{name}')

    # Fake subprocess.run behavior: write fig file for dot2tex, write pdf for pdflatex, write svg for pdf2svg
    def fake_run(cmd, check=True, capture_output=True, text=True):
        cmd0 = cmd[0] if isinstance(cmd, (list, tuple)) and cmd else cmd
        cmd0_basename = Path(cmd0).name
        # dot2tex call contains '-o' and will write fig temp
        if 'dot2tex' in cmd0_basename:
            if '-o' in cmd:
                out_index = cmd.index('-o') + 1
                fig_temp = cmd[out_index]
                Path(fig_temp).write_text('\nnode[draw] (n1) {A};\n')
            return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')
        # pdflatex should create the pdf
        if cmd0_basename.startswith('pdflatex'):
            # find tex file argument
            for a in cmd:
                if a.endswith('.tex'):
                    pdf_path = Path(a).with_suffix('.pdf')
                    pdf_path.write_bytes(b'%PDF-1.4\n% Dummy PDF\n')
            return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')
        # pdf2svg conversion
        if cmd0_basename == 'pdf2svg':
            # args: pdf_path svg_path
            pdf_path = Path(cmd[1])
            svg_path = Path(cmd[2])
            svg_path.write_text('<svg><!-- dummy --></svg>')
            return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')
        # fallback
        return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')

    monkeypatch.setattr(subprocess, 'run', fake_run)

    # Capture display
    displayed = {}

    def fake_svg(obj=None, filename=None):
        displayed['svg'] = filename or str(obj)
        return obj

    def fake_display(obj):
        displayed['obj'] = obj

    monkeypatch.setattr('IPython.display.SVG', fake_svg)
    monkeypatch.setattr('IPython.display.display', fake_display)

    # Run sympy_to_tikz_pdf to create PDF and convert to SVG, then display it
    expr = sympy.sympify('x + y')
    out_base = tmp_path / 'svg_test'

    sympy_to_tikz_pdf(expr, filename=str(out_base), compile_pdf=True, view=True, out_format='svg')

    svg_path = out_base.with_suffix('.svg')
    assert svg_path.exists(), 'Expected SVG to be created'
    assert 'obj' in displayed or 'svg' in displayed, 'Expected display() or SVG() to be called'