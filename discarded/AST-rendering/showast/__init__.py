import os
import re
import ast
import importlib
import importlib.util
import inspect

# If running outside IPython (e.g., plain Python), provide safe fallbacks
try:
    # Import the real decorator but wrap it so it becomes a no-op when
    # IPython runtime isn't active (calling the decorator in plain Python
    # raises a NameError because get_ipython() is not available).
    from IPython.core.magic import register_cell_magic as _register_cell_magic
    def register_cell_magic(fn):
        try:
            return _register_cell_magic(fn)
        except NameError:
            # Running outside IPython; make the decorator a no-op
            return fn
except Exception:
    def register_cell_magic(fn):
        return fn

try:
    from IPython.display import display
except Exception:
    def display(x):
        return x

__all__ = ['show_ast', 'show_source', 'Settings', 'Renderers',]


RENDERING_PATH = os.path.join(os.path.dirname(__file__), 'rendering')


class Renderers:
    graphviz = 'graphviz', [RENDERING_PATH]
    nltk = 'nltk', [RENDERING_PATH]
    

Settings = dict(
    # Styling options:
    scale=2,
    font='courier',
    shape='none',
    terminal_color='#008040',
    nonterminal_color='#004080',

    # AST display options:
    omit_module=True,
    omit_docstrings=True,

    # Rendering engine is expected to expose "render" function
    renderer=Renderers.graphviz,
)
        

def _load_renderer(mod_name, search_paths):
    """Locate and load a renderer module from provided filesystem paths.

    This replaces the deprecated use of the `imp` module (removed in
    Python 3.12+) by using importlib utilities and explicit file loading.
    """
    for p in search_paths:
        # Try a plain module file first: <name>.py
        pyf = os.path.join(p, mod_name + '.py')
        pkgf = os.path.join(p, mod_name, '__init__.py')
        if os.path.isfile(pyf):
            spec = importlib.util.spec_from_file_location('renderer', pyf)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        if os.path.isfile(pkgf):
            spec = importlib.util.spec_from_file_location('renderer', pkgf)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    # Fallback to a normal import if nothing found on disk
    return importlib.import_module(mod_name)
        

def show_ast(module, settings=Settings):
    omit_docstrings = settings['omit_docstrings']
    if settings['omit_module'] and len(module.body) == 1:
        node = module.body[0]
    else:
        node = module
    renderer = _load_renderer(*settings['renderer'])
    display(renderer.render(node, settings))


@register_cell_magic
def showast(__, cell):
    m = ast.parse(cell)
    show_ast(m)


def show_source(item, settings=Settings):
    src = inspect.getsource(item)
    try:
        module = ast.parse(src)
    except IndentationError:
        initial_whitespace = re.match(r'^\s+', src)
        if initial_whitespace is not None:
            amt_whitespace = len(initial_whitespace.group())
            src = '\n'.join(
                line[amt_whitespace:]
                for line in
                src.splitlines()
            )
        module = ast.parse(src)
    show_ast(ast.parse(src), settings)
