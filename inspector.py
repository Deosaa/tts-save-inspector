"""Read-only inspection of Tabletop Simulator JSON saves."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit


def _reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")

def inspect_save(path):
    with Path(path).open('r', encoding='utf-8-sig') as stream:
        data = json.load(stream, parse_constant=_reject_constant)
    if not isinstance(data, dict) or not isinstance(data.get('ObjectStates'), list):
        raise ValueError('Expected a TTS save with an ObjectStates array')
    counts, urls = Counter(), Counter()
    locations, categories, hosts = Counter(), Counter(), Counter()
    asset_fields = {}
    child_keys = ('ContainedObjects', 'States', 'ChildObjects')
    issues = []
    stack = [(obj, f'ObjectStates[{i}]') for i, obj in enumerate(data['ObjectStates'])]
    stack = [(obj, loc, 'top_level') for obj, loc in stack]
    while stack:
        obj, loc, kind = stack.pop()
        if not isinstance(obj, dict):
            issues.append(f'{loc}: expected object')
            continue
        locations[kind] += 1
        name = obj.get('Name')
        counts[name if isinstance(name, str) and name else '(unknown)'] += 1
        # Scan object properties, excluding nested objects handled separately.
        fields = [(v, f'{loc}.{k}', k) for k, v in obj.items() if k not in child_keys]
        while fields:
            value, field, key = fields.pop()
            if isinstance(value, dict):
                fields.extend((v, f'{field}.{k}', k) for k, v in value.items())
            elif isinstance(value, list):
                fields.extend((v, f'{field}[{i}]', key) for i, v in enumerate(value))
            elif key.lower().endswith(('url', 'urlsecondary')):
                if value == '' or value is None:
                    continue  # Optional empty URLs are common in TTS.
                try:
                    parsed = urlsplit(value) if isinstance(value, str) else None
                    if parsed:
                        parsed.port  # Validate explicit port syntax and range.
                    valid = parsed and parsed.scheme in ('http', 'https') and parsed.hostname and not any(c.isspace() for c in value)
                except ValueError:
                    valid = False
                if valid:
                    urls[value] += 1
                    category = asset_category(key)
                    categories[category] += 1
                    hosts[parsed.hostname] += 1
                    asset_fields.setdefault(value, Counter())[category] += 1
                else:
                    issues.append(f'{field}: non-HTTP(S) or malformed URL reference')
        for key in child_keys:
            children = obj.get(key)
            if children is None:
                continue
            if key in ('ContainedObjects', 'ChildObjects') and isinstance(children, list):
                stack.extend((v, f'{loc}.{key}[{i}]', 'contained' if key == 'ContainedObjects' else 'attached') for i, v in enumerate(children))
            elif key == 'States' and isinstance(children, dict):
                stack.extend((v, f'{loc}.{key}.{k}', 'alternate_state') for k, v in children.items())
            else:
                issues.append(f'{loc}.{key}: unexpected container type')
    return {'top_level_objects': len(data['ObjectStates']), 'object_records': sum(counts.values()), 'object_types': dict(sorted(counts.items())), 'asset_urls': dict(sorted(urls.items())), 'duplicate_urls': {k:v for k,v in sorted(urls.items()) if v > 1}, 'issues': sorted(issues), 'object_locations': dict(sorted(locations.items())), 'asset_categories': dict(sorted(categories.items())), 'asset_hosts': dict(sorted(hosts.items())), 'asset_url_categories': {u: dict(sorted(c.items())) for u,c in sorted(asset_fields.items())}, 'asset_references': sum(urls.values()), 'unique_assets': len(urls), 'repeated_references': sum(urls.values()) - len(urls)}


def asset_category(key):
    key = key.lower()
    if key == 'meshurl': return 'model'
    if key == 'colliderurl': return 'collider'
    if key in ('diffuseurl', 'normalurl', 'imageurl', 'imageurlsecondary', 'faceurl', 'backurl'): return 'texture/image'
    if 'assetbundle' in key: return 'asset bundle'
    if key in ('audiourl', 'soundurl'): return 'audio'
    return 'other'


def format_report(report, limit=10):
    lines = ['TTS Save Inspector — v1.0.0', '',
             f"Top-level entries: {report['top_level_objects']}",
             f"Object records: {report['object_records']}",
             f"Asset references: {report['asset_references']}",
             f"Unique URLs: {report['unique_assets']}",
             f"Shared URLs: {len(report['duplicate_urls'])}",
             f"Repeated references beyond first use: {report['repeated_references']}"]
    for heading, key in [('Object locations', 'object_locations'), ('Object types', 'object_types'), ('Asset categories (references)', 'asset_categories'), ('Asset hosts (references)', 'asset_hosts')]:
        lines.extend(['', heading + ':'])
        lines.extend(f'  {name}: {count}' for name,count in report[key].items())
    lines.extend(['', 'Most shared URLs (normal reuse, not errors):'])
    duplicates = sorted(report['duplicate_urls'].items(), key=lambda pair: (-pair[1], pair[0]))
    for url,count in duplicates[:limit]:
        kinds = ', '.join(report['asset_url_categories'][url])
        lines.append(f'  {count} references [{kinds}] {url}')
    if len(duplicates)>limit: lines.append(f'  ... {len(duplicates)-limit} more; use --json for full details.')
    lines.extend(['', f"Warnings: {len(report['issues'])}"])
    lines.extend('  '+issue for issue in report['issues'])
    lines.append('Offline inspection only; remote asset availability not checked.')
    return '\n'.join(lines)
