#!/usr/bin/env python3
"""Compare fully accounted assemblies; never infer acceptance from mesh counts."""
import argparse
import copy
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sys

PLUGIN = Path(__file__).resolve().parents[1]
CORE_CHECKS = {'geometry_validity', 'clearance', 'electrical_ratings', 'assembly_access'}
ENGINEERING_METRICS = {
    'wire_length_mm', 'terminations', 'installed_parts', 'mass_g', 'cost_usd',
    'envelope_volume_mm3', 'assembly_steps', 'service_disconnects',
}
COUNT_METRICS = {'terminations', 'installed_parts', 'assembly_steps', 'service_disconnects'}
DISPLAY_METRICS = {'display_triangles', 'display_bodies'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, label, count=False, positive=False):
    require(type(value) in (int, float) and math.isfinite(value), f'{label}: finite number required')
    require(value > 0 if positive else value >= 0, f'{label}: invalid negative/zero value')
    require(not count or value == int(value), f'{label}: integer count required')
    return value


def text(value, label):
    require(isinstance(value, str) and bool(value.strip()), f'{label}: nonempty text required')


def references(values, label):
    require(isinstance(values, list), f'{label}: evidence list required')
    for value in values:
        text(value, label)


def gate(value, label, unknowns, failures):
    if value is None:
        unknowns.append(f'{label}: missing check')
        return
    require(isinstance(value, dict), f'{label}: check object required')
    status = value.get('status')
    require(status in ('pass', 'fail', 'unknown'), f'{label}: invalid check status')
    evidence = value.get('evidence', [])
    references(evidence, label)
    if status == 'fail':
        failures.append(f'{label}: failed')
    elif status == 'unknown' or not evidence:
        unknowns.append(f'{label}: unknown or missing evidence')


def validate_model(model, label, required_checks, unknowns, failures):
    require(isinstance(model, dict), f'{label}: model object required')
    text(model.get('id'), f'{label}.id')
    require(model.get('stage') in ('conceptual', 'specified'), f'{label}: invalid stage')
    artifact = model.get('model_artifact')
    require(isinstance(artifact, dict), f'{label}: model_artifact required')
    text(artifact.get('path'), f'{label}.model_artifact.path')
    require(isinstance(artifact.get('sha256'), str)
            and re.fullmatch('[0-9a-f]{64}', artifact['sha256']), f'{label}: invalid source hash')
    if model['stage'] != 'specified':
        unknowns.append(f'{label}: conceptual model')
    for flag in ('inventory_complete', 'interfaces_complete'):
        require(type(model.get(flag)) is bool, f'{label}.{flag}: boolean required')
        if not model[flag]:
            unknowns.append(f'{label}: {flag} not established')
    accounting = model.get('accounting_evidence', [])
    references(accounting, f'{label}.accounting_evidence')
    if not accounting:
        unknowns.append(f'{label}: missing inventory/interface accounting evidence')
    inventory = model.get('inventory')
    require(isinstance(inventory, list), f'{label}: inventory list required')
    ids = set()
    for part in inventory:
        require(isinstance(part, dict), f'{label}: inventory entry object required')
        for name in ('id', 'description', 'category', 'evidence'):
            text(part.get(name), f'{label}.inventory.{name}')
        require(part['id'] not in ids, f'{label}: duplicate inventory ID')
        ids.add(part['id'])
        number(part.get('quantity'), f'{label}.inventory.quantity', count=True, positive=True)
    if not inventory:
        unknowns.append(f'{label}: empty inventory')
    metrics = model.get('metrics')
    require(isinstance(metrics, dict), f'{label}: metrics object required')
    require(set(metrics) <= ENGINEERING_METRICS | DISPLAY_METRICS, f'{label}: unknown metric')
    for name in sorted(ENGINEERING_METRICS | set(metrics)):
        value = metrics.get(name)
        if value is None:
            if name in ENGINEERING_METRICS:
                unknowns.append(f'{label}.{name}: unknown measurement')
        else:
            number(value, f'{label}.{name}', count=name in COUNT_METRICS | DISPLAY_METRICS)
    if metrics.get('installed_parts') is not None:
        require(metrics['installed_parts'] == sum(part['quantity'] for part in inventory),
                f'{label}: installed_parts differs from inventory quantities')
    checks = model.get('checks')
    require(isinstance(checks, dict), f'{label}: checks object required')
    require(all(isinstance(name, str) and name.strip() for name in checks), f'{label}: invalid check name')
    for name in sorted(set(required_checks) | set(checks)):
        gate(checks.get(name), f'{label}.{name}', unknowns, failures)


