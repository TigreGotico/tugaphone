"""``tugaphone==<version>``, then the installed packages that change the output as ``<Name>==<version>`` sorted by name, joined by ``;``."""
from __future__ import annotations

from functools import cache
from importlib.metadata import PackageNotFoundError, metadata, requires

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

# text2spoken reads numbers and dates through these two; tugaphone does not declare them.
TRANSITIVE = ("numtag", "chronologia")

def revision(lang: str = "pt-PT") -> str:
    """``tugaphone==<version>`` first, then ``<Name>==<version>`` for each installed dependency, numtag and chronologia.

    The packages are sorted by canonical name, and each name is spelled as the distribution metadata spells it.
    The value is the same for every ``lang``. A dependency that is not installed, or that an extra or a false
    environment marker excludes, is left out.
    """
    return _revision()


@cache
def _revision() -> str:
    names = set()
    for line in requires("tugaphone") or ():
        requirement = Requirement(line)
        if requirement.marker is None or requirement.marker.evaluate({"extra": ""}):
            names.add(canonicalize_name(requirement.name))
    pins = []
    for name in sorted((names | set(TRANSITIVE)) - {"tugaphone"}):
        try:
            pins.append(_pin(name))
        except PackageNotFoundError:
            pass
    return ";".join([_pin("tugaphone"), *pins])


def _pin(name: str) -> str:
    found = metadata(name)
    return f"{found['Name']}=={found['Version']}"
