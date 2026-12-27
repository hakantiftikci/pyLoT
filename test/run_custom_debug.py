import runpy
print('Loading module...')
G = runpy.run_path('test/generatedByAI.py')
print('Module loaded, keys:', sorted(k for k in G.keys() if k.isidentifier()))
fn = G.get('sympy_to_tikz_pdf')
import sympy
x,y = sympy.symbols('x y')
expr = (x**2 + y) / (x - 1)
print('Calling default (compile_pdf=False)')
fn(expr, compile_pdf=False)
print('Calling custom (compile_pdf=False)')
fn(expr, filename='expression_custom', fill='gray!8', compile_pdf=False, drop_shadow=True)
print('Done')
