"""Static provider implementation map.

The registry schema constrains ``implementation.module`` to a ``jcheng_skills``
module. This map is the explicit allow-list behind that pattern: a provider
cannot name an arbitrary importable module, and the package never needs a
dynamic import.
"""

from __future__ import annotations

from . import providers, replay, traditional

PROVIDER_MODULES: dict[str, object] = {
    "jcheng_skills.providers": providers,
    "jcheng_skills.traditional": traditional,
    "jcheng_skills.replay": replay,
}


def module_for(provider: dict) -> object:
    """Return the implementation module for one provider entry."""

    name = provider["implementation"]["module"]
    try:
        return PROVIDER_MODULES[name]
    except KeyError as error:
        raise KeyError(f"unregistered provider module {name!r}") from error
