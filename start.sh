#!/usr/bin/env bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
if [[ "$OSTYPE" == "darwin"* ]]; then
    exec "$DIR/scripts/start-macos.sh"
else
    exec "$DIR/scripts/start-linux.sh"
fi

