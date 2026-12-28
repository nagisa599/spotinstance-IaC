#!/usr/bin/env python3
"""comsys 発表スライド (モデルの章) 用の図. 色は原稿の図に合わせる.

slide_figures/s14_loss_timeline.png : スライド14 損失時間の考え方 (試行のタイムライン)
slide_figures/s13b_takeaway.png      : スライド13の締め (条件を選ぶ価値がある)
slide_figures/s14a_model_overview_simple.png : スライド14a シンプル版
slide_figures/s14a_model_overview.png : スライド14a モデルの入力と出力
slide_figures/s14_definitions.png   : スライド14 p, ū, s, L の定義と求め方
slide_figures/s14_loss_table.png    : スライド14 時間帯ごとの p, 再実行回数, ū, L (N.Virginia c6a.large)
slide_figures/s15_price_vs_loss.png : スライド15 料金ではなく損失時間を最小化する理由
slide_figures/s15_wilson.png        : スライド15 Wilson の下側信頼限界を使う理由
slide_figures/s16_decision.png      : スライド16 到着時刻ごとの決定例 (タイムライン)

数値は原稿の表4と一致する (L: Night 1.24, Morning 6.60, Afternoon 5.01, Evening 3.14 分).
損失時間は L = (1/p - 1)(ū + s) (中断によって増えた分だけ). model_eval.py と同じ.
"""
import numpy as np

from model_eval import loss
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

from make_figures import REGION_TZ, classify_period, load
from make_slide_figures import (INK, INK2, MUTED, GRID, PAPER_BAR, PAPER_EDGE,
                                PAPER_RED, PERIOD_ORDER, add_period, save,
                                wilson)

D = 60          # 処理時間 d [分]
DELTA = 6       # 許容遅延 Δ [時間]
MIN_FAIL = 3    # 中断例がこれ未満の条件では ū に全体の値を使う (原稿と同じ)
UTC_OFFSET = -4  # N.Virginia の測定期間中の時差 (EDT)
LIGHT_RED = "#F3DDDB"
LIGHT_BAR = "#DCE5EE"
NEUTRAL = "#EFEEEB"


def nv_table(df):
    s = df["startup_s"].astype(float).mean() / 60.0
    gf = df[df["int"] & (df["u"] < D)]
    pool = gf["u"].mean()
    nv = df[(df["region"] == "us-east-1") & (df["instance_type"] == "c6a.large")]
    T = {}
    for per in PERIOD_ORDER:
        g = nv[nv["period"] == per]
        n, k = len(g), int(g["completed"].sum())
        f = g[g["int"] & (g["u"] < D)]
        ub = f["u"].mean() if len(f) >= MIN_FAIL else pool
        p = k / n
        T[per] = dict(p=p, pl=wilson(k, n)[0], ub=ub, n=n,
                      L=loss(p, ub, s, "new"))
    return T, s


