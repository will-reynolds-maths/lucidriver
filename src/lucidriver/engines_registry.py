from pathlib import Path
from argparse import Namespace
from json import load, dump


def load_engines_registry(registry_path: Path) -> dict[str, list[str]]:
    try:
        with open(registry_path) as f:
            return load(f)
    except FileNotFoundError:
        raise RuntimeError(
            "No engine configuration found.\n\n"
            "Create one with:\n"
            "  python -m lucidriver engines add <name> <path>\n\n"
            "See README.md for details."
        )

def save_engines_registry(registry_path: Path, registry: dict[str, list[str]]) -> None:
    with open(registry_path, "w") as f:
        dump(registry, f, indent=2)

def handle_engines_list(registry_path: Path) -> None:
    registry = load_engines_registry(registry_path)

    if not registry:
        print("No engines configured.")
        return

    print("Configured engines:\n")
    for name, cmd in registry.items():
        print(f"{name}:")
        print(f"  command: {' '.join(cmd)}")

def handle_engines_add(registry_path: Path,
                       name: str,
                       binary_path: str,
                       options: list[str] = []
                       ) -> None:
    if not binary_path:
        raise RuntimeError("Engine command cannot be empty.")

    try:
        registry = load_engines_registry(registry_path)
    except RuntimeError:
        registry = {}

    if name in registry:
        raise RuntimeError(f"Engine '{name}' already exists.")
    options = [option.strip("!") for option in options]

    registry[name] = [binary_path] + options
    save_engines_registry(registry_path, registry)

    print(f"Added engine '{name}'.")

def handle_engines_remove(registry_path: Path, name: str) -> None:
    registry = load_engines_registry(registry_path)

    if name not in registry:
        raise RuntimeError(f"Engine '{name}' not found.")

    del registry[name]
    save_engines_registry(registry_path, registry)

    print(f"Removed engine '{name}'.")

def handle_engines_command(registry_path: Path, args: Namespace) -> None:
    if args.verb == "add":
        handle_engines_add(registry_path, args.name, args.path, args.options)
    elif args.verb == "remove":
        handle_engines_remove(registry_path, args.name)
    elif args.verb == "list":
        handle_engines_list(registry_path)