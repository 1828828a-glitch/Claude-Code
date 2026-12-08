# BGM と効果音を作る。cap.js が書く timeline.json から、効果音の時刻 sfx と、曲調を切り替える位置 marks を読む。
# 冒頭の会見場面は歓声の下に低い和音だけを鳴らす
# marks.box    イブの夜に町へ着くところ。ここからオルゴールの三拍子
# marks.lonely 配達リストから名前が消える丘。曲を短調に落とし、音数を減らす
# marks.answer 答えの途中で昔の部屋が映るところ。和音が明るい方へ上がっていく
# marks.smile  サンタがほほえむところ。オルゴールが静かに戻る
# marks.final  そりが飛び立つところ。鈴を足して曲を大きくし、最後の和音で終える
import numpy as np, wave, json
SR = 44100
tl = json.load(open('timeline.json')); TOT = tl['total']; MK = tl['marks']
N = int(SR * (TOT + .5)); mus = np.zeros((N, 2)); fx = np.zeros((N, 2))
rng = np.random.default_rng(11)
f = lambda n: 440 * 2 ** ((n - 69) / 12)

def put(buf, t0, sig, pan=0.0):
    i0 = int(t0 * SR)
    if i0 >= N or i0 < 0: return
    n = min(len(sig), N - i0)
    buf[i0:i0 + n, 0] += sig[:n] * (1 - pan); buf[i0:i0 + n, 1] += sig[:n] * (1 + pan)

def tone(dur, midi, kind):
    t = np.arange(int(dur * SR)) / SR; fr = f(midi)
    if kind == 'pad':
        s = sum(np.sin(2 * np.pi * fr * (1 + d) * t) for d in (-.003, 0, .003)) / 3 + .3 * np.sin(2 * np.pi * fr * 2 * t)
        env = np.minimum(1, t / 1.0) * np.clip((dur - t) / 1.2, 0, 1)
    elif kind == 'box':
        # オルゴールの櫛。高めの倍音が速く消える
        s = np.sin(2 * np.pi * fr * t) + .5 * np.sin(2 * np.pi * fr * 3.98 * t) * np.exp(-t * 14) + .15 * np.sin(2 * np.pi * fr * 6.3 * t) * np.exp(-t * 25)
        env = np.exp(-t * 2.2) * np.minimum(1, t / .002)
    elif kind == 'bell':
        s = np.sin(2 * np.pi * fr * t) + .4 * np.sin(2 * np.pi * fr * 2.01 * t) * np.exp(-t * 6) + .2 * np.sin(2 * np.pi * fr * 3 * t) * np.exp(-t * 9)
        env = np.exp(-t * 2.8) * np.minimum(1, t / .004)
    else:
        s = np.sin(2 * np.pi * fr * t) + .5 * np.sin(2 * np.pi * fr * 2 * t) * np.exp(-t * 3) + .25 * np.sin(2 * np.pi * fr * 3 * t) * np.exp(-t * 5)
        env = np.exp(-t * 1.6) * np.minimum(1, t / .006)
    return s * env

def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y

def noise(d, a, decay=0.0):
    t = np.arange(int(d * SR)) / SR
    return lowpass(rng.standard_normal(len(t)), a) * np.exp(-t * decay), t

def jingle(d, rate):
    # そりの鈴。細かい金属音を不規則に重ねる
    out = np.zeros(int(d * SR))
    for st in np.arange(0, d - .1, 1 / rate) + rng.uniform(0, .03, int(np.ceil((d - .1) * rate))):
        for fr in (rng.uniform(2600, 3400), rng.uniform(4200, 5200)):
            t = np.arange(int(.12 * SR)) / SR; b = np.sin(2 * np.pi * fr * t) * np.exp(-t * 45) * .18
            i = int(st * SR); out[i:i + len(b)] += b[:len(out) - i]
    return out

def crowd(d, amp):
    s, t = noise(d, .18)
    s = s * (.7 + .3 * np.sin(2 * np.pi * .9 * t + rng.uniform(0, 6)))
    return s * np.minimum(1, t / .15) * np.clip((d - t) / .8, 0, 1) * amp

def sfx(kind):
    if kind == 'cheer': return crowd(2.6, 1.6)
    if kind == 'tvcheer': return lowpass(crowd(2.4, 1.4), .35)
    if kind == 'shutter':
        s, t = noise(.09, .7, 70); s2, _ = noise(.06, .7, 90)
        out = np.zeros(int(.16 * SR)); out[:len(s)] += s; i = int(.07 * SR); out[i:i + len(s2)] += s2 * .8
        return out * .9
    if kind == 'bells': return jingle(1.4, 9) * np.linspace(1, .4, int(1.4 * SR))
    if kind == 'bellslong':
        d = 3.8; return jingle(d, 11) * np.minimum(1, np.linspace(0, d, int(d * SR)) / .6) * np.clip(np.linspace(d, 0, int(d * SR)) / 1.2, 0, 1)
    if kind == 'whoosh':
        s, t = noise(.55, .12); return s * np.sin(np.pi * t / .55) ** 2 * .9
    if kind == 'sparkle':
        out = np.zeros(int(1.6 * SR))
        for j, m in enumerate((88, 91, 95, 98, 100)):
            b = tone(1.0, m, 'bell') * .16; i = int(j * .06 * SR); out[i:i + len(b)] += b[:len(out) - i]
        return out
    if kind == 'crackle':
        d = 4.0; out = np.zeros(int(d * SR))
        bed, t = noise(d, .03); out += bed * .25 * np.minimum(1, t / .4)
        for _ in range(90):
            st = rng.uniform(0, d - .02); c, _ = noise(.012, .6, 300); i = int(st * SR); out[i:i + len(c)] += c * rng.uniform(.3, 1.1)
        return out * np.clip((d - np.arange(len(out)) / SR) / 1.0, 0, 1) * .5
    if kind == 'chime':
        out = np.zeros(int(2.2 * SR))
        for j, m in enumerate((84, 88, 91, 96)):
            b = tone(1.6, m, 'bell') * .26; i = int(j * .08 * SR); out[i:i + len(b)] += b[:len(out) - i]
        return out
    raise ValueError(kind)

