import json
from pathlib import Path
from time import perf_counter

from agent._core import search_rust
from agent.engine.search import search_python

DEPTHS = (1, 2, 3)


def compare_engines():
    root = Path(__file__).parent.parent
    lines = [
        "| Case | Depth | Nodes | Python ms | Rust ms | Speedup | Same action |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]

    for path in sorted((root / "cases").glob("*.json")):
        case = json.loads(path.read_text())
        state_json = json.dumps(case["state"])

        for depth in DEPTHS:
            start = perf_counter()
            python_result = search_python(state_json, depth)
            python_ms = (perf_counter() - start) * 1000

            start = perf_counter()
            rust_result = search_rust(state_json, depth)
            rust_ms = (perf_counter() - start) * 1000

            if python_result.action is None or rust_result.action is None:
                continue

            python_action = (python_result.action.is_switch, python_result.action.index)
            rust_action = (rust_result.action.is_switch, rust_result.action.index)
            same = "yes" if python_action == rust_action else "no"

            lines.append(
                f"|{case['name']}|{depth}|{rust_result.nodes_processed}|{python_ms:.1f}|{rust_ms:.1f}"
                f"|{python_ms / rust_ms:.0f}x|{same}|"
            )

    table = "\n".join(lines) + "\n"
    print(table)

    results_folder = root / "results"
    results_folder.mkdir(exist_ok=True)
    (results_folder / "engines.md").write_text(table)


if __name__ == "__main__":
    compare_engines()
