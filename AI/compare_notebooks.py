#!/usr/bin/env python3
"""Compare two notebooks and generate an HTML diff"""

import json
import difflib
from pathlib import Path

def get_notebook_cells(filepath):
    """Extract cell contents from notebook"""
    with open(filepath, encoding='utf-8') as f:
        nb = json.load(f)
    return nb.get('cells', [])

def generate_html_diff(file1, file2, output='diff.html'):
    """Generate HTML diff of two notebooks"""
    cells1 = get_notebook_cells(file1)
    cells2 = get_notebook_cells(file2)
    
    # Prepare text content for diff
    content1 = []
    content2 = []
    
    for i, cell in enumerate(cells1):
        cell_type = cell.get('cell_type', 'unknown')
        if cell_type == 'markdown':
            text = ''.join(cell.get('source', []))
        elif cell_type == 'code':
            text = ''.join(cell.get('source', []))
        else:
            text = ''
        content1.append(f"=== Cell {i} ({cell_type}) ===\n{text}\n")
    
    for i, cell in enumerate(cells2):
        cell_type = cell.get('cell_type', 'unknown')
        if cell_type == 'markdown':
            text = ''.join(cell.get('source', []))
        elif cell_type == 'code':
            text = ''.join(cell.get('source', []))
        else:
            text = ''
        content2.append(f"=== Cell {i} ({cell_type}) ===\n{text}\n")
    
    # Generate unified diff
    diff = difflib.unified_diff(content1, content2, lineterm='', fromfile=Path(file1).name, tofile=Path(file2).name)
    diff_lines = list(diff)
    
    # Generate HTML
    html_content = f"""
    <html>
    <head>
        <title>Notebook Diff</title>
        <style>
            body {{ font-family: monospace; background: #f5f5f5; margin: 20px; }}
            .diff {{ background: white; border: 1px solid #ccc; padding: 10px; }}
            .added {{ background: #d4edda; color: #155724; }}
            .removed {{ background: #f8d7da; color: #721c24; }}
            .context {{ background: #f9f9f9; }}
            .header {{ background: #e2e3e5; font-weight: bold; padding: 5px; }}
            pre {{ margin: 0; }}
            .line {{ padding: 2px 5px; }}
        </style>
    </head>
    <body>
        <h1>Notebook Diff: {Path(file1).name} → {Path(file2).name}</h1>
        <div class="diff">
    """
    
    for line in diff_lines:
        if line.startswith('---') or line.startswith('+++'):
            html_content += f'<div class="header">{line}</div>\n'
        elif line.startswith('-'):
            html_content += f'<div class="line removed">{line.replace("<", "&lt;").replace(">", "&gt;")}</div>\n'
        elif line.startswith('+'):
            html_content += f'<div class="line added">{line.replace("<", "&lt;").replace(">", "&gt;")}</div>\n'
        elif line.startswith('@@'):
            html_content += f'<div class="header">{line}</div>\n'
        else:
            html_content += f'<div class="line context">{line.replace("<", "&lt;").replace(">", "&gt;")}</div>\n'
    
    html_content += """
        </div>
    </body>
    </html>
    """
    
    with open(output, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"Diff saved to: {output}")

if __name__ == '__main__':
    generate_html_diff(
        'move_LOT_GeorgeBoole-UseLib_CHECK2DECIDE.ipynb',
        'move_LOT_GeorgeBoole-UseLib.ipynb',
        'notebook_diff.html'
    )