def layer_accounting(layer, alternative, unknowns):
    parts = {part['id'] for part in alternative['inventory']}
    ids = layer.get('inventory_ids', [])
    require(isinstance(ids, list) and all(isinstance(item, str) and item.strip() for item in ids)
            and len(ids) == len(set(ids)), 'layer.inventory_ids must be unique inventory identifiers')
    if not ids or not set(ids) <= parts:
        unknowns.append('alternative.layer: hardware inventory references are missing or unresolved')
    changed = layer.get('interfaces_changed')
    require(changed is None or type(changed) is bool, 'layer.interfaces_changed must be boolean or null')
    if changed is None:
        unknowns.append('alternative.layer: interface changes not accounted for')
        return
    changes = layer.get('connection_changes', [])
    require(isinstance(changes, list), 'layer.connection_changes must be a list')
    if not changed:
        reason = layer.get('connections_unchanged_reason')
        evidence = layer.get('connections_unchanged_evidence', [])
        references(evidence, 'layer.connections_unchanged_evidence')
        if not isinstance(reason, str) or not reason.strip() or not evidence or changes:
            unknowns.append('alternative.layer: unchanged interfaces need a justification and evidence')
        return
    if not changes:
        unknowns.append('alternative.layer: changed connections have no endpoint/hardware accounting')
    connection_ids = set()
    length, terminations = Decimal(0), 0
    for index, connection in enumerate(changes):
        require(isinstance(connection, dict), 'layer connection must be an object')
        label = connection.get('id') or f'row-{index}'
        for name in ('id', 'from_endpoint', 'to_endpoint'):
            if connection.get(name) is None:
                unknowns.append(f'alternative.layer.{label}: missing {name}')
            else:
                text(connection[name], f'layer.connection.{name}')
        if connection.get('id') is not None:
            require(connection['id'] not in connection_ids, 'duplicate layer connection ID')
            connection_ids.add(connection['id'])
        if connection.get('from_endpoint') is not None and connection.get('to_endpoint') is not None:
            require(connection['from_endpoint'] != connection['to_endpoint'], 'connection endpoints must differ')
        hardware = connection.get('inventory_ids', [])
        require(isinstance(hardware, list) and all(isinstance(item, str) for item in hardware),
                'connection.inventory_ids must be identifiers')
        refs = connection.get('evidence', [])
        references(refs, 'layer.connection.evidence')
        if not hardware or not set(hardware) <= set(ids) & parts or not refs:
            unknowns.append(f'alternative.layer.{label}: unresolved connection hardware/evidence')
        if connection.get('wire_length_mm') is None:
            unknowns.append(f'alternative.layer.{label}: unknown wire_length_mm')
        else:
            length += Decimal(str(number(connection['wire_length_mm'], 'connection.wire_length_mm')))
        if connection.get('terminations') is None:
            unknowns.append(f'alternative.layer.{label}: unknown terminations')
        else:
            terminations += number(connection['terminations'], 'connection.terminations', count=True)
    for name, total in [('wire_length_mm', length), ('terminations', Decimal(terminations))]:
        measurement = alternative['metrics'].get(name)
        if measurement is not None and total > Decimal(str(measurement)):
            unknowns.append(f'alternative.layer: {name} exceeds the complete assembly measurement')


def compare(data):
    """Evaluate supplied evidence claims; performs no CAD or external verification."""
    require(isinstance(data, dict) and type(data.get('schema_version')) is int
            and data['schema_version'] == 1, 'schema_version must be 1')
    required = data.get('required_checks')
    require(isinstance(required, list) and all(isinstance(x, str) and x.strip() for x in required),
            'required_checks must be a list of names')
    require(len(set(required)) == len(required) and CORE_CHECKS <= set(required),
            'required_checks must include each core physical check')
    unknowns, failures = [], []
    baseline, alternative = data.get('baseline'), data.get('alternative')
    validate_model(baseline, 'baseline', required, unknowns, failures)
    validate_model(alternative, 'alternative', required, unknowns, failures)
    require(baseline['id'] != alternative['id'], 'model IDs must differ')
    layer = alternative.get('layer')
    require(isinstance(layer, dict), 'alternative.layer required')
    for name in ('kind', 'description'):
        text(layer.get(name), f'alternative.layer.{name}')
    require(layer.get('status') in ('conceptual', 'specified'), 'invalid layer status')
    layer_evidence = layer.get('evidence', [])
    references(layer_evidence, 'alternative.layer.evidence')
    if layer['status'] != 'specified' or not layer_evidence:
        unknowns.append('alternative.layer: physical implementation not established')
    layer_accounting(layer, alternative, unknowns)
    equivalence = data.get('equivalence')
    require(isinstance(equivalence, dict), 'equivalence object required')
    for name in ('functional', 'electrical'):
        gate(equivalence.get(name), f'equivalence.{name}', unknowns, failures)
    objectives = data.get('objectives')
    require(isinstance(objectives, dict) and objectives, 'engineering objectives required')
    require(set(objectives) <= ENGINEERING_METRICS, 'invalid engineering objective')
    for name, objective in objectives.items():
        require(isinstance(objective, dict), f'{name}: objective object required')
        number(objective.get('minimum_improvement'), f'{name}.minimum_improvement', positive=True)
    budgets = data.get('regression_budgets')
    require(isinstance(budgets, dict) and set(budgets) <= ENGINEERING_METRICS,
            'invalid regression_budgets')
    for name, value in budgets.items():
        number(value, f'{name}.regression_budget')
    deltas, improved, regressions = {}, [], []
    for name in sorted(ENGINEERING_METRICS):
        before, after = baseline['metrics'].get(name), alternative['metrics'].get(name)
        delta = None if before is None or after is None else Decimal(str(after)) - Decimal(str(before))
        deltas[name] = None if delta is None else float(delta)
        if name not in budgets:
            unknowns.append(f'{name}: missing regression budget')
        elif delta is not None and delta > Decimal(str(budgets[name])):
            regressions.append(f'{name}: increase {deltas[name]:g} exceeds budget {budgets[name]:g}')
        if name in objectives and delta is not None:
            if -delta >= Decimal(str(objectives[name]['minimum_improvement'])):
                improved.append(name)
    display = {}
    for name in sorted(DISPLAY_METRICS):
        before, after = baseline['metrics'].get(name), alternative['metrics'].get(name)
        if before is not None and after is not None:
            display[name] = after - before
    # A known failure is already enough to retain the baseline. Retention is
    # a design-control decision and does not certify the baseline as safe.
    if failures or regressions:
        recommendation = 'keep-baseline'
    elif unknowns:
        recommendation = 'insufficient-evidence'
    elif improved:
        recommendation = 'develop-alternative'
    else:
        recommendation = 'keep-baseline'
    return {
        'schema_version': 1, 'recommendation': recommendation,
        'verification_scope': 'supplied-manifest-only', 'promotion_authorized': False,
        'models': {key: {'id': value['id'], 'model_artifact': value['model_artifact']}
                   for key, value in [('baseline', baseline), ('alternative', alternative)]},
        'deltas': deltas, 'representation_deltas': display,
        'improved_objectives': sorted(improved), 'regressions': regressions,
        'failed_checks': failures, 'unknowns': unknowns,
        'notes': ['All engineering metrics are minimized; units are encoded in their names.',
                  'Evidence references are supplied claims, not independently verified by this calculator.',
                  'Keep-baseline preserves the reference; it does not qualify it for manufacture or use.',
                  'Display metric changes do not establish an engineering benefit.'],
    }


