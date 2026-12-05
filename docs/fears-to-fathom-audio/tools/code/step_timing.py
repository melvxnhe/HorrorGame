"""T12: step interval of the Ep 1 player controller (FirstPersonAIO, dynamic footstep mode), recomputed from the
decompiled update rule and the serialized values (walkSpeed 1.5, sprintSpeed 2.0, crouch x0.5, headbobFrequency 1.5,
Fixed Timestep 0.02 s). Our own re-implementation of the arithmetic, float32 like Unity; no game code or data inside.
Rule (FirstPersonAIO.FixedUpdate): k = 1 + v*(f*2/10); cycle += v/k * dt/f; a step fires when cycle > next,
then next = cycle + 0.5. Vertical bob = (h/10) * 0.25*sin^2(2*pi*cycle) * (1 + 0.3 v), so 2 steps per bob cycle.
Usage: python3 step_timing.py"""
import numpy as np

def interval(v, f=1.5, dt=0.02, n_steps=40):
    v, f, dt = np.float32(v), np.float32(f), np.float32(dt)
    k = np.float32(1) + v * (f * np.float32(2) / np.float32(10))
    inc = v / k * (dt / f)
    cyc, nxt, ticks, out, t = np.float32(0), np.float32(0.5), 0, [], 0
    while len(out) < n_steps:
        cyc = np.float32(cyc + inc); ticks += 1
        if cyc > nxt:
            nxt = np.float32(cyc + np.float32(0.5)); out.append(ticks * float(dt)); ticks = 0
    return float(inc), out

if __name__ == '__main__':
    print('state     v(m/s)  cycle/tick  ideal_rate(steps/s) ideal_int(s)  quantised intervals (s)  mean(s)  rate(steps/s)')
    for name, v in (('walk', 1.5), ('sprint', 2.0), ('crouch', 0.75)):
        inc, iv = interval(v)
        ideal = 2 * v / (1 + v * 0.3) / 1.5
        print('%-8s %6.2f  %.6f   %8.4f            %.4f        %s  %.4f   %.4f' % (
            name, v, inc, ideal, 1 / ideal, sorted(set(round(x, 2) for x in iv)), np.mean(iv), 1 / np.mean(iv)))
    print('vertical bob amplitude at walk: %.4f m (headbobHeight 1.0)' % (1.0 / 10 * 0.25 * (1 + 0.3 * 1.5)))