# ── スライド14: 損失時間のタイムライン ──────────────────────────────────────
def fig_loss_timeline(T, s):
    m = T["Morning"]
    fig, ax = plt.subplots(figsize=(13, 4.6))
    ax.set_xlim(-2, 92)
    ax.set_ylim(-0.75, 3.3)
    ax.axis("off")

    ub = m["ub"]
    rows = [  # (y, ラベル, 中断までの長さ or None)
        (2.2, "試行 1", ub),
        (1.0, "試行 2（再実行）", None),
    ]
    sw = 1.6  # 起動オーバーヘッド s は 4秒しかないので見える幅で描く
    for y, lab, u in rows:
        ax.text(-1, y, lab, ha="right", va="center", fontsize=16, color=INK)
        ax.add_patch(Rectangle((0, y - 0.28), sw, 0.56, color=MUTED, lw=0))
        if u is not None:
            ax.add_patch(Rectangle((sw, y - 0.28), u, 0.56, color=PAPER_RED, lw=0))
            ax.text(sw + u + 0.8, y, "中断", va="center", fontsize=17,
                    color=PAPER_RED, fontweight="bold")
            ax.text(sw + u / 2, y, f"ū ＝ 平均 {ub:.1f} 分", ha="center",
                    va="center", fontsize=15, color="white")
        else:
            ax.add_patch(Rectangle((sw, y - 0.28), D, 0.56, color=PAPER_BAR,
                                   ec=PAPER_EDGE, lw=1.2))
            ax.text(sw + D / 2, y, f"処理時間 d ＝ {D} 分", ha="center",
                    va="center", fontsize=15, color="white")
            ax.text(sw + D + 0.8, y, "完了", va="center", fontsize=17,
                    color=PAPER_EDGE, fontweight="bold")
    ax.annotate("起動 s（約4秒）", xy=(sw / 2, 2.2 + 0.3), xytext=(3, 3.05),
                fontsize=13, color=INK2,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))
    # 損失時間の括弧
    yb = 0.25
    ax.plot([0, sw + ub], [yb, yb], color=PAPER_RED, lw=2.5)
    for x in (0, sw + ub):
        ax.plot([x, x], [yb - 0.08, yb + 0.08], color=PAPER_RED, lw=2.5)
    ax.text((sw + ub) / 2, yb - 0.18, "中断1回で無駄になる時間（s ＋ ū）",
            ha="center", va="top", fontsize=15, color=PAPER_RED)
    ax.text(sw + ub + 6, yb + 0.15,
            "損失時間  L ＝ (1/p − 1) × (ū ＋ s)\n"
            "中断1回の無駄（ū ＋ s）が，平均 (1/p − 1) 回起きる",
            ha="left", va="top", fontsize=16, color=INK, linespacing=1.6)
    save(fig, "s14_loss_timeline.png")


# ── スライド14: 時間帯ごとの内訳 ───────────────────────────────────────────
def fig_loss_table(T, s):
    header = ["時間帯", "完了確率 p", "再実行回数\n1/p − 1", "中断までの\n平均時間 ū",
              "損失時間 L"]
    xs = [0.03, 0.42, 0.59, 0.77, 0.97]
    aligns = ["left", "center", "center", "center", "right"]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    y0, row_h = 0.80, 0.15
    ax.plot([0, 1], [0.97] * 2, color=INK, lw=2.4)
    for x, h, a in zip(xs, header, aligns):
        ax.text(x, y0 + 0.04, h, ha=a, va="center", fontsize=15, color=INK2,
                linespacing=1.3)
    ax.plot([0, 1], [y0 - 0.09] * 2, color=INK, lw=1.2)
    lab = {"Night": "Night（0–6時）", "Morning": "Morning（6–12時）",
           "Afternoon": "Afternoon（12–18時）", "Evening": "Evening（18–24時）"}
    for i, per in enumerate(PERIOD_ORDER):
        v = T[per]
        y = y0 - 0.09 - row_h * (i + 0.5)
        tint = {"Night": LIGHT_BAR, "Morning": LIGHT_RED}.get(per)
        if tint:
            ax.add_patch(Rectangle((0, y - row_h / 2), 1, row_h, color=tint, lw=0))
        cells = [lab[per], f"{v['p']:.2f}", f"{1 / v['p'] - 1:.2f} 回",
                 f"{v['ub']:.1f} 分", f"{v['L']:.2f} 分"]
        for j, (x, c, a) in enumerate(zip(xs, cells, aligns)):
            strong = j == 4 and tint
            ax.text(x, y, c, ha=a, va="center", fontsize=21 if j == 4 else 17,
                    fontweight="bold" if strong else "normal",
                    color={"Night": PAPER_EDGE, "Morning": PAPER_RED}[per]
                    if strong else INK)
    yl = y0 - 0.09 - row_h * 4
    ax.plot([0, 1], [yl] * 2, color=INK, lw=2.4)
    ax.text(0, yl - 0.05, f"N.Virginia・c6a.large，d＝{D}分．"
            f"L ＝ (1/p − 1) × (ū ＋ s)，s ＝ {s * 60:.1f}秒",
            fontsize=12, color=MUTED, va="top")
    save(fig, "s14_loss_table.png")


