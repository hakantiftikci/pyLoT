"""Utilities for rendering SymPy expressions as TikZ and optionally compiling to PDF.

The module exposes `sympy_to_tikz_pdf(...)` which can be customized with style
parameters such as `fill`, `font_cmd`, `shape`, and `drop_shadow`.
"""

import sympy
from sympy.printing.dot import dotprint
import subprocess
import logging
import re
import os
import tempfile
import shutil

logger = logging.getLogger(__name__)

def sympy_to_tikz_pdf(expr, filename="expression", fill="blue!6", font_cmd=r"\sffamily\small", shape="rectangle", drop_shadow=False, extra_preamble="", compile_pdf=True, view=False, force_data_uri=False, out_format="pdf", transparent_background=False):
    """Generate a TikZ (and optionally PDF or SVG) rendering of a SymPy expression.

    Args:
        expr: SymPy expression to render.
        filename: Base filename (without extension).
        fill: TikZ fill color for nodes (e.g., 'blue!6', 'gray!5').
        font_cmd: LaTeX font command to use inside nodes (e.g., r'\sffamily\small').
        shape: Node shape (e.g., 'rectangle', 'ellipse').
        drop_shadow: If True, add TikZ 'drop shadow' to node style.
        extra_preamble: Additional LaTeX code to include in the preamble (string).
        view: If True, attempt to display the generated PDF/SVG inline (Jupyter) or open in the system viewer.
        force_data_uri: If True and `view=True` and output is PDF, force embedding the PDF as a base64 data-URI
            instead of attempting an `IFrame` first. This helps avoid iframe/CSP issues in some notebook UIs
            (such as VS Code) but increases memory usage for large PDFs.
        out_format: Output format, either 'pdf' (default) or 'svg'. When 'svg' is requested the function will
            attempt to convert the generated PDF to SVG using an available converter (pdf2svg, pdftocairo, or inkscape).
        transparent_background: If True, request a transparent background for the generated output. This sets a TikZ
            background rectangle with `fill=none` and instructs the `tikzpicture` to show the background rectangle.
            Note: preservation of transparency depends on the converter and viewer (SVG preserves transparency more
            reliably than PDFs in some viewers).
    """

    logger.debug("sympy_to_tikz_pdf called: filename=%r, fill=%r, shape=%r, drop_shadow=%r, view=%r, force_data_uri=%r, out_format=%r, transparent_background=%r", filename, fill, shape, drop_shadow, view, force_data_uri, out_format, transparent_background)

    # 1. Generate the DOT layout from SymPy
    # We add graph_attrs to make the tree look more symmetrical
    dot_data = dotprint(expr, graph_attrs={'ordering': 'out', 'nodesep': '0.5'})
    
    dot_file = f"{filename}.dot"
    tex_file = f"{filename}.tex"
    
    with open(dot_file, "w") as f:
        f.write(dot_data)

    logger.debug("Wrote DOT to %s (%d bytes)", dot_file, len(dot_data))

    # 2. Call dot2tex to convert DOT to TikZ
    # --standalone creates a full LaTeX document header
    # Check that required tools are on PATH before running

    missing = [exe for exe in ("dot2tex", "dot", "pdflatex") if shutil.which(exe) is None]
    if missing:
        print(f"Error: The following required executables are missing from PATH: {', '.join(missing)}")
        print("Install them and ensure they're on PATH (Graphviz for 'dot', TeX distribution for 'pdflatex', and dot2tex Python package).")
        return

    # Build a configurable LaTeX/TikZ preamble for styling
    tikz_libs = ["shapes", "arrows.meta"]
    if drop_shadow:
        tikz_libs.insert(0, "shadows")
    if transparent_background:
        tikz_libs.insert(0, "backgrounds")
    tikzlibs_str = ",".join(tikz_libs)

    style = f"{shape},draw=black,rounded corners,fill={fill},inner sep=3pt,font={font_cmd}"
    if drop_shadow:
        style += ",drop shadow"

    docpreamble = (
        r"\usepackage[T1]{fontenc}"
        r"\usepackage{lmodern}"
        r"\usepackage{xcolor}"
        + rf"\usetikzlibrary{{{tikzlibs_str}}}"
        + rf"\tikzset{{every node/.append style={{{style}}}}}"
    )
    if extra_preamble:
        docpreamble += extra_preamble

    # Run dot2tex to generate TikZ code only, then embed in our own LaTeX document.
    try:
        # 1) Ask dot2tex to output only the figure drawing code (no preamble) to a temp file
        fig_temp = tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".tex", encoding="utf-8")
        fig_temp_name = fig_temp.name
        fig_temp.close()

        cmd = [
            "dot2tex",
            "--format", "tikz",
            "--figonly",
            "--prog", "dot",
            dot_file,
            "-o", fig_temp_name,
        ]

        logger.debug("Running dot2tex (figonly) with cmd: %s", cmd)
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        if result.stdout:
            logger.debug(result.stdout)
        if result.stderr:
            logger.error("dot2tex stderr:\n%s", result.stderr)

        # 2) Read the generated figure-only TikZ code
        with open(fig_temp_name, "r", encoding="utf-8") as f:
            fig_code = f.read()

        # Convert escaped sequences coming from dot2tex into real newlines/tabs,
        # but avoid changing LaTeX commands such as '\\node' (which starts with '\\n').
        # convert '\\n\\t' -> newline+tab first
        fig_code = re.sub(r'\\n\\t', '\n\t', fig_code)
        # convert '\\n' -> newline only when not followed by a letter (avoid '\\node')
        fig_code = re.sub(r'\\n(?![A-Za-z])', '\n', fig_code)
        # convert any '\\t' to actual tab
        fig_code = fig_code.replace('\\t', '\t')

        # Remove any explicit shape tokens produced by dot2tex inside node[...] option lists
        # so the user-specified `shape` parameter (applied via \tikzset) takes effect.
        def _remove_shape_tokens_from_node_opts(m):
            opts = m.group(1)
            # remove explicit shape=... assignments
            opts = re.sub(r"\bshape\s*=\s*[A-Za-z\-]+\b", '', opts)
            # remove common standalone shape keywords such as 'ellipse' or 'circle'
            opts = re.sub(r"\b(?:ellipse|circle|rectangle|diamond|box|rounded rectangle)\b", '', opts)
            # normalize commas and whitespace
            opts = re.sub(r',\s*,+', ',', opts)
            opts = re.sub(r'^\s*,\s*', '', opts)
            opts = re.sub(r'\s*,\s*$', '', opts)
            return f'[{opts}]'

        # Apply only to `node[...]` occurrences to avoid touching node labels or other text.
        fig_code = re.sub(r'node\[(.*?)\]', lambda m: 'node' + _remove_shape_tokens_from_node_opts(m), fig_code, flags=re.DOTALL)

        # 3) Build the final LaTeX document with desired preamble & node style
        doc = r"""\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{xcolor}
\usepackage{tikz}
\usepackage[active,tightpage]{preview}
\setlength\PreviewBorder{3pt}
\PreviewEnvironment{tikzpicture}
"""
        doc += f"\\usetikzlibrary{{{tikzlibs_str}}}\n"
        doc += f"\\tikzset{{every node/.append style={{{style}}}}}\n"
        if transparent_background:
            doc += "\\tikzset{background rectangle/.style={fill=none}}\n"
        if extra_preamble:
            doc += extra_preamble + "\n"
        doc += "\n\\begin{document}\\pagestyle{empty}\n"
        # If transparent background requested, ensure the tikzpicture shows the background rectangle
        if transparent_background:
            # Insert 'show background rectangle' in \begin{tikzpicture}[...] or add options if none present
            fig_code = re.sub(r'(\\begin\{tikzpicture\})(\[(.*?)\])?', lambda m: m.group(1) + '[' + (m.group(3)+',' if m.group(3) else '') + 'show background rectangle]', fig_code, count=1)

        # Wrap the figure in a preview environment so the PDF is tightly cropped to the content
        doc += "\\begin{preview}\n"
        doc += fig_code
        doc += "\n\\end{preview}\n"
        doc += "\n\\end{document}\n"

        with open(tex_file, "w", encoding="utf-8") as f:
            f.write(doc)

        logger.debug("Successfully wrote full LaTeX to %s (%d bytes)", tex_file, len(doc))

    except subprocess.CalledProcessError as e:
        print(f"dot2tex failed with return code {e.returncode}")
        if e.stdout:
            print("dot2tex stdout:\n", e.stdout)
        if e.stderr:
            print("dot2tex stderr:\n", e.stderr)
        raise

    finally:
        # Clean up the temporary figure file
        try:
            if 'fig_temp_name' in locals() and os.path.exists(fig_temp_name):
                os.remove(fig_temp_name)
                logger.debug("Removed temporary figure file: %s", fig_temp_name)
        except Exception:
            pass

    # 3. Optional: Compile to PDF (requires pdflatex)
    if compile_pdf:
        try:
            result = subprocess.run(["pdflatex", tex_file], check=True, capture_output=True, text=True)
            if result.stdout:
                logger.debug(result.stdout)
            print(f"Successfully compiled {filename}.pdf")

            pdf_path = f"{filename}.pdf"
            svg_path = None

            # If user requested SVG output, try converting PDF -> SVG using available converters
            if out_format == 'svg':
                # Try pdf2svg
                pdf2svg = shutil.which('pdf2svg')
                if pdf2svg:
                    svg_path = f"{filename}.svg"
                    try:
                        subprocess.run([pdf2svg, pdf_path, svg_path], check=True, capture_output=True, text=True)
                        logger.debug("Converted PDF to SVG using pdf2svg: %s", svg_path)
                    except subprocess.CalledProcessError as e_conv:
                        logger.error("pdf2svg failed: %s", e_conv)
                        svg_path = None
                # Try pdftocairo
                if svg_path is None:
                    pdftocairo = shutil.which('pdftocairo')
                    if pdftocairo:
                        svg_path = f"{filename}.svg"
                        try:
                            # pdftocairo writes basename.svg, but to be safe pass output name
                            subprocess.run([pdftocairo, '-svg', pdf_path, svg_path], check=True, capture_output=True, text=True)
                            logger.debug("Converted PDF to SVG using pdftocairo: %s", svg_path)
                        except subprocess.CalledProcessError as e_conv:
                            logger.error("pdftocairo failed: %s", e_conv)
                            svg_path = None
                # Try inkscape (modern CLI)
                if svg_path is None:
                    inkscape = shutil.which('inkscape')
                    if inkscape:
                        svg_path = f"{filename}.svg"
                        try:
                            # inkscape CLI may vary; this works with Inkscape 1.0+
                            subprocess.run([inkscape, pdf_path, '--export-filename', svg_path], check=True, capture_output=True, text=True)
                            logger.debug("Converted PDF to SVG using inkscape: %s", svg_path)
                        except subprocess.CalledProcessError as e_conv:
                            logger.error("inkscape SVG conversion failed: %s", e_conv)
                            svg_path = None

            # Optionally open the generated output in the system viewer
            if view:
                # If SVG was generated and requested, display SVG inline first
                if out_format == 'svg' and svg_path and os.path.exists(svg_path):
                    try:
                        from IPython.display import SVG, display
                        display(SVG(filename=svg_path))
                        logger.debug("Displayed SVG inline in Jupyter for %s", svg_path)
                    except Exception as e_svg:
                        logger.debug("Inline SVG display failed: %s", e_svg)
                        # fallback to system viewer
                        import sys
                        if sys.platform.startswith("win"):
                            os.startfile(svg_path)  # type: ignore
                        elif sys.platform == "darwin":
                            subprocess.run(["open", svg_path], check=False)
                        else:
                            subprocess.run(["xdg-open", svg_path], check=False)
                        logger.debug("Opened SVG viewer for %s", svg_path)
                else:
                    # Default: try PDF inline with robust fallback
                    try:
                        def _display_pdf_inline(path, force_data_uri=False):
                            """Try to display `path` inline in a notebook. If `force_data_uri` is True attempt a data-URI embed
                            and fall back to a temporary HTML wrapper opened in the system browser. Returns True if an action
                            was taken, otherwise raises on irrecoverable errors."""
                            try:
                                if not force_data_uri:
                                    from IPython.display import IFrame, display
                                    display(IFrame(src=path, width='100%', height=600))
                                    logger.debug("Displayed PDF inline in Jupyter via IFrame for %s", path)
                                    return True
                            except Exception as e_iframe:
                                logger.debug("IFrame inline display failed: %s", e_iframe)

                            # Try a data-URI embed using <embed> (more reliable than iframe for some browsers)
                            try:
                                from IPython.display import HTML, display
                                import base64
                                with open(path, 'rb') as f:
                                    pdf_bytes = f.read()
                                data = base64.b64encode(pdf_bytes).decode('ascii')
                                html_snippet = f'<embed src="data:application/pdf;base64,{data}" type="application/pdf" width="100%" height="600"></embed>'
                                display(HTML(html_snippet))
                                logger.debug("Displayed PDF inline in Jupyter via data-URI embed for %s", path)
                                return True
                            except Exception as e_data:
                                logger.debug("Data-URI inline embed failed: %s", e_data)

                            # Final fallback: write a small temporary HTML file that references the local PDF (file://)
                            try:
                                import sys
                                tmp = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.html', encoding='utf-8')
                                pdf_abspath = os.path.abspath(path)
                                file_url = 'file://' + pdf_abspath.replace('\\', '/')
                                tmp.write(f'<!doctype html><html><body style="margin:0"><embed src="{file_url}" type="application/pdf" width="100%" height="100%"></embed></body></html>')
                                tmp.close()
                                logger.debug("Wrote temporary HTML wrapper for PDF: %s", tmp.name)
                                if sys.platform.startswith("win"):
                                    os.startfile(tmp.name)  # type: ignore
                                elif sys.platform == "darwin":
                                    subprocess.run(["open", tmp.name], check=False)
                                else:
                                    subprocess.run(["xdg-open", tmp.name], check=False)
                                logger.debug("Opened temporary HTML wrapper in system browser: %s", tmp.name)
                                return True
                            except Exception as e_fallback:
                                logger.debug("Fallback to temporary HTML wrapper failed: %s", e_fallback)
                                raise

                        try:
                            _display_pdf_inline(pdf_path, force_data_uri=force_data_uri)
                        except Exception:
                            # Fall back to the system viewer
                            import sys
                            if sys.platform.startswith("win"):
                                os.startfile(pdf_path)  # type: ignore
                            elif sys.platform == "darwin":
                                subprocess.run(["open", pdf_path], check=False)
                            else:
                                subprocess.run(["xdg-open", pdf_path], check=False)
                            logger.debug("Opened PDF viewer for %s", pdf_path)
                    except Exception as e2:
                        logger.error("Failed to open PDF viewer for %s: %s", pdf_path, e2)
        except subprocess.CalledProcessError as e:
            print(f"pdflatex failed with return code {e.returncode}")
            if e.stdout:
                print("pdflatex stdout:\n", e.stdout)
            if e.stderr:
                print("pdflatex stderr:\n", e.stderr)
            raise
    else:
        print("Skipping PDF compilation (compile_pdf=False).")
        # If user requested to view but we skipped compilation, try opening existing PDF
        if view:
            try:
                pdf_path = f"{filename}.pdf"
                if os.path.exists(pdf_path):
                    try:
                        def _display_pdf_inline(path, force_data_uri=False):
                            """Try to display `path` inline in a notebook. If `force_data_uri` is True attempt a data-URI embed
                            and fall back to a temporary HTML wrapper opened in the system browser. Returns True if an action
                            was taken, otherwise raises on irrecoverable errors."""
                            try:
                                if not force_data_uri:
                                    from IPython.display import IFrame, display
                                    display(IFrame(src=path, width='100%', height=600))
                                    logger.debug("Displayed existing PDF inline in Jupyter via IFrame for %s", path)
                                    return True
                            except Exception as e_iframe:
                                logger.debug("IFrame inline display failed: %s", e_iframe)

                            # Try a data-URI embed using <embed> (more reliable than iframe for some browsers)
                            try:
                                from IPython.display import HTML, display
                                import base64
                                with open(path, 'rb') as f:
                                    pdf_bytes = f.read()
                                data = base64.b64encode(pdf_bytes).decode('ascii')
                                html_snippet = f'<embed src="data:application/pdf;base64,{data}" type="application/pdf" width="100%" height="600"></embed>'
                                display(HTML(html_snippet))
                                logger.debug("Displayed existing PDF inline in Jupyter via data-URI embed for %s", path)
                                return True
                            except Exception as e_data:
                                logger.debug("Data-URI inline embed failed: %s", e_data)

                            # Final fallback: write a small temporary HTML file that references the local PDF (file://)
                            try:
                                import sys
                                tmp = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.html', encoding='utf-8')
                                pdf_abspath = os.path.abspath(path)
                                file_url = 'file://' + pdf_abspath.replace('\\', '/')
                                tmp.write(f'<!doctype html><html><body style="margin:0"><embed src="{file_url}" type="application/pdf" width="100%" height="100%"></embed></body></html>')
                                tmp.close()
                                logger.debug("Wrote temporary HTML wrapper for PDF: %s", tmp.name)
                                if sys.platform.startswith("win"):
                                    os.startfile(tmp.name)  # type: ignore
                                elif sys.platform == "darwin":
                                    subprocess.run(["open", tmp.name], check=False)
                                else:
                                    subprocess.run(["xdg-open", tmp.name], check=False)
                                logger.debug("Opened temporary HTML wrapper in system browser: %s", tmp.name)
                                return True
                            except Exception as e_fallback:
                                logger.debug("Fallback to temporary HTML wrapper failed: %s", e_fallback)
                                raise

                        try:
                            _display_pdf_inline(pdf_path, force_data_uri=force_data_uri)
                        except Exception:
                            import sys
                            if sys.platform.startswith("win"):
                                os.startfile(pdf_path)  # type: ignore
                            elif sys.platform == "darwin":
                                subprocess.run(["open", pdf_path], check=False)
                            else:
                                subprocess.run(["xdg-open", pdf_path], check=False)
                            logger.debug("Opened existing PDF viewer for %s", pdf_path)
                    except Exception as e:
                        logger.error("Failed to open existing PDF viewer for %s: %s", pdf_path, e)
                else:
                    logger.warning("view=True but %s not found (compile_pdf=False).", pdf_path)
            except Exception as e:
                logger.error("Failed to open existing PDF viewer for %s: %s", f"{filename}.pdf", e)
