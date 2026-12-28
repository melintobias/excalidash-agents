#!/usr/bin/env bash
# Print the command that runs Python 3.10 or later.
for python in python3 python; do
  # On Windows, python3 can be a stub that only opens the Store.
  if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    echo "$python"
    exit
  fi
done
echo "Python 3.10 or later is needed." >&2
exit 1
