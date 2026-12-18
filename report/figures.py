"""Figures and summary numbers for the FPS report.

Reads data/matches.json (one row per PyZ match from the platform's public match
list; event-based columns are present where public events were available).
Writes figures/*.png and prints the numbers quoted in report.md.
"""
import json
import statistics as st
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / 'figures'
OUT.mkdir(exist_ok=True)
BLUE, GREY, LIGHT = '#1f3b63', '#8c8c8c', '#d0d0d0'
plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 10, 'axes.edgecolor': 'black',
                     'axes.linewidth': 0.8, 'savefig.dpi': 220, 'figure.facecolor': 'white',
                     'axes.spines.top': False, 'axes.spines.right': False})

rows = json.load(open(HERE / 'data' / 'matches.json'))
rated = [r for r in rows if r['rating_before'] is not None]
VERSIONS = ['V0', 'V1', 'V2', 'V3', 'V4']


def by(v, need_events=False):
    return [r for r in rated if r['version'] == v and (not need_events or 'kills' in r)]


def win_rate(L):
    return (sum(r['outcome'] == 'win' for r in L) + .5 * sum(r['outcome'] == 'draw' for r in L)) / len(L)


def rd(r):
    return r['rounds_for'] - r['rounds_against']


# ---------- Figure 1: structure ----------
def box(ax, x, y, w, h, title, sub, dashed=False):
    ax.add_patch(Rectangle((x, y), w, h, fill=True, facecolor='white', edgecolor='black',
                           linewidth=1.0, linestyle='--' if dashed else '-'))
    ax.text(x + w / 2, y + h * .66, title, ha='center', va='center', fontsize=10.5, fontweight='bold')
    ax.text(x + w / 2, y + h * .3, sub, ha='center', va='center', fontsize=8.6, linespacing=1.15)


fig, ax = plt.subplots(figsize=(7.2, 2.5))
ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis('off')
top = [('Observation', 'me, enemies seen,\nbomb, sounds'), ('Goal choice', 'plant, defuse,\nretake, patrol'),
       ('Route', 'A* in metres,\nno high ledges'), ('Movement', 'full speed,\nunstick, pre-aim'),
       ('Combat', 'aim, fire gate,\nunder-fire mode')]
w, h, gap = 17.0, 11.5, 3.6
for k, (t, s) in enumerate(top):
    x = k * (w + gap) + 0.5
    box(ax, x, 25, w, h, t, s)
    if k < len(top) - 1:
        ax.text(x + w + gap / 2, 25 + h / 2, '>', ha='center', va='center', fontsize=12, fontweight='bold')
ax.plot([0.5, 99.5], [21.5, 21.5], color=GREY, linestyle=':', linewidth=0.8)
ax.text(99.5, 22.3, 'shared memory and data', ha='right', va='bottom', fontsize=8, style='italic', color='#555555')
bottom = [('Bomb memory', 'last seen position,\nbeep distance band'), ('Map graph', 'nav nodes and edges\nfrom first observation'),
          ('Threat points', 'fixed defender spots\nper map (attack)')]
bw = 20.0
for k, (t, s) in enumerate(bottom):
    x = 11 + k * (bw + 9)
    box(ax, x, 4, bw, 11.5, t, s, dashed=True)
fig.savefig(OUT / 'fig1_structure.png', bbox_inches='tight')
plt.close(fig)

# ---------- Figure 2: trend ----------
fig = plt.figure(figsize=(7.4, 2.6))
gs = fig.add_gridspec(1, 2, width_ratios=[2.5, 1], wspace=0.28)
ax = fig.add_subplot(gs[0])
dates = [datetime.fromisoformat(r['created']) for r in rated]
vals = np.array([rd(r) for r in rated], dtype=float)
ax.scatter(dates, vals, s=5, color=GREY, zorder=2)
k = 12
ma = np.convolve(vals, np.ones(k) / k, mode='valid')
ax.plot(dates[k - 1:], ma, color='black', linewidth=1.2, zorder=3)
ax.axhline(0, color=LIGHT, linewidth=0.8, zorder=1)
starts = {}
for r, d in zip(rated, dates):
    starts.setdefault(r['version'], d)
for v, side in [('V1', 'right'), ('V2', 'left'), ('V4', 'left')]:
    ax.axvline(starts[v], color='black', linestyle='--', linewidth=0.7)
    ax.text(starts[v], 14.2, (' ' + v) if side == 'left' else (v + ' '), ha=side, va='bottom', fontsize=8)
