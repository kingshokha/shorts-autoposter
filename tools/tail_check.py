# Проверка конца озвученных слов (последние 300 мс, кадры по 20 мс).
# Использование: python3 tail_check.py <WORK> key [key ...]
# Для каждого кадра: уровень (дБ), доля энергии 400–2500 Гц (m) и выше 2500 Гц (h).
# m/n: в конце должна быть низкая m; всплеск m громкостью близко к гласному —
#   признак призвука, переозвучь. Тихое затухание на −20…−30 дБ от пика — норма.
# b/d/g: после взрыва (h≈1) длинный (>40 мс) звонкий хвост — обрезать:
#   python3 proc_audio.py ... --stop key  (оставит 45 мс после взрыва + 20 мс затухание).
import sys, numpy as np, soundfile as sf

W = sys.argv[1]
for k in sys.argv[2:]:
    a, sr = sf.read(f"{W}/audio/raw_{k}.wav")
    pk = np.abs(a).max()
    end = np.where(np.abs(a) > pk * 10 ** (-40 / 20))[0][-1]
    fl = int(0.02 * sr)
    rows = []
    for s in range(max(0, end - int(0.3 * sr)), end, fl):
        seg = a[s:s + fl]
        F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 2048)) ** 2
        fr = np.fft.rfftfreq(2048, 1 / sr)
        lo, mid, hi = F[fr < 400].sum(), F[(fr >= 400) & (fr < 2500)].sum(), F[fr >= 2500].sum()
        tot = lo + mid + hi + 1e-12
        rows.append(f"{10*np.log10(tot/(pk**2*fl)+1e-12):4.0f}dB m{mid/tot:.2f} h{hi/tot:.2f}")
    print(f"{k:14s} dur={len(a)/sr:.2f} end={end/sr:.2f}\n   " + " | ".join(rows))
