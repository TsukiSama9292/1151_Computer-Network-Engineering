#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""Read-only AT-SPI locator for Linux X11/Qt apps (tested on Packet Tracer 9.0.1).

AT-SPI is used ONLY to read element names, roles, showing state and screen
extents.  This script never calls do_action() -- triggering UI actions through
AT-SPI can block D-Bus replies when the action opens a modal dialog.  Send all
input with xtest.py (real XTest events) instead.

Usage:
  python3 atspi_probe.py apps
  python3 atspi_probe.py tree [--app NAME] [--limit N] [--all]
  python3 atspi_probe.py find NAME [--role ROLE] [--contains] [--all]
                                [--app NAME] [--json] [--index I]

Importable API:
  from wifi_security.cases.atspi_probe import find, center, get_app, visible_nodes
  cx, cy = center("AccessPoint-PT", role="check box")
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

try:
    import gi

    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi
except Exception as exc:  # pragma: no cover - environment dependent
    print(f"AT-SPI unavailable: {exc}", file=sys.stderr)
    raise SystemExit(2)

DEFAULT_APP = "Cisco Packet Tracer"


def get_desktop():
    return Atspi.get_desktop(0)


def list_apps() -> list[dict[str, Any]]:
    desktop = get_desktop()
    apps = []
    for i in range(desktop.get_child_count()):
        try:
            app = desktop.get_child_at_index(i)
            if app is None:
                continue
            apps.append(
                {
                    "index": i,
                    "name": app.get_name() or "",
                    "children": app.get_child_count(),
                }
            )
        except Exception:
            continue
    return apps


def get_app(name: str = DEFAULT_APP):
    """Return the first AT-SPI application whose name matches *name*."""
    desktop = get_desktop()
    candidates = []
    for i in range(desktop.get_child_count()):
        try:
            app = desktop.get_child_at_index(i)
        except Exception:
            continue
        if app is None:
            continue
        aname = app.get_name() or ""
        if aname == name:
            return app
        if name.lower() in aname.lower():
            candidates.append(app)
    if candidates:
        return candidates[0]
    raise LookupError(f"AT-SPI application not found: {name!r}")


def _node_info(node, depth: int) -> dict[str, Any] | None:
    try:
        role = node.get_role_name() or ""
        name = node.get_name() or ""
    except Exception:
        return None
    try:
        rect = node.get_extents(Atspi.CoordType.SCREEN)
        x, y, w, h = int(rect.x), int(rect.y), int(rect.width), int(rect.height)
    except Exception:
        x = y = w = h = 0
    try:
        showing = bool(
            node.get_state_set().contains(Atspi.StateType.SHOWING)
        )
    except Exception:
        showing = False
    return {
        "depth": depth,
        "role": role,
        "name": name,
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "cx": x + w // 2,
        "cy": y + h // 2,
        "showing": showing,
    }


def walk(app, max_nodes: int = 5000) -> list[dict[str, Any]]:
    """Walk the whole tree and return node info dicts (including hidden)."""
    nodes: list[dict[str, Any]] = []
    stack = [(app, 0)]
    while stack and len(nodes) < max_nodes:
        node, depth = stack.pop()
        info = _node_info(node, depth)
        if info is None:
            continue
        nodes.append(info)
        try:
            count = node.get_child_count()
        except Exception:
            count = 0
        # Reverse push preserves document order on pop.
        for j in range(count - 1, -1, -1):
            try:
                child = node.get_child_at_index(j)
            except Exception:
                child = None
            if child is not None:
                stack.append((child, depth + 1))
    return nodes


def visible_nodes(
    app_name: str = DEFAULT_APP, include_all: bool = False
) -> list[dict[str, Any]]:
    app = get_app(app_name)
    nodes = walk(app)
    if include_all:
        return nodes
    return [
        n
        for n in nodes
        if n["showing"] and n["w"] > 0 and n["h"] > 0 and n["name"]
    ]


def find(
    name: str,
    role: str | None = None,
    exact: bool = True,
    include_all: bool = False,
    app_name: str = DEFAULT_APP,
) -> list[dict[str, Any]]:
    """Find visible named nodes by name (exact by default) and optional role."""
    out = []
    for n in visible_nodes(app_name=app_name, include_all=include_all):
        if exact:
            if n["name"] != name:
                continue
        elif name.lower() not in n["name"].lower():
            continue
        if role is not None and role.lower() not in n["role"].lower():
            continue
        out.append(n)
    return out


def center(
    name: str,
    role: str | None = None,
    exact: bool = True,
    app_name: str = DEFAULT_APP,
    index: int = 0,
) -> tuple[int, int]:
    """Return the screen centre (cx, cy) of the matching visible element."""
    matches = find(name, role=role, exact=exact, app_name=app_name)
    if not matches:
        raise LookupError(f"element not found: {name!r} role={role!r}")
    if index >= len(matches):
        raise IndexError(f"index {index} out of range ({len(matches)} matches)")
    m = matches[index]
    return m["cx"], m["cy"]


def _print_nodes(nodes: list[dict[str, Any]]) -> None:
    for n in nodes:
        print(
            f"{n['depth']:>2} {n['role']:<18} {n['name']!r:<42} "
            f"({n['x']},{n['y']}) {n['w']}x{n['h']} "
            f"center=({n['cx']},{n['cy']}) showing={n['showing']}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("apps", help="list AT-SPI applications")

    p_tree = sub.add_parser("tree", help="list nodes of an application")
    p_tree.add_argument("--app", default=DEFAULT_APP)
    p_tree.add_argument("--limit", type=int, default=200)
    p_tree.add_argument("--all", action="store_true", help="include hidden/unnamed")
    p_tree.add_argument("--json", action="store_true")

    p_find = sub.add_parser("find", help="find an element and print its centre")
    p_find.add_argument("name")
    p_find.add_argument("--role", default=None)
    p_find.add_argument("--contains", action="store_true", help="substring match")
    p_find.add_argument("--all", action="store_true", help="include hidden/unnamed")
    p_find.add_argument("--app", default=DEFAULT_APP)
    p_find.add_argument("--json", action="store_true")
    p_find.add_argument("--index", type=int, default=0)

    args = parser.parse_args(argv)

    try:
        if args.cmd == "apps":
            for app in list_apps():
                print(f"{app['index']:>2} {app['name']!r} children={app['children']}")
            return 0

        if args.cmd == "tree":
            nodes = visible_nodes(args.app, include_all=args.all)
            nodes = nodes[: args.limit]
            if args.json:
                print(json.dumps(nodes, ensure_ascii=False, indent=2))
            else:
                _print_nodes(nodes)
            return 0

        if args.cmd == "find":
            matches = find(
                args.name,
                role=args.role,
                exact=not args.contains,
                include_all=args.all,
                app_name=args.app,
            )
            if args.json:
                print(json.dumps(matches, ensure_ascii=False, indent=2))
            elif not matches:
                print(
                    f"not found: {args.name!r} role={args.role!r}",
                    file=sys.stderr,
                )
            else:
                _print_nodes(matches)
                if 0 <= args.index < len(matches):
                    m = matches[args.index]
                    print(f"CENTER {m['cx']} {m['cy']}")
            return 0 if matches else 1
    except (LookupError, IndexError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
