#!/usr/bin/env python3
"""Create reproducible per-plugin release ZIPs and checksums from this checkout."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]


def package(output):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    release=json.loads((ROOT/'marketplace-release.json').read_text());hashes={}
    for name,version in sorted(release['plugins'].items()):
        source=ROOT/'plugins'/name
        manifest=json.loads((source/'.codex-plugin/plugin.json').read_text())
        if manifest['version']!=version:raise ValueError('Plugin/release version mismatch')
        target=output/f'{name}-{version}.zip'
        with ZipFile(target,'w',compression=ZIP_DEFLATED) as archive:
            for path in sorted(source.rglob('*')):
                if not path.is_file() or '__pycache__' in path.parts or path.suffix in {'.pyc','.pyo'}:continue
                if path.is_symlink():raise ValueError('Plugin package contains symlink')
                info=ZipInfo(path.relative_to(source).as_posix(),date_time=(1980,1,1,0,0,0))
                info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
                archive.writestr(info,path.read_bytes())
        hashes[target.name]=hashlib.sha256(target.read_bytes()).hexdigest()
    (output/'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name,digest in sorted(hashes.items())))
    (output/'marketplace-release.json').write_text(json.dumps(release,indent=2)+'\n')
    return hashes


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path)
    print(json.dumps(package(parser.parse_args().output),sort_keys=True))
