import os
import re
import subprocess
import shutil
from pathlib import Path
import sympy
import pytest
from ..generatedByAI import sympy_to_tikz_pdf


@pytest.mark.skip(reason="Consolidated into test_generatedByAI_shape_consolidated.py")
def test_shape_parameter_applies(monkeypatch, tmp_path):
    """Ensure that explicit shape tokens produced by dot2tex (e.g., 'ellipse') are removed
    from node option lists so the user-specified `shape` parameter is effective.
    """
    # Example fig_code produced by dot2tex with explicit 'ellipse' in node options
    fig_code = "\n\node[ellipse,draw] (n1) {A};\n\node[ellipse,draw] (n2) {B};\n"

    # Pretend all required executables are present
    monkeypatch.setattr(shutil, 'which', lambda name: f'/usr/bin/{name}')

    # Mock subprocess.run to write the fig_code into the temporary file passed with '-o'
    def fake_run(cmd, check=True, capture_output=True, text=True):
        # Find '-o' argument and write sample fig_code to that file path
        if '-o' in cmd:
            out_index = cmd.index('-o') + 1
            fig_temp = cmd[out_index]
            with open(fig_temp, 'w', encoding='utf-8') as f:
                f.write(fig_code)
        return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')

    monkeypatch.setattr(subprocess, 'run', fake_run)

    # Run the function to generate .tex (skip pdflatex)
    expr = sympy.sympify('x + y')
    out_base = tmp_path / 'shape_test'

    sympy_to_tikz_pdf(expr, filename=str(out_base), compile_pdf=False, shape='rectangle', view=False)

    tex_path = out_base.with_suffix('.tex')
    assert tex_path.exists(), 'Expected .tex file to be created'
    content = tex_path.read_text(encoding='utf-8')

    # Assert that there are no 'ellipse' tokens inside node option lists
    assert not re.search(r'node\[[^\]]*ellipse', content), 'Found ellipse in node options; shape removal failed'

    # And that the configured shape (rectangle) appears in the tikzset style
    assert 'rectangle' in content, 'Expected configured shape to appear in tikzset'