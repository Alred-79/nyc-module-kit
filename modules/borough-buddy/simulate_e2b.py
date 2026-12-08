"""Run the matcher on a simulated neighbourhood inside an E2B sandbox.

    pip install e2b-code-interpreter
    E2B_API_KEY=... python3 modules/borough-buddy/simulate_e2b.py --residents 200 --seed 7

--local runs the same simulation on this machine (no E2B, no key) for comparison.
Only made-up residents are used; the sandbox has internet disabled and is destroyed.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from matching import find_candidate_groups  # noqa: E402
from residents import make_residents  # noqa: E402
from sponsor_tools import simulate_neighborhood_e2b  # noqa: E402


def simulate_locally(n, seed):
    rows = make_residents(n, seed)
    groups = find_candidate_groups(rows)
    return {"resident_count": len(rows), "group_count": len(groups),
            "placed_count": sum(len(g["member_ids"]) for g in groups)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--residents", type=int, default=200)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--local", action="store_true", help="run without E2B")
    args = parser.parse_args(argv)
    if not args.local and not os.environ.get("E2B_API_KEY"):
        parser.error("set E2B_API_KEY in the environment, or pass --local")
    result = (simulate_locally(args.residents, args.seed) if args.local
              else simulate_neighborhood_e2b(args.residents, args.seed))
    print(json.dumps({"where": "local" if args.local else "e2b", **result}))


if __name__ == "__main__":
    main()
