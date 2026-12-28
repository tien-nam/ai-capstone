"""Small integration contract for verified component artifacts."""
from dataclasses import dataclass
from pathlib import Path

from capstone_tools.usda_exports import sha256

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Component:
    project: str
    capability: str
    artifact: str | None
    sha256: str | None

    def resolve(self, root=ROOT):
        if self.artifact is None and self.sha256 is None:
            return None
        if self.artifact is None or self.sha256 is None:
            raise ValueError("Artifact path and fingerprint must be provided together")
        path = (root / self.artifact).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f"Invalid evidence path for {self.project}")
        if sha256(path) != self.sha256:
            raise ValueError(f"Evidence fingerprint mismatch for {self.project}")
        return path
