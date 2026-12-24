"""Install the tiny codec registration hook beside the package."""
from pathlib import Path
from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPy(build_py):
    def run(self):
        super().run()
        self.copy_file("udav_codec.pth", str(Path(self.build_lib) / "udav_codec.pth"))

    def get_outputs(self, include_bytecode=1):
        return super().get_outputs(include_bytecode) + [
            str(Path(self.build_lib) / "udav_codec.pth")
        ]


setup(cmdclass={"build_py": BuildPy})