def waltz(t0, t1, prog, beat, amp, fade_in=0.0, bells=False):
    # 三拍子。1拍目に低音、2拍目と3拍目に和音、上でオルゴールの旋律
    t = t0; k = 0
    mel = [(0, 2), (1, 1), (2, 0), (0, 1), (2, 2), (1, 0)]
    while t < t1 - .2:
        root, ch = prog[k % len(prog)]; bar = beat * 3
        g = amp * (min(1, (t - t0) / fade_in + .25) if fade_in else 1)
        put(mus, t, tone(bar + .6, root, 'pad') * .06 * g)
        for b in (1, 2):
            for m in ch: put(mus, t + b * beat, tone(.9, m, 'box') * .025 * g, (m % 3 - 1) * .3)
        a, b2 = mel[k % len(mel)]
        put(mus, t, tone(1.6, ch[a] + 12, 'box') * .075 * g, .15)
        put(mus, t + beat * 1.5, tone(1.2, ch[b2] + 12, 'box') * .05 * g, -.15)
        if bells: put(mus, t, tone(1.4, ch[0] + 24, 'bell') * .03 * g)
        t += bar; k += 1

C = [(48, [64, 67, 72]), (45, [64, 69, 72]), (41, [65, 69, 72]), (43, [62, 67, 71])]
# hook: 歓声の下の低い和音
put(mus, 0, tone(MK['box'] + .6, 36, 'pad') * .10); put(mus, 0, tone(MK['box'] + .6, 43, 'pad') * .05)
# box: イブの夜のオルゴール
waltz(MK['box'] + .3, MK['lonely'] + .4, C, .42, 1.0, fade_in=2.0)
# lonely: 短調のピアノを少しだけ
Am = [(45, [57, 60, 64]), (41, [57, 60, 65]), (38, [57, 62, 65]), (40, [56, 59, 64])]
t = MK['lonely'] + .3; k = 0
while t < MK['answer'] - .4:
    root, ch = Am[k % 4]; d = min(3.6, MK['answer'] - t + 1.0)
    put(mus, t, tone(d, root, 'pad') * .08)
    for j, m in enumerate([ch[2] + 12, ch[1] + 12, ch[0] + 12]):
        if t + j * 1.15 < MK['answer'] - .5: put(mus, t + j * 1.15, tone(2.6, m, 'piano') * .06, .2 * (j - 1))
    t += 3.6; k += 1
# answer: 和音が上がっていく
rise = [(41, [60, 65, 69]), (43, [62, 67, 71]), (45, [64, 69, 72]), (48, [64, 67, 72])]
dl = MK['smile'] - MK['answer']; st = dl / 4
for k, (root, ch) in enumerate(rise):
    t = MK['answer'] + k * st; g = .6 + .15 * k
    put(mus, t, tone(st + 1.2, root, 'pad') * .09 * g)
    for m in ch: put(mus, t, tone(st + 1.0, m, 'pad') * .04 * g)
    put(mus, t, tone(2.0, ch[2] + 12, 'box') * .07 * g)
# smile: オルゴールが静かに戻る
waltz(MK['smile'] + .1, MK['final'] + .2, C, .46, .65)
# final: 鈴を足して大きく
waltz(MK['final'], TOT - 3.2, C, .40, 1.25, fade_in=1.5, bells=True)
for m in (48, 60): put(mus, TOT - 3.2, tone(4.2, m, 'pad') * .08)
for j, m in enumerate((72, 76, 79, 84)): put(mus, TOT - 3.2 + j * .09, tone(4, m, 'box') * .07)

for e in tl['sfx']: put(fx, e['t'], sfx(e['type']))

def reverb(x):
    r = np.zeros_like(x)
    for dl, g in ((0.041, .35), (0.083, .28), (0.127, .22), (0.191, .17), (0.263, .12), (0.347, .08)):
        s = int(dl * SR); r[s:, 0] += x[:-s, 1] * g; r[s:, 1] += x[:-s, 0] * g
    return x + r
out = reverb(mus) * .9 + reverb(fx * .6) * .55
tt = np.arange(N) / SR; out *= np.clip((TOT + .3 - tt) / 2.5, 0, 1)[:, None]
out = np.tanh(out / np.abs(out).max() * 1.4) * .85
w = wave.open('bgm.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out * 32767).astype('<i2').tobytes()); w.close()
print('ok', round(TOT, 2), MK)
