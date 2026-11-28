import pandas as pd

df = pd.read_csv('data/processed/pilot/manifest_audit_log.csv')
sample_20 = df.sample(n=20, random_state=42).reset_index(drop=True)

print("| # | Lang | Orig Dur | Post-VAD Dur | SNR (dB) | CER (%) | Status | Rejection Reason | Transcript Preview |")
print("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |")

for i, r in sample_20.iterrows():
    lang = r['lang']
    odur = f"{float(r.get('orig_dur', 0.0)):.2f}s" if pd.notna(r.get('orig_dur')) else "--"
    ndur = f"{float(r.get('trimmed_dur', 0.0)):.2f}s" if r['status'] == 'KEEP' else "--"
    snr = f"{float(r['snr_db']):.1f} dB" if pd.notna(r.get('snr_db')) else "--"
    cer = f"{float(r['cer'])*100:.1f}%" if pd.notna(r.get('cer')) else "--"
    status = r['status']
    reason = r['reason']
    
    # Text fallback
    text_cand = r.get('ref') or r.get('cleaned_text') or r.get('orig_text') or ''
    if pd.isna(text_cand) or str(text_cand).lower() == 'nan':
        text_cand = r.get('orig_text') or ''
    text = str(text_cand).replace('\n', ' ').strip()[:38]
    badge = f"**{status}**"
    print(f"| {i+1} | `{lang}` | {odur} | {ndur} | {snr} | {cer} | {badge} | `{reason}` | {text} |")
