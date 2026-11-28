from faster_whisper import WhisperModel
import soundfile as sf
import os

model = WhisperModel('small', device='cpu', compute_type='int8')

files = [
    'outputs/pilot_logs/eval_outputs/gate1/clip_11_en.wav',
    'outputs/pilot_logs/eval_outputs/gate1/clip_12_en.wav',
    'outputs/pilot_logs/eval_outputs/gate1/clip_01_ta.wav',
    'eval/eval_audio/edge_en_wellness.wav',
    'eval/eval_audio/edge_ta_cooldown.wav',
]

for f in files:
    if os.path.exists(f):
        audio_data, _ = sf.read(f)
        if audio_data.ndim > 1: audio_data = audio_data.mean(axis=1)
        audio_data = audio_data.astype('float32')
        segments, info = model.transcribe(audio_data, beam_size=1)
        text = ' '.join([s.text for s in segments])
        print(f"{f} ({info.language}, prob={info.language_probability:.2f}): '{text.strip()}'")
