# kleinbem/skills

default:
    @just --list

# Refresh the contribution skills with a local agent (AGENT=claude|goose); scope = part of a skill name
refresh-skills scope="":
    scripts/refresh-skills.sh {{ quote(scope) }}

# What CI runs: skill structure, script tests, then the marketplace and every plugin
check:
    nix shell --impure --expr 'with import <nixpkgs> {}; python3.withPackages (p: [p.pyyaml])' -c bash -c 'python3 scripts/check-skills.py && python3 scripts/test-scripts.py'
    claude plugin validate .
