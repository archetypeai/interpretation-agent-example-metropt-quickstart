#!/usr/bin/env python3
"""Delete what Stages 1 and 3 made on the platform. A dry run unless --yes.

    python run/cleanup.py           # what would be deleted
    python run/cleanup.py --yes     # delete it
    python run/cleanup.py --state other_state.json --yes

From the ids in out/interpret_state.json (Stage 3), then out/discover_state.json (Stage 1), in
the order each one frees the next: sessions
(cancelled first if still going; found from the deployment too, so ones this script
never recorded go as well), the deployment (stopped first), the package, the copy of od,
then the project if nothing else is left in it. Uploaded files stay. An id already gone
counts as done, so a rerun finishes an interrupted cleanup.
"""
from __future__ import annotations

import argparse
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import od_api  # noqa: E402
from common import OUT, read_json, rel, write_json  # noqa: E402


def gone(method: str, path: str, body=None) -> bool:
    """Make a call; True when it worked or the object is already gone (404)."""
    try:
        od_api.request(method, path, body, idempotent=True)   # only GET, DELETE, cancel and stop come here
        return True
    except SystemExit as e:
        if " -> 404" in str(e):
            return True
        print(f"    {e}")
        return False


def listed(path: str) -> list:
    try:
        return od_api.list_all(path)
    except SystemExit:
        return []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", type=Path, help="one state file; default: Stage 3's, then Stage 1's")
    ap.add_argument("--yes", action="store_true", help="delete; without it, only list")
    args = ap.parse_args()
    states = [args.state] if args.state else [p for p in (OUT / "interpret_state.json", OUT / "discover_state.json")
                                               if p.exists()]
    if not states:
        raise SystemExit("nothing to clean up: no state file in out/")
    ok = True
    for path in states:
        print(f"== {rel(path)}")
        ok &= clean(path, args.yes) == 0
    return 0 if ok else 1


def clean(state: Path, yes: bool) -> int:
    args = argparse.Namespace(state=state, yes=yes)
    st = read_json(args.state)
    od_api.check_key()
    if st.get("endpoint") and st["endpoint"] != od_api.root():
        raise SystemExit(f"{rel(args.state)} is for {st['endpoint']}, not {od_api.root()}")

    deployments = {st["deployment"]} if st.get("deployment") else set()
    if st.get("package"):   # every deployment of the package, not only the last one recorded
        deployments |= {d["id"] for d in listed(f"/agents/deployments?package_id={st['package']}")
                        if d.get("package_id", st["package"]) == st["package"]}
    sessions = {r["session"] for r in st.get("runs", {}).values() if r.get("session")}
    for d in deployments:
        sessions |= {s["id"] for s in listed(f"/agents/sessions?deployment_id={d}") if s.get("deployment_id", d) == d}
    plan = [*(("session", s) for s in sorted(sessions)), *(("deployment", d) for d in sorted(deployments)),
            ("package", st.get("package")), ("blueprint", st.get("blueprint")), ("project", st.get("project"))]
    plan = [(k, v) for k, v in plan if v]
    for kind, oid in plan:
        print(f"  {kind:<10} {oid}")
    if not args.yes:
        print(f"\ndry run: {len(plan)} objects; rerun with --yes to delete them")
        return 0

    ok = True
    for kind, oid in plan:
        if kind == "session":
            if od_api.status_of(f"/agents/sessions/{oid}") in {"pending", "running", "paused"}:
                gone("POST", f"/agents/sessions/{oid}/cancel", {})
            done = gone("DELETE", f"/agents/sessions/{oid}")
        elif kind == "deployment":
            if od_api.status_of(f"/agents/deployments/{oid}") not in {None, "stopped", "failed"}:
                gone("POST", f"/agents/deployments/{oid}/stop", {})
            done = gone("DELETE", f"/agents/deployments/{oid}")
        elif kind == "package":
            done = gone("DELETE", f"/agents/packages/{oid}")
        elif kind == "blueprint":
            done = gone("DELETE", f"/agents/blueprints/{oid}")
        else:
            try:
                left = od_api.request("GET", f"/agents/blueprints?project_id={oid}&limit=10")["data"]
            except SystemExit as e:
                print(f"    {e}")
                left = None
            if left:
                print(f"  kept    project {oid}: it still holds {len(left)} other blueprint(s)")
                continue
            done = left is not None and gone("DELETE", f"/projects/{oid}")
        print(f"  {'deleted' if done else 'FAILED '} {kind} {oid}")
        ok &= done
    if ok:
        args.state.rename(args.state.with_suffix(".deleted.json"))
        print(f"\nall deleted; {rel(args.state)} moved aside")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
