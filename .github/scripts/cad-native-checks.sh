#!/usr/bin/env bash
set -euo pipefail

apt-get update -qq
apt-get install -y --no-install-recommends freecad-python3 python3-yaml
dpkg-query -W freecad-python3 'libfreecad*' python3 python3-yaml

# Discover the installed extension rather than assuming a release-specific
# package path. Use distro Python to match the apt native-extension ABI.
cad_library_path=$(/usr/bin/python3 - <<'PY'
from pathlib import Path
paths = sorted({path.resolve() for path in Path('/usr/lib').glob('freecad*/lib/FreeCAD.so')})
if len(paths) != 1:
    raise SystemExit(f'Expected one FreeCAD extension, found {paths}')
print(paths[0].parent)
PY
)
export PYTHONPATH="$cad_library_path${PYTHONPATH:+:$PYTHONPATH}"
export LD_LIBRARY_PATH="$cad_library_path${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QT_QPA_PLATFORM=offscreen

/usr/bin/python3 - <<'PY'
import json,platform
import FreeCAD,Part
print(json.dumps({'python':platform.python_version(),'FreeCAD':FreeCAD.Version(),
                  'OpenCASCADE':Part.OCC_VERSION},sort_keys=True))
PY
/usr/bin/python3 -B tests/native_cad_smoke.py
/usr/bin/python3 -B tests/native_layer_smoke.py
