"""Fail if an installed package's licence is not on the accepted list, so the owner decides first.

usage: check_licences.py worker                          (inside the worker's environment)
       pnpm -r licenses list --json | check_licences.py web

It sees packages only. AI model weights and songs have their own terms: check those by hand.
"""

import json
import re
import sys
from importlib.metadata import distributions

# Licences that allow commercial use without asking us to publish our own code.
ACCEPTED = re.compile(
    r"(MIT(-0|-CMU)?|ISC|0BSD|Zlib|Unlicense|WTFPL|HPND|CC0-1\.0|CC-BY-[34]\.0|BlueOak-1\.0\.0"
    r"|BSD(-[\w.]+)*|Apache[- ]2(\.0)?|MPL[- ]2\.0|Python-2\.0|PSF(-2\.0|L)?|Artistic-2\.0"
    r"|LGPL-[\d.]+(-only|-or-later|\+)?|OFL-1\.1|BSL-1\.0|Unicode-3\.0|Unicode-DFS-2016"
    r"|(The )?(MIT|BSD) License|Apache (Software )?License(,? (Version )?2\.0)?"
    r"|ISC License( \(ISCL\))?|Python Software Foundation License"
    r"|Mozilla Public License 2\.0 \(MPL 2\.0\))",
    re.IGNORECASE,
)
BLOCKED = re.compile(
    r"non-?\s?commercial|\bCC[- ]BY[- ](NC|ND)|\bA?GPL|(?<!Lesser )General Public License|Affero"
    r"|\bSSPL|Server Side Public|\bBUSL|Business Source|Commons Clause|PolyForm|Elastic"
    r"|UNLICENSED|Proprietary|All rights reserved|Educational",
    re.IGNORECASE,
)
OWN = {"reelmaker-worker", "reelmaker", "web", "@reelmaker/schemas"}
# Packages checked by hand: name -> the licence found and where. Add one only with the owner's OK.
REVIEWED: dict[str, str] = {}


def accepted(licence: str) -> bool:
    """True if the licence, or an expression such as "(MIT OR GPL-3.0) AND ISC", is fine to use."""
    text = re.sub(r"\s+WITH\s+[\w.-]+", "", licence.strip())
    if ACCEPTED.fullmatch(text):
        return True
    tokens = re.findall(r"[()]|[^\s()]+", text)
    at = 0

    def term() -> bool:
        nonlocal at
        token = tokens[at]
        at += 1
        if token != "(":
            return ACCEPTED.fullmatch(token) is not None
        value = either()
        at += 1  # the closing bracket
        return value

    def both() -> bool:
        nonlocal at
        value = term()
        while at < len(tokens) and tokens[at] == "AND":
            at += 1
            value = term() and value
        return value

    def either() -> bool:
        nonlocal at
        value = both()
        while at < len(tokens) and tokens[at] == "OR":
            at += 1
            value = both() or value
        return value

    try:
        return either() and at == len(tokens)
    except IndexError:
        return False


def problem(name: str, fields: list[str]) -> str | None:
    """`fields` are the licence statements a package makes. One bad statement is enough to ask."""
    if name in OWN or name in REVIEWED:
        return None
    good = [f for f in fields if accepted(f)]
    bad = [f for f in fields if f not in good and BLOCKED.search(f)]
    if good and not bad:
        return None
    shown = " ".join((bad or fields or [""])[0].split())[:100]
    return f"{name}: {shown or 'no licence stated'}"


def worker_packages() -> list[tuple[str, list[str]]]:
    found: list[tuple[str, list[str]]] = []
    for dist in distributions():
        meta = dist.metadata
        classifiers = [
            c.split("::")[-1].strip()
            for c in meta.get_all("Classifier") or []
            if c.startswith("License ::")
        ]
        expression = meta.get("License-Expression")
        fields = [expression] if expression else [meta.get("License") or "", *classifiers]
        found.append((meta["Name"], [f for f in fields if f]))
    return found


def web_packages(report: dict[str, list[dict[str, str]]]) -> list[tuple[str, list[str]]]:
    return [(p["name"], [licence]) for licence, group in report.items() for p in group]


if __name__ == "__main__":
    worker = sys.argv[1:] == ["worker"]
    packages = worker_packages() if worker else web_packages(json.load(sys.stdin))
    if len(packages) < 10:
        sys.exit(f"Only {len(packages)} packages found, so this did not see the real list.")
    if bad := sorted({p for name, fields in packages if (p := problem(name, fields))}):
        print("These packages need a licence decision from the owner:", *bad, sep="\n  ")
        sys.exit(1)
    print(f"{len(packages)} packages checked. All licences are on the accepted list.")
