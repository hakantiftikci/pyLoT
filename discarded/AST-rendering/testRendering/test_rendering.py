"""Test script for the exprTreeRendering package.
"""

import sympy
from exprTreeRendering import sympy_to_tikz_pdf
import logging

# Enable debug logging to see internal messages
logging.basicConfig(level=logging.DEBUG)
logging.getLogger('exprTreeRendering').setLevel(logging.DEBUG)

def run_tests():
    # Example 1: Basic expression
    x, y = sympy.symbols('x y')
    expr1 = (x**2 + y) / (x - 1)
    print("Testing basic expression rendering...")
    # Generate .tex only for fast verification without PDF compile
    sympy_to_tikz_pdf(expr1, filename="test_basic", compile_pdf=False)

    # Example 2: Customized styling
    print("Testing customized styling rendering...")
    sympy_to_tikz_pdf(expr1, filename="test_custom", fill="gray!8", 
                      font_cmd=r"\sffamily\normalsize", shape="rectangle", 
                      drop_shadow=True, compile_pdf=False)

    print("\nTests completed! Check 'test_basic.tex' and 'test_custom.tex' for output.")

if __name__ == "__main__":
    run_tests()
