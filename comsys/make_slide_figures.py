#!/usr/bin/env python3
"""comsys 発表スライド用の図 (日本語, 16:9 スライド向けに文字を大きくした版).

slide_figures/s11_overview.png      : スライド11 全体の傾向 (数字3つ)
slide_figures/s12_heatmap.png       : スライド12 F_comp(60) ヒートマップ
slide_figures/s12_nv_c6a.png        : スライド12 N.Virginia c6a.large の時間帯別 F_comp(60) と95%信頼区間
slide_figures/s13_hazard.png        : スライド13 経過時間別の中断ハザード率

データの読み込みと集計は make_figures.py と同じ (5月+10月の15日合算).
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from make_figures import (INSTANCE_ORDER, PERIOD_ORDER, REGION_LABELS,
                          REGION_ORDER, REGION_TZ, classify_period, load)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "slide_figures")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "Hiragino Sans"
plt.rcParams["font.size"] = 16

INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#8a8985"
GRID = "#e4e3df"
BLUE = "#2a78d6"
BLUE_DARK = "#184f95"
ORANGE = "#eb6834"
GRAY_BAR = "#c9c8c3"
# 原稿 (make_figures.py) の図と同じ色
PAPER_BAR = "#6B8EAD"
PAPER_EDGE = "#36506B"
PAPER_RED = "#C1554E"
PAPER_CMAP = plt.get_cmap("RdYlGn")
PERIOD_JA = {"Night": "Night\n0–6時", "Morning": "Morning\n6–12時",
             "Afternoon": "Afternoon\n12–18時", "Evening": "Evening\n18–24時"}


def save(fig, name):
    out = os.path.join(OUT_DIR, name)
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved: {out}")


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return c - h, c + h


def add_period(ok):
    df = ok.copy()
    launch = pd.to_datetime(df["launch_time"], utc=True)
    df["period"] = [classify_period(t.astimezone(REGION_TZ[r]).hour)
                    for t, r in zip(launch, df["region"])]
    df["completed"] = (~df["int"]) | (df["uptime_s"] >= 3600)
    return df


# ── スライド11: 全体の傾向 ──────────────────────────────────────────────────
def fig_overview(ok, n_req):
    n_succ = len(ok)
    n_int = int((ok["int"] & (ok["uptime_s"] < 3600)).sum())
    lead = (pd.to_datetime(ok["running_time"], utc=True)
            - pd.to_datetime(ok["launch_time"], utc=True)).dt.total_seconds() \
        if "running_time" in ok.columns else None
    tiles = [
        ("起動成功率", f"{n_succ / n_req * 100:.1f}%", f"{n_succ:,} / {n_req:,} 件"),
        ("60分以内に中断", f"{n_int / n_succ * 100:.1f}%", f"{n_int} / {n_succ:,} 件"),
        ("起動にかかる時間", "4.4秒", "平均（最大 31秒）"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    for ax, (label, value, sub) in zip(axes, tiles):
        ax.axis("off")
        ax.add_patch(Rectangle((0.03, 0.03), 0.94, 0.94, transform=ax.transAxes,
                               facecolor="#f4f3f0", edgecolor="none"))
        ax.text(0.5, 0.78, label, ha="center", va="center", fontsize=20, color=INK2,
                transform=ax.transAxes)
        ax.text(0.5, 0.45, value, ha="center", va="center", fontsize=52,
                fontweight="bold", color=PAPER_EDGE, transform=ax.transAxes)
        ax.text(0.5, 0.15, sub, ha="center", va="center", fontsize=15, color=MUTED,
                transform=ax.transAxes)
    fig.subplots_adjust(wspace=0.08)
    save(fig, "s11_overview.png")


# ── スライド12: ヒートマップ ────────────────────────────────────────────────
def fig_heatmap(df):
    g = df.groupby(["period", "region", "instance_type"])["completed"].agg(["sum", "count"])
    cols = [(r, i) for r in REGION_ORDER for i in INSTANCE_ORDER]
    f = np.array([[g.loc[(p, r, i), "sum"] / g.loc[(p, r, i), "count"]
                   for (r, i) in cols] for p in PERIOD_ORDER])
    print(f"F_comp(60) range = {f.min():.2f} – {f.max():.2f}")

    # 原稿の図1と同じ配色 (RdYlGn, 0〜1)
    cmap = PAPER_CMAP
    vmin, vmax = 0.0, 1.0

    from matplotlib.patches import Rectangle
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    GAP = 0.5                                   # リージョン間の隙間 (セル幅に対する比)
    nT, nP = len(INSTANCE_ORDER), len(PERIOD_ORDER)
    xpos = [k * (nT + GAP) + j for k in range(len(REGION_ORDER)) for j in range(nT)]

    fig, ax = plt.subplots(figsize=(17, 6.2))
    for y in range(nP):
        for c, x in enumerate(xpos):
            v = f[y, c]
            col = cmap((v - vmin) / (vmax - vmin))
            ax.add_patch(Rectangle((x - 0.5, y - 0.5), 1, 1, fc=col, ec="white", lw=2.5))
            dark = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2] < 0.5
            ax.text(x, y, f"{v:.2f}", ha="center", va="center", fontsize=18,
                    fontweight="bold" if v < 0.90 else "normal",
                    color="white" if dark else INK)
    ax.set_xlim(-0.6, xpos[-1] + 0.6)
    ax.set_ylim(nP - 0.5, -0.5)

    ax.set_xticks(xpos)
    ax.set_xticklabels([i.replace(".", "\n.") for _, i in cols], fontsize=16, color=INK2,
                       linespacing=1.1)
    ax.set_yticks(range(nP))
    ax.set_yticklabels([PERIOD_JA[p] for p in PERIOD_ORDER], fontsize=19)
    ax.tick_params(length=0)
    for k, r in enumerate(REGION_ORDER):
        ax.text(k * (nT + GAP) + (nT - 1) / 2, -0.85, REGION_LABELS[r], ha="center", va="center",
                fontsize=22, fontweight="bold", color=INK)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_ylabel("時間帯（ローカル時刻）", fontsize=18, color=INK2)
    ax.text(xpos[-1] / 2, -1.3, "リージョン", ha="center", va="bottom", fontsize=18, color=INK2)
    ax.set_xlabel("インスタンスタイプ", fontsize=18, color=INK2, labelpad=10)

    sm = ScalarMappable(norm=Normalize(vmin, vmax), cmap=cmap)
    cb = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.015)
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.ax.tick_params(labelsize=14, length=0)
    cb.outline.set_visible(False)
    cb.set_label("60分間 中断されなかった割合", fontsize=15, color=INK2)
    save(fig, "s12_heatmap.png")


# ── スライド12: N.Virginia c6a.large ────────────────────────────────────────
def fig_nv(df):
    d = df[(df["region"] == "us-east-1") & (df["instance_type"] == "c6a.large")]
    g = d.groupby("period")["completed"].agg(["sum", "count"]).reindex(PERIOD_ORDER)
    p = g["sum"] / g["count"]
    lo, hi = wilson(g["sum"].values, g["count"].values)
    print(g.assign(p=p, lo=lo, hi=hi))

    fig, ax = plt.subplots(figsize=(9, 5.4))
    x = np.arange(4)
    colors = {"Night": PAPER_BAR, "Morning": PAPER_RED}
    for xi, per in zip(x, PERIOD_ORDER):
        c = colors.get(per, GRAY_BAR)
        ax.errorbar(xi, p[per], yerr=[[p[per] - lo[xi]], [hi[xi] - p[per]]],
                    fmt="o", ms=14, color=c, ecolor=c, elinewidth=3, capsize=10,
                    capthick=3, zorder=3)
        ax.text(xi + 0.13, p[per], f"{p[per]:.2f}", va="center", fontsize=20,
                fontweight="bold" if per in colors else "normal",
                color=INK if per in colors else INK2)
    ax.set_xticks(x)
    ax.set_xticklabels([PERIOD_JA[q] for q in PERIOD_ORDER], fontsize=15)
    ax.set_ylim(0.60, 1.02)
    ax.set_yticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_ylabel("60分間 中断されなかった割合", fontsize=15, color=INK2)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor=INK2)
    ax.set_xlim(-0.5, 3.6)
    ax.text(-0.45, 0.615, "縦線は95%信頼区間（Wilson）", fontsize=13, color=MUTED)
    ax.set_title("N.Virginia・c6a.large", fontsize=18, loc="left", color=INK)
    save(fig, "s12_nv_c6a.png")


# ── スライド12: 表3 (N.Virginia c6a.large) ─────────────────────────────────
def fig_nv_table(df):
    d = df[(df["region"] == "us-east-1") & (df["instance_type"] == "c6a.large")]
    g = d.groupby("period")["completed"].agg(["sum", "count"]).reindex(PERIOD_ORDER)
    p = g["sum"] / g["count"]
    lo, hi = wilson(g["sum"].values, g["count"].values)

    header = ["時間帯", r"$F_\mathrm{comp}(60)$", "95%信頼区間", "$n$"]
    xs = [0.04, 0.50, 0.78, 0.96]
    aligns = ["left", "center", "center", "right"]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    row_h = 0.16
    y0 = 0.86
    ax.plot([0, 1], [y0 + 0.09] * 2, color=INK, lw=2.4)
    for x, h, a in zip(xs, header, aligns):
        ax.text(x, y0, h, ha=a, va="center", fontsize=17, color=INK2)
    ax.plot([0, 1], [y0 - 0.08] * 2, color=INK, lw=1.2)
    tint = {"Night": PAPER_BAR, "Morning": PAPER_RED}
    for k, per in enumerate(PERIOD_ORDER):
        y = y0 - 0.08 - row_h * (k + 0.5)
        if per in tint:
            ax.add_patch(Rectangle((0, y - row_h / 2), 1, row_h, color=tint[per],
                                   alpha=0.15, lw=0))
        strong = per in tint
        cells = [PERIOD_JA[per].replace("\n", "（") + "）", f"{p[per]:.2f}",
                 f"{lo[k]:.2f}–{hi[k]:.2f}", f"{int(g.loc[per, 'count'])}"]
        for j, (x, c, a) in enumerate(zip(xs, cells, aligns)):
            ax.text(x, y, c, ha=a, va="center",
                    fontsize=24 if j == 1 else 18,
                    fontweight="bold" if (strong and j == 1) else "normal",
                    color=tint[per] if (strong and j == 1) else INK)
    ax.plot([0, 1], [y0 - 0.08 - row_h * 4] * 2, color=INK, lw=2.4)
    ax.text(0, y0 - 0.08 - row_h * 4 - 0.07, "N.Virginia・c6a.large，信頼区間はWilsonの方法",
            fontsize=12, color=MUTED, va="top")
    save(fig, "s12_nv_table.png")


# ── スライド13: ハザード率 ──────────────────────────────────────────────────
def fig_hazard(ok):
    """10分ごとに「その時点で動いていたもののうち，次の10分で中断された割合」を棒で示す."""
    bins = [(k, k + 10) for k in range(0, 60, 10)]
    rates = []
    for lo, hi in bins:
        c = int(((ok["int"]) & (ok["u"] >= lo) & (ok["u"] < hi)).sum())
        risk = int(((~ok["int"]) | (ok["u"] >= lo)).sum())
        rates.append(c / risk * 100)
    print(f"10-min interruption share = {np.round(rates, 2)}")

    fig, ax = plt.subplots(figsize=(11, 5.6))
    x = np.arange(len(bins))
    ax.bar(x, rates, width=0.62, color=PAPER_BAR, edgecolor=PAPER_EDGE, linewidth=1.2, zorder=2)
    for xi, r in zip(x, rates):
        ax.text(xi, r + 0.04, f"{r:.1f}%", ha="center", va="bottom", fontsize=17,
                color=PAPER_EDGE, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{lo}〜{hi}分" for lo, hi in bins], fontsize=16)
    ax.set_ylim(0, 2.0)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0%", "0.5%", "1.0%", "1.5%", "2.0%"])
    ax.set_xlabel("起動からの経過時間", fontsize=17, color=INK2)
    ax.set_ylabel("中断率", fontsize=17, color=INK2)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK2, labelsize=15)
    ax.text(0, -0.25, "例：「10〜20分」の棒 ＝ 10分時点で動いていたもののうち，20分までに中断された割合",
            transform=ax.transAxes, fontsize=13, color=MUTED)
    save(fig, "s13_hazard.png")


if __name__ == "__main__":
    ok = load()
    n_req = 4320
    df = add_period(ok)
    fig_overview(ok, n_req)
    fig_heatmap(df)
    fig_nv(df)
    fig_nv_table(df)
    fig_hazard(ok)