# ── スライド15: 料金ではなく損失時間 ───────────────────────────────────────
def fig_price_vs_loss():
    # 原稿 6.2節の値
    price_gap = (0.0445 / 0.0301 - 1) * 100     # Tokyo / N.Virginia (c6a.large)
    loss_gap = 4.00 / 60 * 100                  # 損失時間 / 処理時間
    fig, ax = plt.subplots(figsize=(10, 3.6))
    labels = ["リージョン間の価格差\n（Tokyo と N.Virginia，c6a.large）",
              "中断による時間の増加\n（N.Virginia，c6a.large，d＝60分）"]
    vals = [price_gap, loss_gap]
    cols = [MUTED, PAPER_RED]
    y = [1, 0]
    ax.barh(y, vals, height=0.55, color=cols, zorder=2)
    for yi, v in zip(y, vals):
        ax.text(v + 1, yi, f"＋{v:.0f}%" if v > 10 else f"＋{v:.1f}%",
                va="center", fontsize=24, fontweight="bold", color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=15)
    ax.set_xlim(0, 60)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "s15_price_vs_loss.png")


# ── スライド15: Wilson の下側信頼限界 ───────────────────────────────────────
def fig_wilson(df):
    picks = [
        ("ap-northeast-1", "g4dn.xlarge", "Night", "Tokyo・g4dn.xlarge・Night"),
        ("ap-northeast-1", "g4dn.xlarge", "Afternoon", "Tokyo・g4dn.xlarge・Afternoon"),
        ("us-east-1", "c6a.large", "Night", "N.Virginia・c6a.large・Night"),
    ]
    rows = []
    for r, t, per, lab in picks:
        g = df[(df["region"] == r) & (df["instance_type"] == t) & (df["period"] == per)]
        n, k = len(g), int(g["completed"].sum())
        rows.append((lab, k, n, k / n, wilson(k, n)[0]))
    print("wilson examples:", [(a, b, c, round(d, 3), round(e, 3)) for a, b, c, d, e in rows])

    fig, ax = plt.subplots(figsize=(12, 4.4))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, k, n, p, pl) in zip(y, rows):
        warn = n < 50
        c = PAPER_RED if warn else PAPER_BAR
        ax.plot([pl, p], [yi, yi], color=c, lw=4, solid_capstyle="butt", zorder=2)
        ax.plot(p, yi, "o", ms=15, mfc="white", mec=c, mew=3, zorder=3)
        ax.plot(pl, yi, "D", ms=13, color=c, zorder=3)
        ax.text(p + 0.004, yi + 0.27, f"点推定 {p:.2f}", fontsize=14, color=INK2,
                ha="left")
        ax.text(pl - 0.004, yi + 0.27, f"下側限界 {pl:.2f}", fontsize=16,
                color=c, ha="right", fontweight="bold")
        ax.text(1.035, yi, f"{k}/{n} 件", va="center", fontsize=15,
                color=PAPER_RED if warn else INK2,
                fontweight="bold" if warn else "normal")
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=15)
    ax.set_xlim(0.86, 1.07)
    ax.set_ylim(-0.6, len(rows) - 0.2)
    ax.set_xticks([0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.00])
    ax.set_xlabel("60分間 中断されなかった割合", fontsize=15, color=INK2)
    ax.grid(axis="x", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK2)
    ax.text(1.035, len(rows) - 0.45, "標本数", ha="left", fontsize=13, color=MUTED)
    save(fig, "s15_wilson.png")


