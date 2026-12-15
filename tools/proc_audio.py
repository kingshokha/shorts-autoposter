# Обрезка тишины и нормализация: <WORK>/audio/raw_<key>.wav -> <WORK>/audio/<key>.wav
# Использование: python3 proc_audio.py <WORK> <words.json> [--stop key1,key2]
#   --stop — слова на b/d/g с длинным хвостом после взрыва: оставить 45 мс
#   после взрыва и плавно затухнуть за 20 мс.
# Остальные: конец = последний сэмпл выше −40 дБ + 30 мс, затухание 15 мс
# (последняя согласная не срезается). Громкость: RMS −16 dBFS, пик ≤ −1 dBFS.
import sys, json, numpy as np, soundfile as sf

W = sys.argv[1]
keys = list(json.load(open(sys.argv[2])))
STOP = set()
if "--stop" in sys.argv:
    STOP = set(sys.argv[sys.argv.index("--stop") + 1].split(","))
for k in keys:
    a, sr = sf.read(f"{W}/audio/raw_{k}.wav")
    pk = np.abs(a).max()
    idx = np.where(np.abs(a) > pk * 10 ** (-40 / 20))[0]
    st, end = max(0, idx[0] - int(.02 * sr)), idx[-1]
    if k in STOP:
        s0 = end - int(.15 * sr)
        env = np.convolve(np.abs(np.diff(a[s0:end + 1])), np.ones(48) / 48, "same")
        b = s0 + int(np.argmax(env))
        cut, fade = b + int(.045 * sr), int(.02 * sr)
        a = a[:cut + fade].copy()
        a[cut:] *= np.linspace(1, 0, len(a[cut:]))
        print(k, "взрыв", round(b / sr, 3), "конец", round((cut + fade) / sr, 3), "было", round(end / sr, 3))
    else:
        cut, fade = end + int(.03 * sr), int(.015 * sr)
        a = a[:cut + fade].copy()
        a[cut:] *= np.linspace(1, 0, len(a[cut:]))
    a = a[st:]
    fr = int(.02 * sr)
    r = np.array([np.sqrt(np.mean(a[i:i + fr] ** 2)) for i in range(0, len(a) - fr, fr)])
    a = a * 10 ** (-16 / 20) / np.sqrt(np.mean(r[r > r.max() * 0.2] ** 2))
    p = np.abs(a).max()
    if p > 10 ** (-1 / 20):
        a *= 10 ** (-1 / 20) / p
    sf.write(f"{W}/audio/{k}.wav", a.astype(np.float32), sr)
print("ok:", len(keys), "файлов")
