from setuptools import setup, find_packages

setup(
    name="lotgb",
    version="0.1.0",
    description="Laws of Thought - George Boole library",
    py_modules=["LOTGB"],
    # Include the vendored `showast` package so an editable install
    # exposes it in the kernel/site-packages and works regardless of
    # notebook working directory.
    packages=find_packages(include=['showast', 'showast.*']),
    install_requires=["sympy"],
    python_requires=">=3.7",
)