# ── スライド16: 決定例のタイムライン ───────────────────────────────────────
def fig_decision(T, s):
    def per_local(h):
        return classify_period(int(h) % 24)

    def decide(t0_local):
        best = min(range(DELTA + 1),
                   key=lambda sh: (loss(T[per_local(t0_local + sh)]["pl"],
                                        T[per_local(t0_local + sh)]["ub"], s, "new"),
                                   sh))
        return best

    # 24時刻での集計 (原稿: 平均 4.00 → 2.66 分, 平均遅延 2.6 時間, 即時 6 時刻)
    L0 = [T[per_local(h)]["L"] for h in range(24)]
    sh_all = [decide(h) for h in range(24)]
    L1 = [T[per_local(h + sh)]["L"] for h, sh in zip(range(24), sh_all)]
    print(f"decision: L {np.mean(L0):.2f} -> {np.mean(L1):.2f}, "
          f"delay {np.mean(sh_all):.2f} h, immediate {sum(x == 0 for x in sh_all)}")

    examples = [0, 6, 15, 20, 22]   # 現地時刻 (待ち時間が 0,6,3,4,2 時間とばらけるように選ぶ)
    fig, ax = plt.subplots(figsize=(15, 6.4))
    x_max = 30
    # 上部の時間帯帯
    band_y = len(examples) + 0.35
    for start in range(0, x_max, 6):
        per = per_local(start)
        L = T[per]["L"]
        c = {"Night": LIGHT_BAR, "Morning": LIGHT_RED, "Afternoon": "#F6EBDB"}.get(per, NEUTRAL)
        ax.add_patch(Rectangle((start, band_y - 0.4), 6, 0.8, color=c, lw=0))
        ax.add_patch(Rectangle((start, -0.6), 6, band_y - 0.4 + 0.6,
                               color=c, alpha=0.35, lw=0))
        ax.text(start + 3, band_y + 0.12, per, ha="center", va="center",
                fontsize=15, color=INK)
        ax.text(start + 3, band_y - 0.2, f"L ＝ {L:.2f}分", ha="center",
                va="center", fontsize=13, color=INK2)
    for x in range(0, x_max + 1, 6):
        ax.plot([x, x], [-0.6, band_y + 0.4], color="white", lw=2)

    for i, t0 in enumerate(examples):
        y = len(examples) - 1 - i
        sh = decide(t0)
        t1 = t0 + sh
        p0, p1 = per_local(t0), per_local(t1)
        ax.add_patch(Rectangle((t0, y - 0.13), DELTA, 0.26, color=GRID, lw=0))
        ax.plot(t0, y, "o", ms=14, mfc="white", mec=INK2, mew=2.5, zorder=4,
                clip_on=False)
        if sh > 0:
            ax.add_patch(FancyArrowPatch((t0 + 0.25, y), (t1 - 0.3, y),
                                         arrowstyle="-|>", mutation_scale=22,
                                         color=PAPER_EDGE, lw=2.5, zorder=3))
        ax.plot(t1, y, "D", ms=15, color=PAPER_EDGE, zorder=5, clip_on=False)
        ax.text(-1.0, y, f"{t0}時に到着", ha="right", va="center", fontsize=16,
                color=INK)
        note = "すぐ実行" if sh == 0 else f"{sh}時間 待つ"
        ax.text(x_max + 0.4, y + 0.13, note, va="center", fontsize=15,
                color=PAPER_EDGE, fontweight="bold")
        ax.text(x_max + 0.4, y - 0.2,
                f"L {T[p0]['L']:.2f} → {T[p1]['L']:.2f}分", va="center",
                fontsize=13, color=INK2)

    ax.set_xlim(-0.7, x_max)
    ax.set_ylim(-0.6, band_y + 0.45)
    ax.set_xticks(range(0, x_max + 1, 3))
    ax.set_xticklabels([f"{h % 24}" for h in range(0, x_max + 1, 3)], fontsize=14,
                       color=INK2)
    ax.set_xlabel("N.Virginia の現地時刻（時）", fontsize=15, color=INK2)
    ax.set_yticks([])
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    # 凡例
    ly = -1.55
    ax.plot(0.3, ly, "o", ms=12, mfc="white", mec=INK2, mew=2.5, clip_on=False)
    ax.text(0.8, ly, "到着時刻", va="center", fontsize=13, color=INK2)
    ax.add_patch(Rectangle((4.3, ly - 0.1), 1.6, 0.2, color=GRID, lw=0,
                           clip_on=False))
    ax.text(6.2, ly, f"待機可能時間（Δ＝{DELTA}時間）", va="center", fontsize=13,
            color=INK2)
    ax.plot(13.5, ly, "D", ms=12, color=PAPER_EDGE, clip_on=False)
    ax.text(14.0, ly, "モデルが選んだ実行開始時刻", va="center", fontsize=13,
            color=INK2)
    save(fig, "s16_decision.png")


