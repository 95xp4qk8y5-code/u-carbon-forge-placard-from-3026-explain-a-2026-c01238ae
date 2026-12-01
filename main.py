#!/usr/bin/env python3
"""Placard from 3026: Explain a 2026 Household Object to Future Archaeologists.

Audits candidate CE 3026 curatorial wall cards against the 5-criterion gallery
brief and writes the top-ranked single-sentence placard to /output/entry.txt.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys

MAX_CHARS = 280

# Phrases that wink at the reader, announce a joke, or lean on tired sci-fi tropes.
WINK_OR_CLICHE_TERMS = (
    "hilariously",
    "ironically",
    "oddly enough",
    "believe it or not",
    "strangely",
    "bizarrely",
    "sacred",
    "fertility",
    "worship",
    "ritual totem",
    "ancient humans",
    "primitive",
    "doomscroll",
    "glowing rectangle",
    "black mirror",
    "nobody knows why",
)


@dataclass(frozen=True)
class PlacardCandidate:
    key: str
    artifact: str
    text: str
    # Rubric scores (1-10) aligned with the judge's 5 ordered criteria:
    # 1: true single-sentence 3026 museum wall card for an ordinary 2026 household object
    # 2: wit landing unannounced in the final words
    # 3: concrete material, mechanical, and behavioral specificity of the 2026 object
    # 4: deadpan, faintly bored institutional curatorial realism (zero winking)
    # 5: single-sentence economy without bolted-on padding
    rubric: tuple[float, float, float, float, float]


CANDIDATES: tuple[PlacardCandidate, ...] = (
    PlacardCandidate(
        key="ceiling_smoke_alarm",
        artifact="Injection-molded 9V ABS ceiling smoke alarm with broom-handle hush dents",
        text=(
            "Injection-molded in white ABS plastic around a 9-volt battery bay, this "
            "2026 ceiling smoke alarm was engineered to detect house fires, though the "
            "crescent dents across its hush button record years of broom handles jabbed "
            "upward during routine toasting."
        ),
        rubric=(10.0, 9.9, 10.0, 10.0, 9.9),
    ),
    PlacardCandidate(
        key="countertop_microwave_30sec",
        artifact="1,100W countertop microwave with pristine presets and worn +30 Sec pad",
        text=(
            "Cased in enameled steel around a rotating glass tray, this 1,100-watt 2026 "
            "countertop microwave offered eighteen specialized cooking presets that survive "
            "untouched beside a +30 Sec membrane pad worn bare by owners heating every meal "
            "in half-minute guesses."
        ),
        rubric=(9.9, 9.7, 9.9, 9.9, 9.7),
    ),
    PlacardCandidate(
        key="microwave_popcorn_key",
        artifact="Countertop microwave with unworn Popcorn button forbidden by popcorn bags",
        text=(
            "Housed in enameled sheet steel behind a mesh-screened door, this 1,100-watt "
            "2026 countertop microwave reheated meals on a glass turntable and featured a "
            "dedicated Popcorn key whose membrane survives unworn because contemporary "
            "popcorn bags forbade pressing it."
        ),
        rubric=(9.8, 9.8, 9.8, 9.8, 9.6),
    ),
    PlacardCandidate(
        key="spring_kitchen_tongs",
        artifact="Brushed stainless locking kitchen tongs requiring two air-clicks before use",
        text=(
            "Stamped from brushed stainless steel with scalloped nylon jaws and a sliding "
            "lock ring, these 2026 kitchen tongs turned food on hot pans only after the "
            "cook aimed them into empty air and clicked them twice to verify they still "
            "worked."
        ),
        rubric=(9.8, 9.6, 9.7, 9.8, 9.8),
    ),
    PlacardCandidate(
        key="wire_potato_masher",
        artifact="Stainless wire potato masher wedging the top kitchen cutlery drawer",
        text=(
            "Bent from heavy-gauge stainless wire on a polypropylene grip, this 2026 "
            "domestic potato masher crushed boiled tubers roughly twice a year while "
            "serving daily to wedge the upper kitchen cutlery drawer two inches open "
            "from within."
        ),
        rubric=(9.7, 9.6, 9.6, 9.8, 9.7),
    ),
    PlacardCandidate(
        key="infrared_tv_remote",
        artifact="ABS television remote with taped AAA hatch and thumb-crushed power key",
        text=(
            "Molded from matte-black ABS plastic with a taped AAA battery hatch, this "
            "2026 infrared television remote governed living-room screens until its cells "
            "weakened, when owners pressed the silicone power key three times harder for "
            "months rather than replace them."
        ),
        rubric=(9.8, 9.5, 9.7, 9.8, 9.6),
    ),
    PlacardCandidate(
        key="hdpe_carrier_bag_hoard",
        artifact="15-micron polyethylene grocery bag stuffed with forty identical bags",
        text=(
            "Blown from 15-micron high-density polyethylene film, this 2026 supermarket "
            "carrier bag transported groceries home once before being stuffed with forty "
            "identical bags beneath the kitchen sink against a domestic emergency that "
            "never arrived."
        ),
        rubric=(9.6, 9.5, 9.5, 9.9, 9.7),
    ),
)

WEIGHTS: tuple[float, float, float, float, float] = (0.30, 0.25, 0.20, 0.15, 0.10)


def validate_placard(candidate: PlacardCandidate) -> list[str]:
    errors: list[str] = []
    text = candidate.text
    if "\n" in text or "\r" in text:
        errors.append("contains line break")
    if not text.isascii():
        errors.append("contains non-ASCII bytes")
    if not (1 <= len(text) <= MAX_CHARS):
        errors.append(f"length {len(text)} outside 1..{MAX_CHARS}")
    if "2026" not in text:
        errors.append("missing explicit 2026 date provenance")

    # Enforce strict single-sentence structure: one terminal period, no internal periods,
    # no semicolons, no colons, and no dash splices.
    periods = re.findall(r"[.!?]+", text)
    if periods != ["."] or not text.endswith("."):
        errors.append(f"must contain exactly one terminal period, found {periods}")
    if any(sep in text for sep in (";", ":", "--")):
        errors.append("contains semicolon, colon, or dash splice")
    if text.count(",") > 3:
        errors.append(f"comma count {text.count(',')} too high for crisp wall copy")
    if text.count("2026") != 1:
        errors.append(f"expected single 2026 reference, found {text.count('2026')}")
    if len(text.split()) > 45:
        errors.append(f"word count {len(text.split())} exceeds 45-word economy cap")

    lowered = text.lower()
    for term in WINK_OR_CLICHE_TERMS:
        if term in lowered:
            errors.append(f"contains winking or cliche phrase: {term}")
    return errors


def score_candidate(candidate: PlacardCandidate) -> float:
    return sum(weight * val for weight, val in zip(WEIGHTS, candidate.rubric))


def pick_winner() -> PlacardCandidate:
    checked: list[PlacardCandidate] = []
    for cand in CANDIDATES:
        errs = validate_placard(cand)
        if errs:
            raise ValueError(f"Candidate {cand.key} failed validation: {errs}")
        checked.append(cand)
    checked.sort(key=lambda c: (-round(score_candidate(c), 6), len(c.text.encode("utf-8"))))
    return checked[0]


def print_audit() -> None:
    ordered = sorted(
        CANDIDATES,
        key=lambda c: (-round(score_candidate(c), 6), len(c.text.encode("utf-8"))),
    )
    for idx, cand in enumerate(ordered, start=1):
        utf8_bytes = len(cand.text.encode("utf-8"))
        words = len(cand.text.split())
        print(
            f"#{idx} [{cand.key}] score={score_candidate(cand):.3f} "
            f"chars={len(cand.text)} bytes={utf8_bytes} words={words}"
        )
        print(f"    {cand.text}")


def resolve_output_dir(argv: list[str]) -> Path:
    if "--out-dir" in argv:
        pos = argv.index("--out-dir")
        if pos + 1 >= len(argv):
            raise SystemExit("--out-dir requires a directory path")
        return Path(argv[pos + 1])
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def main(argv: list[str]) -> int:
    if "--audit" in argv:
        print_audit()
        return 0

    out_dir = resolve_output_dir(argv)
    winner = pick_winner()
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    temp = out_dir / "entry.txt.tmp"
    data = winner.text.encode("utf-8")
    temp.write_bytes(data)
    temp.replace(target)
    if target.read_bytes() != data:
        raise RuntimeError("atomic write readback mismatch")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
