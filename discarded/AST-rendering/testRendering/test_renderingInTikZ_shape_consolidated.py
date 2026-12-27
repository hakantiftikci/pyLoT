import re
import subprocess
import shutil
import sympy
import pytest
from pathlib import Path
from exprTreeRendering import sympy_to_tikz_pdf


@pytest.mark.parametrize("incoming_shape, configured_shape", [
    ("ellipse", "rectangle"),
    ("circle", "diamond"),
    ("rounded rectangle", "box"),
])

def test_shape_parameter_applies_various(monkeypatch, tmp_path, incoming_shape, configured_shape):
    """Ensure that explicit shape tokens produced by dot2tex are removed from `node[...]` option lists
    and that the user-specified `shape` parameter appears in the generated tikz preamble.
    """
    # Example fig_code produced by dot2tex with explicit shape keyword in node options
    fig_code = f"\n\nnode[{incoming_shape},draw] (n1) {{A}};\n\nnode[{incoming_shape},draw] (n2) {{B}};\n"

    # Pretend all required executables are present
    monkeypatch.setattr(shutil, 'which', lambda name: f'/usr/bin/{name}')

    # Mock subprocess.run to write the fig_code into the temporary file passed with '-o'
    def fake_run(cmd, check=True, capture_output=True, text=True):
        if '-o' in cmd:
            out_index = cmd.index('-o') + 1
            fig_temp = cmd[out_index]
            with open(fig_temp, 'w', encoding='utf-8') as f:
                f.write(fig_code)
        return subprocess.CompletedProcess(cmd, 0, stdout='ok', stderr='')

    monkeypatch.setattr(subprocess, 'run', fake_run)

    # Run the function to generate .tex (skip pdflatex)
    expr = sympy.sympify('x + y')
    out_base = tmp_path / f'shape_test_{incoming_shape.replace(" ", "_")}'

    sympy_to_tikz_pdf(expr, filename=str(out_base), compile_pdf=False, shape=configured_shape, view=False)

    tex_path = out_base.with_suffix('.tex')
    assert tex_path.exists(), 'Expected .tex file to be created'
    content = tex_path.read_text(encoding='utf-8')

    # Assert that there are no incoming_shape tokens inside node option lists
    assert not re.search(r'node\[[^\]]*' + re.escape(incoming_shape), content), f'Found {incoming_shape} in node options; shape removal failed'

    # And that the configured shape appears in the tikzset style
    assert configured_shape in content, f'Expected configured shape {configured_shape} to appear in tikzset'