# ── スライド14: 記号の定義 ─────────────────────────────────────────────────
def fig_definitions(df, T, s):
    nv = df[(df["region"] == "us-east-1") & (df["instance_type"] == "c6a.large")
            & (df["period"] == "Morning")]
    n, k = len(nv), int(nv["completed"].sum())
    nf = int((nv["int"] & (nv["u"] < D)).sum())
    m = T["Morning"]
    rows = [
        ("p", r"$p$", "完了確率",
         f"{D}分間，中断されずに\n動き続けた割合",
         "中断されなかった件数\n÷ 起動できた件数",
         f"{k} / {n} ＝ {m['p']:.2f}"),
        ("u", r"$\bar{u}$", "中断までの\n平均時間",
         f"{D}分以内に中断されたとき，\n起動から中断までの時間の平均",
         f"{D}分以内に中断された\n試行の稼働時間を平均",
         f"{nf}件の平均 ＝ {m['ub']:.1f}分"),
        ("s", r"$s$", "起動\nオーバーヘッド",
         "起動を始めてから\nrunning になるまでの時間",
         "全インスタンスの平均\n（全条件で共通）",
         f"{s * 60:.1f}秒"),
        ("L", r"$L$", "損失時間",
         "中断が原因で増える時間の\n期待値（中断がなければ 0）",
         r"$(1/p - 1) \times (\bar{u} + s)$" + "\n再実行回数 × 中断1回の無駄",
         f"{1 / m['p'] - 1:.3f} × ({m['ub']:.1f} ＋ {s:.2f})\n＝ {m['L']:.2f}分"),
    ]
    header = ["記号", "名前", "意味", "求め方", "例（Morning）"]
    xs = [0.035, 0.08, 0.22, 0.50, 0.75]
    fig, ax = plt.subplots(figsize=(17, 6.2))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    top, head_h, row_h = 0.97, 0.09, 0.205
    ax.plot([0, 1], [top] * 2, color=INK, lw=2.4)
    for x, h in zip(xs, header):
        ax.text(x, top - head_h / 2, h, ha="center" if x == xs[0] else "left",
                va="center", fontsize=15, color=INK2)
    ax.plot([0, 1], [top - head_h] * 2, color=INK, lw=1.2)
    for i, (sym, label, name, mean, how, ex) in enumerate(rows):
        y = top - head_h - row_h * (i + 0.5)
        if sym == "L":
            ax.add_patch(Rectangle((0, y - row_h / 2), 1, row_h, color=LIGHT_RED, lw=0))
        elif i % 2 == 1:
            ax.add_patch(Rectangle((0, y - row_h / 2), 1, row_h, color=NEUTRAL,
                                   alpha=0.6, lw=0))
        ax.text(xs[0], y, label, ha="center", va="center", fontsize=34,
                color=PAPER_RED if sym == "L" else PAPER_EDGE)
        ax.text(xs[1], y, name, va="center", fontsize=16, color=INK, linespacing=1.3)
        ax.text(xs[2], y, mean, va="center", fontsize=16, color=INK, linespacing=1.5)
        ax.text(xs[3], y, how, va="center", fontsize=16, color=INK, linespacing=1.5)
        ax.text(xs[4], y, ex, va="center", fontsize=16, linespacing=1.5,
                color=PAPER_RED if sym == "L" else INK,
                fontweight="bold" if sym == "L" else "normal")
    yl = top - head_h - row_h * len(rows)
    ax.plot([0, 1], [yl] * 2, color=INK, lw=2.4)
    ax.text(0, yl - 0.025, f"p と ū は実行条件（リージョン・インスタンスタイプ・時間帯）ごとに測定データから計算．"
            f"例は N.Virginia・c6a.large・Morning（6–12時），d ＝ {D}分",
            fontsize=12, color=MUTED, va="top")
    save(fig, "s14_definitions.png")


