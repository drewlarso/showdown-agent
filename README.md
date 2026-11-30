# Showdown Battle Agent

An expectimax agent that plays Gen 9 Random Battles on Pokemon Showdown. The search and simulator are written in Rust, with a Python version kept for testing.

## Requirements

- Python 3.14+
- `uv`
- Cargo
- A local Showdown server (for running the gauntlet)

A local Showdown server can be installed using the following commands:

```bash
git clone https://github.com/smogon/pokemon-showdown
cd pokemon-showdown
npm install
cp config/config-example.js config/config.js
node pokemon-showdown start --no-security
```

## Commands

```bash
uv sync
make stubs        # builds the rust search and makes it importable from python
make randbats     # downloads set data to data/randbats.json
make test         # runs all unit tests
make run_cases    # runs through the 10 cases in cases/ at depth 1, 2, 3, and 4
make run          # runs the agents against the gauntlet, used for the benchmarks
```

`make stubs` needs to be run again after any changes to the rust code.

The number of games per opponent and which agents get run are set at the top of `src/agent/main.py`.