def render(report):
    lines = ['# Assembly comparison', '', f"Recommendation: **{report['recommendation']}**", '',
             'Scope: supplied-manifest-only. Candidate promotion is not authorized.', '',
             '| Metric | Alternative minus baseline |', '| --- | ---: |']
    for name, delta in report['deltas'].items():
        lines.append(f"| {name} | {'unknown' if delta is None else format(delta, 'g')} |")
    for title, key in [('Improved objectives', 'improved_objectives'), ('Regressions', 'regressions'),
                       ('Failed checks', 'failed_checks'), ('Missing evidence', 'unknowns'), ('Limits', 'notes')]:
        lines.extend(['', f'## {title}', ''])
        lines.extend(f'- {value}' for value in report[key])
        if not report[key]:
            lines.append('None reported.')
    return '\n'.join(lines) + '\n'


def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def write_comparison(source, output):
    source = Path(source).resolve()
    require(source.stat().st_size <= 1024 * 1024, 'comparison manifest exceeds 1 MiB')
    source_bytes = source.read_bytes()
    data = json.loads(source_bytes, object_pairs_hook=unique_object)
    report = compare(data)
    replay = copy.deepcopy(data)
    for key in ('baseline', 'alternative'):
        artifact = data[key]['model_artifact']
        model = (source.parent / artifact['path']).resolve()
        require(file_hash(model) == artifact['sha256'], f'{key}: model source hash mismatch')
        replay[key]['model_artifact']['path'] = str(model)
    report['input_sha256'] = hashlib.sha256(source_bytes).hexdigest()
    output = Path(output)
    require(not output.exists() and not output.is_symlink(), 'output must be a new directory')
    output.mkdir(parents=True, exist_ok=False)
    # Keep the original reviewed manifest beside the report, including evidence
    # references and budgets, without changing any referenced model or input.
    (output / 'comparison.json').write_bytes(source_bytes)
    (output / 'replay.json').write_text(json.dumps(replay, indent=2, sort_keys=True, allow_nan=False) + '\n')
    (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    (output / 'report.md').write_text(render(report))
    return report


def install_agent(root):
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), 'project root must be an existing directory')
    require(not (root / '.codex').is_symlink() and not (root / '.codex/agents').is_symlink(),
            'agent directory may not be a symlink')
    destination = (root / '.codex/agents').resolve()
    require(destination.is_relative_to(root), 'agent destination escapes project root')
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / 'assembly_simplification_specialist.toml'
    source = PLUGIN / 'agents' / target.name
    content = source.read_bytes()
    if target.exists() or target.is_symlink():
        require(not target.is_symlink() and target.is_file() and target.read_bytes() == content,
                'existing agent conflict; preserve local definitions')
    else:
        with target.open('xb') as stream:
            stream.write(content)
    return {'installed_agent': target.stem, 'path': str(target)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('compare', help='check model hashes and evaluate a comparison manifest')
    command.add_argument('input', type=Path)
    command.add_argument('--output', required=True, type=Path)
    command = commands.add_parser('install-agent', help='explicitly install the specialist into one project')
    command.add_argument('--root', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = (write_comparison(args.input, args.output) if args.command == 'compare'
                  else install_agent(args.root))
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except (ValueError, OSError, TypeError, KeyError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
