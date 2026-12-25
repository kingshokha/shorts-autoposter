# Озвучка Kokoro (голос af_heart) -> <WORK>/audio/raw_<key>.wav
# Использование: python3 tts.py <WORK> <words.json> [speed=0.9] [key ...]
# words.json: {"key": "Text"} или {"key": {"text": "Text", "phonemes": "tˈɜɹməɹɪk."}}
#   "phonemes" — если стандартная фонемизация неверна (ударение, нет r и т. п.).
# К тексту без финальной пунктуации добавляется точка: без неё Kokoro
# часто дописывает в конце лишний гласный («deem» -> «deema»).
import sys, json, soundfile as sf
from kokoro_onnx import Kokoro

W = sys.argv[1]
items = json.load(open(sys.argv[2]))
speed = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9
only = sys.argv[4:]
k = Kokoro(f"{W}/models/kokoro-v1.0.onnx", f"{W}/models/voices-v1.0.bin")
for key, v in items.items():
    if only and key not in only:
        continue
    text = v if isinstance(v, str) else v["text"]
    ph = None if isinstance(v, str) else v.get("phonemes")
    if ph:
        if ph[-1] not in ".!?":
            ph += "."
        a, sr = k.create(ph, voice="af_heart", speed=speed, is_phonemes=True)
        shown = ph
    else:
        t = text if text[-1] in ".!?" else text + "."
        shown = k.tokenizer.phonemize(t, "en-us")
        shown = shown.replace("aɪɐm", "aɪ æm")   # «I am …» чётко, а не «I um …»
        a, sr = k.create(shown, voice="af_heart", speed=speed, is_phonemes=True)
    sf.write(f"{W}/audio/raw_{key}.wav", a, sr)
    print(f"{key:14s} {text!r:22s} {shown}  {len(a)/sr:.2f}s")
