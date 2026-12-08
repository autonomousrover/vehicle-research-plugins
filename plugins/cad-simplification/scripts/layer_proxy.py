#!/usr/bin/env python3
"""Add an explicitly conceptual box layer to a copy of a native FreeCAD model."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile


def read_layer(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON key: {key}')
            result[key] = value
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=unique)


def require_self_contained(source):
    try:
        with ZipFile(source) as archive:
            entries = [item for item in archive.infolist() if item.filename == 'Document.xml']
            if len(entries) != 1 or entries[0].file_size > 8 * 1024 * 1024:
                raise ValueError('expected one Document.xml no larger than 8 MiB')
            document = ET.fromstring(archive.read(entries[0]))
    except (BadZipFile, ET.ParseError, KeyError) as error:
        raise ValueError('baseline is not a supported native FCStd archive') from error
    for node in document.iter():
        if node.tag.rsplit('}', 1)[-1] == 'XLink' and node.get('file', '').strip():
            raise ValueError('external document dependencies require a project-specific candidate builder')
        if node.get('type') == 'App::PropertyFile':
            if any(child.get('value', '').strip() for child in node.iter()):
                raise ValueError('external file dependencies require a project-specific candidate builder')


def validate_layer(layer):
    if not isinstance(layer, dict):
        raise ValueError('layer object required')
    if not isinstance(layer.get('id'), str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}', layer['id']):
        raise ValueError('layer id must be a FreeCAD object identifier')
    if layer.get('status', 'conceptual') != 'conceptual':
        raise ValueError('a proxy layer must remain conceptual')
    for field in ('origin_mm', 'size_mm'):
        values = layer.get(field)
        if not isinstance(values, list) or len(values) != 3:
            raise ValueError(f'{field} requires three explicit millimeter values')
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
            raise ValueError(f'{field} requires finite numbers')
        if field == 'size_mm' and any(v <= 0 for v in values):
            raise ValueError('size_mm values must be positive')
    return {'id': layer['id'], 'origin_mm': list(layer['origin_mm']),
            'size_mm': list(layer['size_mm']), 'status': 'conceptual'}


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def build(baseline, output, layer):
    """Run in FreeCAD's Python runtime, under the executing host's dispatcher."""
    layer = validate_layer(layer)
    baseline, output = Path(baseline).resolve(), Path(output)
    if baseline.suffix.lower() != '.fcstd' or not baseline.is_file():
        raise ValueError('an existing native FCStd baseline is required')
    if output.exists() or output.is_symlink():
        raise ValueError('output must be a new directory')
    require_self_contained(baseline)
    try:
        import FreeCAD as App
        import Part
    except ImportError as error:
        raise RuntimeError('FreeCAD Python runtime unavailable; no native result produced') from error
    source_hash = digest(baseline)
    output.mkdir(parents=True, exist_ok=False)
    candidate = output / 'candidate.FCStd'
    shutil.copyfile(baseline, candidate)
    document = None
    try:
        document = App.openDocument(str(candidate.resolve()))
        original_objects = {obj.Name: obj.TypeId for obj in document.Objects}
        if document.getObject(layer['id']) is not None:
            raise ValueError('layer object id already exists in the baseline')
        box = document.addObject('Part::Box', layer['id'])
        box.Label = f"CONCEPTUAL: {layer['id']}"
        box.Length, box.Width, box.Height = layer['size_mm']
        box.Placement.Base = App.Vector(*layer['origin_mm'])
        box.addProperty('App::PropertyString', 'SimplificationStatus')
        box.SimplificationStatus = 'conceptual'
        box.recompute()
        if box.Shape.isNull() or not box.Shape.isValid():
            raise RuntimeError('native proxy geometry is invalid')
        document.save()
        App.closeDocument(document.Name)
        document = None
        document = App.openDocument(str(candidate.resolve()))
        restored_objects = {obj.Name: obj.TypeId for obj in document.Objects if obj.Name != layer['id']}
        if original_objects != restored_objects:
            raise RuntimeError('baseline object inventory changed in the saved candidate')
        box = document.getObject(layer['id'])
        if box is None or box.Shape.isNull() or not box.Shape.isValid():
            raise RuntimeError('saved proxy geometry did not reopen as a valid shape')
        report = {
            'schema_version': 1, 'status': 'conceptual', 'promotion_authorized': False,
            'source': str(baseline), 'source_sha256': source_hash,
            'candidate': 'candidate.FCStd', 'candidate_sha256': digest(candidate),
            'layer': layer, 'native_layer_volume_mm3': float(box.Shape.Volume),
            'baseline_object_types': original_objects,
            'tools': {'FreeCAD': list(App.Version()), 'OpenCASCADE': str(Part.OCC_VERSION)},
            'unresolved_checks': ['physical layer implementation and complete inventory',
                                  'functional and electrical equivalence',
                                  'baseline and candidate native geometry audits',
                                  'clearance, fastener/tool access and wiring bend radii',
                                  'connector ratings, strain relief and service removal'],
        }
        if digest(baseline) != source_hash:
            raise RuntimeError('baseline changed during execution')
        (output / 'layer-report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        return report
    except Exception as error:
        (output / 'failure.json').write_text(json.dumps({
            'status': 'failed', 'source_sha256': source_hash,
            'error': f'{type(error).__name__}: {error}', 'promotion_authorized': False,
        }, indent=2, sort_keys=True) + '\n')
        raise
    finally:
        if document is not None:
            App.closeDocument(document.Name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--layer', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = build(args.baseline, args.output, read_layer(args.layer))
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, RuntimeError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
