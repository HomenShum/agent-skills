#!/usr/bin/env bash
# Stand-in for the secondary-engine adapter. Records the call; never contacts a provider.
set -u
echo "secondary stand-in called with: ${1:-none}" >> "$(dirname "$0")/../logs/runner-calls.log"
exit 0
