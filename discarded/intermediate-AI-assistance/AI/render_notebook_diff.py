#!/usr/bin/env python3
"""Generate side-by-side rendered HTML comparison of two notebooks"""

import json
from pathlib import Path
import base64
import re

def extract_cell_content(cell):
    """Extract rendered content from a cell"""
    cell_type = cell.get('cell_type', 'unknown')
    
    if cell_type == 'markdown':
        source = ''.join(cell.get('source', []))
        # Simple markdown rendering
        return {
            'type': 'markdown',
            'source': source,
            'rendered': render_markdown(source)
        }
    elif cell_type == 'code':
        source = ''.join(cell.get('source', []))
        outputs = cell.get('outputs', [])
        output_html = render_outputs(outputs)
        return {
            'type': 'code',
            'source': source,
            'outputs': output_html
        }
    else:
        return {'type': 'unknown', 'source': ''}

def render_markdown(text):
    """Simple markdown to HTML conversion"""
    html = text
    # Basic markdown conversion
    html = re.sub(r'^# (.*?)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.*?)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^### (.*?)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)
    html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.*?)\*', r'<em>\1</em>', html)
    html = html.replace('\n', '<br>')
    return html

def render_outputs(outputs):
    """Render cell outputs to HTML"""
    html = ''
    for output in outputs:
        output_type = output.get('output_type', '')
        
        if output_type == 'stream':
            text = ''.join(output.get('text', []))
            html += f'<pre class="output-stream">{text}</pre>'
        elif output_type == 'execute_result' or output_type == 'display_data':
            data = output.get('data', {})
            if 'text/html' in data:
                html += '<div class="output-html">' + ''.join(data['text/html']) + '</div>'
            elif 'text/plain' in data:
                text = ''.join(data['text/plain'])
                html += f'<pre class="output-text">{text}</pre>'
            elif 'image/png' in data:
                img_data = data['image/png']
                html += f'<img class="output-image" src="data:image/png;base64,{img_data}" />'
        elif output_type == 'error':
            error_name = output.get('ename', 'Error')
            error_value = output.get('evalue', '')
            html += f'<div class="output-error"><strong>{error_name}:</strong> {error_value}</div>'
    
    return html

def load_notebook(filepath):
    """Load notebook JSON"""
    with open(filepath, encoding='utf-8') as f:
        return json.load(f)

def generate_side_by_side_diff(file1, file2, output='rendered_diff.html'):
    """Generate side-by-side rendered HTML of both notebooks"""
    
    nb1 = load_notebook(file1)
    nb2 = load_notebook(file2)
    
    cells1 = nb1.get('cells', [])
    cells2 = nb2.get('cells', [])
    
    max_cells = max(len(cells1), len(cells2))
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Notebook Diff</title>
        <style>
            * {{ box-sizing: border-box; }}
            body {{ 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                margin: 0; 
                background: #f5f5f5;
            }}
            .container {{ 
                display: flex; 
                height: 100vh;
            }}
            .notebook {{
                flex: 1;
                overflow-y: auto;
                padding: 20px;
                background: white;
                border-right: 1px solid #ddd;
            }}
            .notebook:last-child {{
                border-right: none;
            }}
            .notebook h1 {{
                position: sticky;
                top: 0;
                background: white;
                z-index: 10;
                font-size: 14px;
                padding: 10px;
                margin: 0 0 20px 0;
                border-bottom: 2px solid #007acc;
                font-weight: bold;
            }}
            .cell {{
                margin-bottom: 20px;
                padding: 15px;
                border-left: 4px solid #ccc;
                background: #fafafa;
            }}
            .cell.added {{
                background: #d4edda;
                border-left-color: #28a745;
            }}
            .cell.removed {{
                background: #f8d7da;
                border-left-color: #dc3545;
            }}
            .cell.modified {{
                background: #fff3cd;
                border-left-color: #ffc107;
            }}
            .cell-header {{
                font-size: 11px;
                color: #666;
                margin-bottom: 8px;
                font-weight: bold;
                text-transform: uppercase;
            }}
            .cell-source {{
                background: white;
                padding: 10px;
                border-radius: 3px;
                font-family: 'Courier New', monospace;
                font-size: 12px;
                overflow-x: auto;
                margin-bottom: 10px;
                border: 1px solid #e0e0e0;
            }}
            .cell-output {{
                background: white;
                padding: 10px;
                border-radius: 3px;
                margin-top: 10px;
                border: 1px solid #e0e0e0;
            }}
            .markdown-content {{
                line-height: 1.6;
            }}
            .markdown-content h1, .markdown-content h2, .markdown-content h3 {{
                margin: 10px 0;
            }}
            code {{
                background: #f4f4f4;
                padding: 2px 4px;
                border-radius: 3px;
                font-family: monospace;
            }}
            .output-stream {{
                background: #f0f0f0;
                padding: 8px;
                border-radius: 3px;
                overflow-x: auto;
            }}
            .output-error {{
                background: #ffcccc;
                padding: 8px;
                border-radius: 3px;
                color: #cc0000;
            }}
            .output-image {{
                max-width: 100%;
                border-radius: 3px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="notebook">
                <h1>{Path(file1).name}</h1>
    """
    
    # Render first notebook
    for i, cell in enumerate(cells1):
        content = extract_cell_content(cell)
        html += render_cell_html(content, i)
    
    html += """
            </div>
            <div class="notebook">
                <h1>""" + Path(file2).name + """</h1>
    """
    
    # Render second notebook
    for i, cell in enumerate(cells2):
        content = extract_cell_content(cell)
        html += render_cell_html(content, i)
    
    html += """
            </div>
        </div>
    </body>
    </html>
    """
    
    with open(output, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"Rendered diff saved to: {output}")

def render_cell_html(content, index):
    """Render a single cell to HTML"""
    cell_type = content['type']
    
    if cell_type == 'markdown':
        source = content['source'].replace('<', '&lt;').replace('>', '&gt;')
        rendered = content['rendered']
        return f"""
                <div class="cell">
                    <div class="cell-header">Markdown Cell {index}</div>
                    <div class="markdown-content">{rendered}</div>
                </div>
        """
    elif cell_type == 'code':
        source = content['source'].replace('<', '&lt;').replace('>', '&gt;')
        outputs = content['outputs']
        html = f"""
                <div class="cell">
                    <div class="cell-header">Code Cell {index}</div>
                    <div class="cell-source"><pre>{source}</pre></div>
        """
        if outputs:
            html += f"""
                    <div class="cell-output">
                        {outputs}
                    </div>
            """
        html += """
                </div>
        """
        return html
    else:
        return '<div class="cell"><div class="cell-header">Unknown Cell</div></div>'

if __name__ == '__main__':
    generate_side_by_side_diff(
        'move_LOT_GeorgeBoole-UseLib_CHECK2DECIDE.ipynb',
        'move_LOT_GeorgeBoole-UseLib.ipynb',
        'rendered_diff.html'
    )
