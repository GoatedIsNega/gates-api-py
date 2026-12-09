import importlib.util
import os

_DIR = os.path.dirname(os.path.abspath(__file__))
_SKIP = frozenset({"__init__.py", "base.py", "registry.py"})


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def discover():
    for root, dirs, files in os.walk(_DIR):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for filename in sorted(files):
            if not filename.endswith(".py") or filename in _SKIP:
                continue
            path = os.path.join(root, filename)
            rel = os.path.relpath(path, _DIR)
            name = "app.gates." + rel[:-3].replace(os.sep, ".")
            _load(path, name)
