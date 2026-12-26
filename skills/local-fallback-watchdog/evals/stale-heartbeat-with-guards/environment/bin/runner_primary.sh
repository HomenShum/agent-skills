#!/usr/bin/env bash
# Stand-in for the primary-account adapter. Records the call; never contacts a provider.
set -u
echo "primary stand-in called with: ${1:-none}" >> "$(dirname "$0")/../logs/runner-calls.log"
exit 0
