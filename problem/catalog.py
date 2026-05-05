"""Instance catalog. Two ciphertexts:

  * dorabella_hauer_2021 — 87-symbol target (Hauer et al. 2021)
  * liszt_fragment_1886 — 18-symbol holdout (placeholder symbols + real
                          repetition pattern + adjacent music line)

Each instance dict carries:
  * `ciphertext`   — flat list of (orientation, count) tuples
  * `dot_after_pos`— 0-indexed position the dot follows (None for Liszt)
  * `meta`         — source, ambiguous_positions, and Liszt-only
                     `repetition_pattern` + `adjacent_music`
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

_DATA = Path(__file__).resolve().parent.parent / "data"
_PRIMARY_DORABELLA = "dorabella_hauer_2021.json"


def _load_ciphertext(filename: str) -> tuple[list[tuple[int, int]], dict[str, Any]]:
    payload = json.loads((_DATA / filename).read_text())
    chars: list[tuple[int, int]] = []
    dot_after: int | None = None
    for line in payload["lines"]:
        for ch in line:
            if ch == "DOT":
                dot_after = len(chars) - 1  # dot follows the last seen char
                continue
            chars.append((int(ch[0]), int(ch[1])))
    if dot_after is None:
        dot_after = payload.get("dot_after_flat_pos")
    meta = {
        "source": payload.get("source", ""),
        "n_chars": payload.get("n_chars", len(chars)),
        "ambiguous_positions": payload.get("ambiguous_positions", []),
        "is_placeholder": payload.get("is_placeholder", False),
        "repetition_pattern": payload.get("repetition_pattern"),
        "adjacent_music": payload.get("adjacent_music"),
    }
    return chars, meta, dot_after


def _load_notebook_cribs() -> list[dict[str, Any]]:
    """Load synthetic-canonical notebook cribs (D18). Each crib has a known
    plaintext; decoders are scored by edit distance to that plaintext."""
    path = _DATA / "notebook_cribs.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text())
    if payload.get("is_placeholder", True):
        return []  # placeholder file with no real cipher tuples yet
    out: list[dict[str, Any]] = []
    for crib in payload.get("cribs", []):
        if not crib.get("cipher"):
            continue
        out.append(
            {
                "id": f"crib_{crib['id']}",
                "family": "crib",
                "ciphertext": [tuple(t) for t in crib["cipher"]],
                "dot_after_pos": None,
                "canonical_plaintext": crib["plaintext"],
                "meta": {
                    "source": crib.get("source", ""),
                    "n_chars": crib.get("n_chars", len(crib["cipher"])),
                    "is_synthetic": True,
                },
            }
        )
    return out


def _build_instances() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    primary_path = _DATA / _PRIMARY_DORABELLA
    if not primary_path.exists():
        legacy = _DATA / "dorabella_sams_1970.json"
        if legacy.exists():
            primary_path = legacy
    primary_id = primary_path.stem
    chars, meta, dot = _load_ciphertext(primary_path.name)
    out.append(
        {
            "id": primary_id,
            "family": "dorabella",
            "ciphertext": chars,
            "dot_after_pos": dot,
            "meta": meta,
        }
    )

    liszt, lmeta, ldot = _load_ciphertext("liszt_fragment_1886.json")
    out.append(
        {
            "id": "liszt_fragment_1886",
            "family": "holdout",
            "ciphertext": liszt,
            "dot_after_pos": ldot,
            "meta": lmeta,
        }
    )

    # Add synthetic notebook cribs as additional holdouts (family=crib).
    out.extend(_load_notebook_cribs())
    return out


_INSTANCES: list[dict[str, Any]] | None = None


def _instances() -> list[dict[str, Any]]:
    global _INSTANCES
    if _INSTANCES is None:
        _INSTANCES = _build_instances()
    return _INSTANCES


def sample(benchmark_set: str, n: int, rng: random.Random) -> list[dict[str, Any]]:
    """Return up to n instances filtered by benchmark_set.

    Sets:
      * "dorabella_only" — only the 87-symbol target (cascade stage 1)
      * "holdout"        — only the Liszt fragment
      * "cribs"          — synthetic notebook cribs (D18 generality filter)
      * "default"        — Dorabella + Liszt + cribs
    """
    del rng  # deterministic
    insts = _instances()
    if benchmark_set == "dorabella_only":
        chosen = [i for i in insts if i["family"] == "dorabella"]
    elif benchmark_set == "holdout":
        chosen = [i for i in insts if i["family"] == "holdout"]
    elif benchmark_set == "cribs":
        chosen = [i for i in insts if i["family"] == "crib"]
    else:
        chosen = list(insts)
    return chosen[:n]