ax.set_ylim(-14, 14)
ax.set_ylabel('My rounds minus theirs')
ax.set_xticks([datetime(2026, 11, d) for d in (15, 22, 29)] + [datetime(2026, 12, d) for d in (6, 13)])
ax.set_xticklabels(['15 Nov', '22 Nov', '29 Nov', '06 Dec', '13 Dec'])
ax2 = fig.add_subplot(gs[1])
shown = ['V0', 'V1', 'V2', 'V4']
wr = [win_rate(by(v)) for v in shown]
bars = ax2.bar(shown, wr, color=[LIGHT, LIGHT, LIGHT, BLUE], edgecolor='black', linewidth=0.7, width=0.65)
for b, x in zip(bars, wr):
    ax2.text(b.get_x() + b.get_width() / 2, x + .015, f'{x:.2f}', ha='center', va='bottom', fontsize=8)
ax2.set_ylim(0, .75)
ax2.set_ylabel('Win rate (draw = 0.5)')
fig.savefig(OUT / 'fig2_trend.png', bbox_inches='tight')
plt.close(fig)


# ---------- per-version event metrics ----------
def metrics(L):
    R = sum(r['rounds_for'] + r['rounds_against'] for r in L)
    s = lambda k: sum(r[k] for r in L)
    return dict(matches=len(L), rounds=R, kpr=s('kills') / R, dpr=s('deaths') / R, kd=s('kills') / s('deaths'),
                adr=s('damage') / R, hit=s('hits') / s('shots'),
                att=s('att_wins') / s('att_rounds'), dfn=s('def_wins') / s('def_rounds'),
                plants_per_att=s('team_plants') / s('att_rounds'),
                my_plants_per_match=s('my_plants') / len(L), my_defuses_per_match=s('my_defuses') / len(L),
                lost_to_bomb=s('def_lost_to_bomb') / s('def_rounds'), timeouts=s('reason_timeout') / s('att_rounds'))


M = {v: metrics(by(v, True)) for v in shown}

# ---------- Figure 3: per-match hit rate and damage, V2 vs V4 ----------
fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.4))
rng = np.random.default_rng(7)
for a, (key, label) in zip(axes, [('hit', 'Hits per shot in a match'), ('adr', 'Damage per round in a match')]):
    data = []
    for v in ['V2', 'V4']:
        L = by(v, True)
        if key == 'hit':
            data.append([r['hits'] / r['shots'] for r in L if r['shots']])
        else:
            data.append([r['damage'] / (r['rounds_for'] + r['rounds_against']) for r in L])
    a.boxplot(data, widths=0.45, showfliers=False, medianprops=dict(color='black', linewidth=1.4),
              boxprops=dict(linewidth=0.8), whiskerprops=dict(linewidth=0.8), capprops=dict(linewidth=0.8))
    for k2, (d, c) in enumerate(zip(data, [GREY, BLUE])):
        a.scatter(k2 + 1 + rng.uniform(-.13, .13, len(d)), d, s=5, color=c, alpha=.7, zorder=3)
    a.set_xticks([1, 2]); a.set_xticklabels([f'V2 ({len(data[0])})', f'V4 ({len(data[1])})'])
    a.set_ylabel(label)
fig.tight_layout(w_pad=2.0)
fig.savefig(OUT / 'fig3_box.png', bbox_inches='tight')
plt.close(fig)

# ---------- numbers quoted in the text ----------
print('rated matches', len(rated), 'unassigned', sum(r['version'] not in VERSIONS for r in rated))
for v in VERSIONS:
    L = by(v)
    w = sum(r['outcome'] == 'win' for r in L); d = sum(r['outcome'] == 'draw' for r in L)
    print(v, len(L), f'{w}-{d}-{len(L)-w-d}', f'wr {win_rate(L):.2f}', f'meanRD {st.mean(map(rd, L)):+.2f}',
          f'rating {L[0]["rating_before"]:.0f}->{L[-1]["rating_after"]:.0f}', L[0]['created'][:10], L[-1]['created'][:10])
for v in shown:
    print(v, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in M[v].items()})
v4 = by('V4'); h = len(v4) // 2
print('V4 halves wr', round(win_rate(v4[:h]), 3), round(win_rate(v4[h:]), 3), 'first10', round(win_rate(v4[:10]), 2),
      'peak', max(r['rating_after'] for r in v4))
for v in ['V2', 'V4']:
    L = by(v, True)
    print(v, 'median hit', round(st.median(r['hits'] / r['shots'] for r in L if r['shots']), 3),
          'median adr', round(st.median(r['damage'] / (r['rounds_for'] + r['rounds_against']) for r in L), 1))