# ── スライド14a: モデルの問題設定 ──────────────────────────────────────────
def fig_overview():
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(16, 7.2))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    def box(x, y, w, h, fc, ec, lw=0):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                    fc=fc, ec=ec, lw=lw))

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=28, color=INK2, lw=2.5))

    # 列見出し
    for x, t in [(2.35, "入力（ジョブ）"), (8.0, "実行条件決定モデル"), (13.65, "出力（実行条件）")]:
        ax.text(x, 6.75, t, ha="center", va="center", fontsize=19, fontweight="bold",
                color=INK)

    # 入力
    box(0.2, 2.4, 4.3, 3.9, NEUTRAL, "none")
    items_in = [("到着時刻", r"$t_0$", "6時"), ("処理時間", r"$d$", "60分"),
                ("待機可能時間", r"$\Delta$", "6時間")]
    for i, (name, sym, ex) in enumerate(items_in):
        y = 5.55 - i * 1.2
        ax.text(0.5, y, name, va="center", fontsize=17, color=INK)
        ax.text(2.85, y, sym, va="center", fontsize=21, color=INK)
        ax.text(4.25, y, ex, va="center", ha="right", fontsize=15, color=INK2)

    # モデル
    box(5.6, 2.4, 4.8, 3.9, LIGHT_BAR, PAPER_EDGE, lw=2)
    ax.text(8.0, 5.55, "Δ の範囲で候補を全部調べ，", ha="center", va="center",
            fontsize=17, color=INK)
    ax.text(8.0, 4.95, "損失時間 L が最小の条件を選ぶ", ha="center", va="center",
            fontsize=17, color=INK, fontweight="bold")
    ax.plot([6.0, 10.0], [4.35, 4.35], color=PAPER_BAR, lw=1.2)
    ax.text(8.0, 3.75, "候補 ＝ リージョン × タイプ × 時刻", ha="center", va="center",
            fontsize=15, color=INK2)
    ax.text(8.0, 3.15, "（最大 4 × 3 × 24 ＝ 288 通り）", ha="center", va="center",
            fontsize=15, color=INK2)

    # 出力
    box(11.5, 2.4, 4.3, 3.9, PAPER_EDGE, "none")
    items_out = [("いつ", "開始時刻 $t$", "12時"), ("どこで", "リージョン $r$", "N.Virginia"),
                 ("どのタイプで", r"タイプ $\tau$", "c6a.large")]
    for i, (q, name, ex) in enumerate(items_out):
        y = 5.55 - i * 1.2
        ax.text(11.8, y + 0.2, q, va="center", fontsize=18, color="white",
                fontweight="bold")
        ax.text(11.8, y - 0.28, name, va="center", fontsize=14, color="#DCE5EE")
        ax.text(15.55, y, ex, va="center", ha="right", fontsize=15, color="white")

    arrow(4.6, 4.35, 5.5, 4.35)
    arrow(10.5, 4.35, 11.4, 4.35)

    # 測定データ → 表 → モデル
    box(5.6, 0.25, 4.8, 1.45, "white", PAPER_BAR, lw=1.5)
    ax.text(8.0, 1.2, "実測に基づく表（48 条件）", ha="center", va="center",
            fontsize=17, color=INK, fontweight="bold")
    ax.text(8.0, 0.65, "条件ごとの p（完了確率）と ū", ha="center",
            va="center", fontsize=14, color=INK2)
    arrow(8.0, 1.8, 8.0, 2.3)
    ax.text(2.6, 0.97, "15日間の測定\n（起動リクエスト 4,320 件）", ha="center",
            va="center", fontsize=14, color=INK2, linespacing=1.4)
    arrow(4.55, 0.97, 5.5, 0.97)

    ax.text(15.8, 2.05, "例はスライド16の「6時に到着」", ha="right", va="center",
            fontsize=12, color=MUTED)
    save(fig, "s14a_model_overview.png")


