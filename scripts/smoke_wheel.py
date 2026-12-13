"""Install exactly one CI wheel in an isolated venv and test the public API."""

import argparse
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", nargs="?", type=Path, default=Path("dist"))
    args = parser.parse_args()
    wheels = sorted(args.dist.resolve().glob("*.whl"))
    if len(wheels) != 1:
        parser.error(f"expected exactly one wheel in {args.dist}, found {len(wheels)}")

    with TemporaryDirectory() as directory:
        root = Path(directory)
        env = root / "venv"
        venv.EnvBuilder(with_pip=True).create(env)
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run(
            [str(python), "-I", "-m", "pip", "--isolated", "install",
             "--no-index", "--no-deps", str(wheels[0])],
            cwd=root,
            check=True,
        )
        code = """
import base64
from importlib.metadata import version
import platform
import sys

import ultrabase64 as ub

assert ub.__version__ == version("ultrabase64"), ub.__version__
# Check padding, empty buffers, and the paths on both sides of the
# multithreading threshold; compare with an independent implementation.
threshold = ub.MULTITHREAD_THRESHOLD
pattern = bytes(range(256))
sizes = (0, 1, 2, 3, 257, threshold - 1, threshold, threshold + 1, 2**20 + 2)
for size in sizes:
    data = (pattern * ((size + 255) // 256))[:size]
    expected = base64.b64encode(data)
    assert ub.encode(data) == expected.decode("ascii"), ("encode", size)
    assert ub.encode_bytes(data) == expected, ("encode_bytes", size)
    assert ub.decode(expected.decode("ascii")) == data, ("decode", size)
print(f"Wheel {ub.__version__} passed on {sys.implementation.name} "
      f"{platform.python_version()} / {platform.machine()}")
"""
        subprocess.run([str(python), "-I", "-c", code], cwd=root, check=True)


if __name__ == "__main__":
    main()
