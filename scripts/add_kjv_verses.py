import json
from pathlib import Path
assets = Path('WordOfGod/app/src/main/assets')
existing = json.loads((assets / 'verses_en.json').read_text(encoding='utf-8'))
additional = json.loads(Path('appdata/verses_en_additional.json').read_text(encoding='utf-8'))
seen = {(v['book'], int(v['chapter']), int(v['verse'])) for v in existing}
for v in additional:
    key = (v['book'], int(v['chapter']), int(v['verse']))
    if key not in seen:
        existing.append(v)
        seen.add(key)
if len(existing) != 300:
    raise SystemExit(f'Expected exactly 300 unique KJV verses, got {len(existing)}')
(assets / 'verses_en.json').write_text(json.dumps(existing, ensure_ascii=False, indent=2) + '\\n', encoding='utf-8')
print(f'Installed {len(existing)} unique KJV verses.')
