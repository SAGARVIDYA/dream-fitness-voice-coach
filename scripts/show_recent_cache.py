import os, json
cache_dir = 'outputs/tts_cache'
files = sorted([f for f in os.listdir(cache_dir) if f.endswith('.json')], key=lambda x: os.path.getmtime(os.path.join(cache_dir, x)), reverse=True)
print(f'Total JSON files: {len(files)}')
for f in files[:10]:
    with open(os.path.join(cache_dir, f), 'r', encoding='utf-8') as fp:
        d = json.load(fp)
    print(f"[{d.get('voice')}] {d.get('duration_s')}s | {d.get('clean_text', '')[:65]}")
