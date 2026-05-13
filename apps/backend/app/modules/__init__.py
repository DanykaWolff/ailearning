"""Vertical business modules."""

from importlib import import_module

MODEL_MODULES = (
    "app.modules.auth.models",
    "app.modules.user.models",
    "app.modules.ai.models",
    "app.modules.learning.models",
    "app.modules.pet.models",
    "app.modules.system.models",
)


def import_all_models() -> None:
    for module_name in MODEL_MODULES:
        import_module(module_name)
