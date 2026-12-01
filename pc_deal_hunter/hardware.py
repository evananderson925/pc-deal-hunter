"""Detect CPU/GPU in a deal title and look up its target price (targets.toml).

Detection only recognises models we list here. Anything else is reported as
unknown rather than guessed. Add models to the lists as new hardware ships.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from pc_deal_hunter.search_terms import normalize

DEFAULT_TARGETS_PATH = Path(__file__).resolve().parent.parent / "targets.toml"

# Normalized token -> display name. Tokens come from search_terms.normalize, so
# "RX 9070 XT", "9070XT" and "9070-XT" are all "9070xt".
CPUS = {
    "9950x3d": "Ryzen 9 9950X3D", "9900x3d": "Ryzen 9 9900X3D", "9850x3d": "Ryzen 7 9850X3D",
    "9800x3d": "Ryzen 7 9800X3D", "7800x3d": "Ryzen 7 7800X3D", "7600x3d": "Ryzen 5 7600X3D",
}
GPUS = {
    "9070xt": "RX 9070 XT", "9070gre": "RX 9070 GRE", "9070": "RX 9070", "9060xt": "RX 9060 XT",
    "5090": "RTX 5090", "5080": "RTX 5080", "5070ti": "RTX 5070 Ti", "5070": "RTX 5070",
    "5060ti": "RTX 5060 Ti", "5060": "RTX 5060",
}


def _key(text: str, table: dict[str, str]) -> str | None:
    found = [t for t in normalize(text) if t in table]
    return found[0] if len(found) == 1 else None


@dataclass(frozen=True)
class Hardware:
    cpu: str | None  # normalized token, e.g. "9800x3d"; None = not detected
    gpu: str | None
    conflict: bool = False  # title mentions more than one CPU or GPU (bundles, "or" deals)

    def label(self) -> str:
        cpu = CPUS.get(self.cpu, "CPU unknown") if self.cpu else "CPU unknown"
        gpu = GPUS.get(self.gpu, "GPU unknown") if self.gpu else "GPU unknown"
        return f"{cpu} + {gpu}" + (" (title lists several options)" if self.conflict else "")


def detect(title: str) -> Hardware:
    words = normalize(title)
    cpus = [t for t in words if t in CPUS]
    gpus = [t for t in words if t in GPUS]
    return Hardware(
        cpu=cpus[0] if len(cpus) == 1 else None,
        gpu=gpus[0] if len(gpus) == 1 else None,
        conflict=len(cpus) > 1 or len(gpus) > 1,
    )


def load_targets(path: Path = DEFAULT_TARGETS_PATH) -> dict[tuple[str, str], Decimal]:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    targets = {}
    for row in data.get("target", []):
        cpu, gpu = _key(row["cpu"], CPUS), _key(row["gpu"], GPUS)
        if cpu is None or gpu is None:
            raise ValueError(f"targets.toml: unrecognised cpu/gpu in {row}")
        targets[(cpu, gpu)] = Decimal(str(row["max_price"]))
    return targets


def target_for(hw: Hardware, targets: dict[tuple[str, str], Decimal]) -> Decimal | None:
    if hw.cpu is None or hw.gpu is None:
        return None
    return targets.get((hw.cpu, hw.gpu))