# ── スライド13の締め: 実行条件を選ぶ価値がある ─────────────────────────────
def fig_takeaway():
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(16, 5.6))
    ax.set_xlim(0, 16)
    ax.set_ylim(0.9, 6.5)
    ax.axis("off")

    def box(x, y, w, h, fc, ec="none", lw=0):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                    fc=fc, ec=ec, lw=lw))

    cards = [
        (0.3, "スライド12", "実行条件によって\n完了確率が変わる",
         "0.73 〜 1.00", "同じ場所・同じタイプでも，時間帯で\nNight 0.97 / Morning 0.78"),
        (5.75, "スライド13", "長く動かしても\n中断されやすくはならない",
         "増加傾向なし", "1分あたりの中断率は\n0.06〜0.12%/分で上下するだけ"),
    ]
    for x, tag, head, big, sub in cards:
        box(x, 2.0, 4.8, 4.3, NEUTRAL)
        ax.text(x + 0.3, 5.95, tag, va="center", fontsize=13, color=MUTED)
        ax.text(x + 2.4, 5.15, head, ha="center", va="center", fontsize=18,
                color=INK, linespacing=1.4)
        ax.text(x + 2.4, 3.75, big, ha="center", va="center", fontsize=30,
                fontweight="bold", color=PAPER_EDGE)
        ax.text(x + 2.4, 2.75, sub, ha="center", va="center", fontsize=14,
                color=INK2, linespacing=1.5)
    ax.text(5.43, 4.15, "＋", ha="center", va="center", fontsize=34, color=INK2)

    # 結論
    box(11.3, 2.0, 4.4, 4.3, PAPER_EDGE)
    ax.text(13.5, 5.6, "中断を減らすには", ha="center", va="center", fontsize=17,
            color="#DCE5EE")
    ax.text(13.5, 4.55, "どれだけ長く\nではなく", ha="center", va="center",
            fontsize=17, color="#DCE5EE", linespacing=1.4)
    ax.text(13.5, 3.35, "いつ・どこで・\nどのタイプで", ha="center", va="center",
            fontsize=24, fontweight="bold", color="white", linespacing=1.3)
    ax.text(13.5, 2.45, "を選ぶのが効く", ha="center", va="center", fontsize=17,
            color="#DCE5EE")
    ax.add_patch(FancyArrowPatch((10.7, 4.15), (11.2, 4.15), arrowstyle="-|>",
                                 mutation_scale=30, color=INK2, lw=3))

    # 次へ
    ax.text(15.7, 1.3, "→ 選び方を決めるのが「実行条件決定モデル」",
            ha="right", va="center", fontsize=17, color=PAPER_EDGE, fontweight="bold")
    save(fig, "s13b_takeaway.png")


# ── スライド14a (シンプル版): 入力 → モデル → 出力 ─────────────────────────
def fig_overview_simple():
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(16, 4.6))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    def box(x, w, fc, ec="none", lw=0):
        ax.add_patch(FancyBboxPatch((x, 0.9), w, 3.1,
                                    boxstyle="round,pad=0,rounding_size=0.2",
                                    fc=fc, ec=ec, lw=lw))

    def arrow(x0, x1):
        ax.add_patch(FancyArrowPatch((x0, 2.45), (x1, 2.45), arrowstyle="-|>",
                                     mutation_scale=32, color=INK2, lw=3))

    # 入力
    box(0.2, 4.4, NEUTRAL)
    ax.text(2.4, 3.45, "ジョブ", ha="center", va="center", fontsize=22,
            fontweight="bold", color=INK)
    ax.text(2.4, 2.1, "届いた時刻\n処理時間\n待てる時間", ha="center", va="center",
            fontsize=18, color=INK2, linespacing=1.5)

    # モデル
    box(5.8, 4.4, LIGHT_BAR, PAPER_EDGE, lw=2.5)
    ax.text(8.0, 3.45, "モデル", ha="center", va="center", fontsize=22,
            fontweight="bold", color=INK)
    ax.text(8.0, 2.35, "損失時間が最小の\n条件を選ぶ", ha="center", va="center",
            fontsize=19, color=INK, linespacing=1.5)
    ax.text(8.0, 1.3, "（実測データの表を使う）", ha="center", va="center",
            fontsize=14, color=INK2)

    # 出力
    box(11.4, 4.4, PAPER_EDGE)
    ax.text(13.6, 3.45, "実行条件", ha="center", va="center", fontsize=22,
            fontweight="bold", color="white")
    ax.text(13.6, 2.1, "いつ\nどこで\nどのタイプで", ha="center", va="center",
            fontsize=19, color="white", linespacing=1.5, fontweight="bold")

    arrow(4.7, 5.7)
    arrow(10.3, 11.3)
    save(fig, "s14a_model_overview_simple.png")


if __name__ == "__main__":
    df = add_period(load())
    T, s = nv_table(df)
    for per in PERIOD_ORDER:
        print(per, {k: round(float(v), 3) for k, v in T[per].items()})
    fig_loss_timeline(T, s)
    fig_loss_table(T, s)
    fig_price_vs_loss()
    fig_wilson(df)
    fig_decision(T, s)
    fig_definitions(df, T, s)
    fig_overview()
    fig_takeaway()
    fig_overview_simple()
