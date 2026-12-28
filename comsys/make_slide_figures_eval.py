#!/usr/bin/env python3
"""comsys 発表スライド (評価の章) 用の図. 色は原稿の図に合わせる.

slide_figures/s20_delta.png      : 許容遅延 Δ ごとの B1 の損失時間 (表5)
slide_figures/s21_strategies.png : 戦略ごとの損失時間 (表6)
slide_figures/s18_table4.png     : 到着時刻ごとの決定例 (表4)
slide_figures/s19_strategies_table.png : 4つの戦略の定義
slide_figures/s20_table5.png     : 許容遅延ごとの B1 の詳細 (表5)
slide_figures/s21_zero_prob.png  : 中断率と「n件中0件」になる確率
slide_figures/s21_choices.png    : B2/B3 が選んだ条件のうち中断0件の条件の割合
slide_figures/s23_months.png     : 5月と10月の時間帯別完了確率 (N.Virginia c6a.large)
slide_figures/s23_cross.png      : 期間をまたいだ B1 の削減率 (原稿にはない追加の検証)
slide_figures/s21_compare_table.png : B0 と B1〜B3 の比較 (タイプ別, 12通りで評価)
slide_figures/s20c_breakdown.png : B1 の42%を「信頼できる4つ」と「中断0件を含む8つ」に分けた図
slide_figures/s21_zero_share.png : 戦略ごとに「中断が一度も観測されていない条件」を選んだ割合
slide_figures/s20c_simple.png  : 信頼できる4つの組み合わせごとの B0〜B3 の損失時間 (B1 平均 −26%)
slide_figures/s13_hazard_table.png : 経過時間ごとの中断率 (前半30分と後半30分の比較つき)
slide_figures/s25_future.png     : 今後の展望 (データを増やす / ツール化) 1枚版
slide_figures/s25_future_icons.png : 今後の展望 1枚版 (アイコンつき)
slide_figures/s26_summary.png      : まとめ (やったこと / わかったこと / 今後)
slide_figures/s26_summary_flow.png : まとめ (背景〜今後を1枚で)
slide_figures/s21_unreliable.png   : B2・B3 が信頼できない理由 (中断0件の条件を選ぶ割合と 0件≠中断しない)
slide_figures/s21_ci_table.png     : B0〜B3 の損失時間の点推定と 95% 信頼区間で見た範囲
slide_figures/s21_ci_forest.png    : 完了確率の不確かさを伝播させた削減率の95%区間 (B1〜B3)
slide_figures/s99_appendix_optimistic.png : 付録 中断0件の条件の表の値が楽観的になる理由
slide_figures/s25a_future_data.png : 今後の展望① データを増やす
slide_figures/s25b_future_app.png  : 今後の展望② 実行条件を自動で決めるツールにする
slide_figures/s20b_generalize.png : 12通り (4リージョン × 3タイプ) それぞれの B1 の削減率 (原稿にはない追加の検証)

数値は model_eval.py (損失時間 L = (1/p - 1)(ū + s)) で計算する.
"""
import numpy as np
import matplotlib.pyplot as plt

from make_figures import load
from make_slide_figures import INK, INK2, MUTED, GRID, PAPER_BAR, PAPER_EDGE, add_period, save, wilson
from model_eval import REGIONS, TYPE, loss, period_at, solve, tables

LIGHT_BAR = "#DCE5EE"
NEUTRAL = "#C9C8C3"
PAPER_RED = "#C1554E"
LIGHT_RED = "#F3DDDB"
HEAD = "#EFEEEB"
NV = ["us-east-1"]


def mean_L(T, s, regions, delta):
    return np.mean([solve(T, s, "new", h, regions, delta)["L"] for h in range(24)])


def style(ax):
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(left=False, labelleft=False, colors=INK)
    ax.set_axisbelow(True)


def fig_delta(T, s):
    nv = ["us-east-1"]
    L0 = mean_L(T, s, nv, 0)
    deltas = [0, 3, 6, 12]
    Ls = [mean_L(T, s, nv, d) for d in deltas]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    colors = [NEUTRAL if d == 0 else (PAPER_EDGE if d == 6 else PAPER_BAR) for d in deltas]
    x = np.arange(len(deltas))
    ax.bar(x, Ls, width=0.58, color=colors)
    for i, (d, L) in enumerate(zip(deltas, Ls)):
        ax.text(i, L + 0.12, f"{L:.2f}分", ha="center", va="bottom", fontsize=22,
                color=INK, fontweight="bold")
        if d > 0:
            ax.text(i, L / 2, f"−{(1 - L / L0) * 100:.0f}%", ha="center", va="center",
                    fontsize=22, color="white", fontweight="bold")
    ax.set_xticks(x, ["0時間\n（すぐ実行）", "3時間", "6時間", "12時間"], fontsize=19)
    ax.set_xlabel("許容遅延 Δ（開始を遅らせてよい時間）", fontsize=19, color=INK2, labelpad=10)
    ax.set_ylim(0, 4.9)
    style(ax)
    save(fig, "s20_delta.png")


def fig_strategies(T, s):
    nv = ["us-east-1"]
    rows = [("B0", "選ばない", nv, 0), ("B1", "開始時刻", nv, 6),
            ("B2", "リージョン", REGIONS, 0), ("B3", "リージョン\n＋開始時刻", REGIONS, 6)]
    L0 = mean_L(T, s, nv, 0)
    Ls = [mean_L(T, s, r, d) for _, _, r, d in rows]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    x = np.arange(len(rows))
    for i, L in enumerate(Ls):
        if i == 0:
            ax.bar(i, L, width=0.58, color=NEUTRAL)
        elif i == 1:
            ax.bar(i, L, width=0.58, color=PAPER_EDGE)
        else:
            ax.bar(i, L, width=0.58, color=LIGHT_BAR, edgecolor=PAPER_BAR,
                   hatch="//", linewidth=1.5)
        lab = f"{L:.2f}分" if i == 0 else f"{L:.2f}分\n−{(1 - L / L0) * 100:.0f}%"
        ax.text(i, L + 0.12, lab, ha="center", va="bottom", fontsize=21,
                color=INK if i < 2 else MUTED, fontweight="bold" if i < 2 else "normal")
    ax.set_xticks(x, [f"{b}\n{t}" for b, t, _, _ in rows], fontsize=19)
    ax.plot([1.7, 3.3], [2.05, 2.05], color=MUTED, lw=1)
    ax.text(2.5, 2.15, "中断0件の条件を選んでいる\n（割り引いて見る）", ha="center",
            va="bottom", fontsize=17, color=MUTED)
    ax.set_ylim(0, 5.2)
    style(ax)
    save(fig, "s21_strategies.png")



def draw_table(name, header, rows, widths, hl=(), size=(13, 4), fs=20, notes=None):
    """行の高さをそろえた表. hl の行は薄い青で強調する."""
    fig, ax = plt.subplots(figsize=size)
    n = len(rows) + 1
    ax.set_xlim(0, sum(widths))
    ax.set_ylim(n, 0)
    ax.axis("off")
    xs = np.cumsum([0] + widths)
    ax.add_patch(plt.Rectangle((0, 0), xs[-1], 1, color=HEAD, lw=0))
    for i, r in enumerate(rows):
        if i in hl:
            ax.add_patch(plt.Rectangle((0, i + 1), xs[-1], 1, color=LIGHT_BAR, lw=0))
    for j, h in enumerate(header):
        ax.text((xs[j] + xs[j + 1]) / 2, 0.5, h, ha="center", va="center",
                fontsize=fs - 1, color=INK2, fontweight="bold")
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            bold = i in hl and j > 0
            ax.text((xs[j] + xs[j + 1]) / 2, i + 1.5, v, ha="center", va="center",
                    fontsize=fs, color=INK, fontweight="bold" if bold else "normal")
    for y in range(1, n + 1):
        ax.plot([0, xs[-1]], [y, y], color=GRID if y < n else INK2, lw=1)
    ax.plot([0, xs[-1]], [0, 0], color=INK2, lw=1.5)
    if notes:
        ax.text(0, n + 0.35, notes, ha="left", va="top", fontsize=fs - 4, color=MUTED)
    save(fig, name)


def local_label(h):
    lh = (h - 4) % 24
    return f"{lh}時（{period_at('us-east-1', h)}）"


def fig_table4(T, s):
    rows = []
    for h in [0, 4, 10, 16, 22]:
        b0 = solve(T, s, "new", h, NV, 0)
        b1 = solve(T, s, "new", h, NV, 6)
        rows.append([local_label(h), f"{b0['L']:.2f}",
                     "すぐ実行" if b1["shift"] == 0 else f"{b1['shift']}時間待つ",
                     f"{(h + b1['shift'] - 4) % 24}時（{b1['period']}）", f"{b1['L']:.2f}"])
    B0 = np.mean([solve(T, s, "new", h, NV, 0)["L"] for h in range(24)])
    B1 = [solve(T, s, "new", h, NV, 6) for h in range(24)]
    rows.append(["24時刻の平均", f"{B0:.2f}", f"平均 {np.mean([x['shift'] for x in B1]):.1f}時間",
                 "", f"{np.mean([x['L'] for x in B1]):.2f}"])
    draw_table("s18_table4.png",
               ["届いた時刻（現地）", "すぐ実行 L [分]", "モデルの決定", "開始する時刻", "決定後 L [分]"],
               rows, [3.2, 2.4, 2.4, 3.2, 2.4], hl=(5,), size=(15, 4.8),
               notes="N.Virginia（現地時間 = UTC−4），c6a.large，d = 60分，Δ = 6時間")


def fig_strategies_table():
    rows = [["B0", "到着時刻", "固定", "固定", "何も選ばない（基準）"],
            ["B1", "Δ 以内で選ぶ", "固定", "固定", "待つだけ（主結果）"],
            ["B2", "到着時刻", "4つから選ぶ", "固定", "場所を移す"],
            ["B3", "Δ 以内で選ぶ", "4つから選ぶ", "固定", "両方"]]
    draw_table("s19_strategies_table.png",
               ["戦略", "開始時刻", "リージョン", "インスタンスタイプ", "一言で"],
               rows, [1.3, 2.7, 2.7, 3.2, 3.6], hl=(1,), size=(15, 3.8),
               notes="固定 ＝ 利用者が指定した値．Δ（許容遅延）= 6時間（時間帯の幅）．"
                     "12通り（4リージョン × 3タイプ）それぞれで評価")


def fig_table5(T, s):
    B0 = [solve(T, s, "new", h, NV, 0) for h in range(24)]
    L0 = np.mean([x["L"] for x in B0])
    rows = []
    for d in [0, 3, 6, 12]:
        R = [solve(T, s, "new", h, NV, d) for h in range(24)]
        L = np.mean([x["L"] for x in R])
        rows.append([f"{d}時間", f"{L:.2f}", "−" if d == 0 else f"{(1 - L / L0) * 100:.0f}%",
                     f"{np.mean([x['p'] for x in R]):.3f}",
                     f"{np.mean([x['shift'] for x in R]):.1f}時間",
                     f"{sum(x['shift'] == 0 for x in R)} / 24"])
    draw_table("s20_table5.png",
               ["許容遅延 Δ", "L [分]", "削減率", "完了確率 p", "平均の待ち時間", "すぐ実行した数"],
               rows, [2.4, 2.0, 2.0, 2.4, 2.8, 2.8], hl=(2,), size=(15, 3.9),
               notes="B1（N.Virginia，c6a.large，d = 60分）．Δ = 0 は B0 と同じ")


def fig_zero_prob():
    q = np.linspace(0, 0.06, 400)
    fig, ax = plt.subplots(figsize=(11, 5.4))
    for n, c, lab, x0 in [(90, PAPER_EDGE, "標本90件", 2.0), (35, PAPER_BAR, "標本35件", 3.6)]:
        ax.plot(q * 100, (1 - q) ** n * 100, color=c, lw=3.5)
        ax.text(x0, (1 - x0 / 100) ** n * 100 + 3, lab, color=c, fontsize=20,
                fontweight="bold", ha="left", va="bottom")
    p1 = 0.99 ** 90 * 100
    ax.plot([1, 1], [0, p1], color=PAPER_RED, lw=1.5, ls="--")
    ax.plot([0, 1], [p1, p1], color=PAPER_RED, lw=1.5, ls="--")
    ax.scatter([1], [p1], color=PAPER_RED, s=90, zorder=5)
    ax.annotate(f"中断率1%でも，90件中0件に\nなる確率は {p1:.0f}%", xy=(1, p1), xytext=(1.9, 78),
                color=PAPER_RED, fontsize=19, va="center",
                arrowprops=dict(arrowstyle="-", color=PAPER_RED, lw=1.2))
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 100)
    ax.set_xlabel("本当の中断率 [%]", fontsize=19, color=INK2)
    ax.set_ylabel("中断が1件も観測されない確率 [%]", fontsize=19, color=INK2)
    ax.tick_params(labelsize=17, colors=INK2)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    save(fig, "s21_zero_prob.png")


def fig_choices(T, s):
    fig, ax = plt.subplots(figsize=(11, 3.6))
    for i, (name, d) in enumerate([("B2", 0), ("B3", 6)]):
        R = [solve(T, s, "new", h, REGIONS, d) for h in range(24)]
        z = sum(x["p"] == 1.0 for x in R)
        y = 1 - i
        ax.barh(y, z, color=PAPER_RED, height=0.55)
        ax.barh(y, 24 - z, left=z, color=NEUTRAL, height=0.55)
        ax.text(z / 2, y, f"中断0件の条件  {z}", ha="center", va="center", color="white",
                fontsize=19, fontweight="bold")
        if 24 - z >= 7:
            ax.text(z + (24 - z) / 2, y, f"それ以外  {24 - z}", ha="center", va="center",
                    color=INK, fontsize=19)
        else:
            ax.text(24.3, y, f"それ以外 {24 - z}", ha="left", va="center", color=INK2, fontsize=18)
    ax.set_yticks([1, 0], ["B2", "B3"], fontsize=21)
    ax.set_xlim(0, 30)
    ax.set_xticks([0, 6, 12, 18, 24])
    ax.tick_params(axis="x", labelsize=16, colors=MUTED)
    ax.set_xlabel("24通りの到着時刻のうち，選ばれた条件の数", fontsize=17, color=INK2)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "s21_choices.png")


def fig_months(df):
    g = df[(df["region"] == "us-east-1") & (df["instance_type"] == TYPE)].copy()
    g["month"] = g["launch_time"].str[5:7]
    pers = ["Night", "Morning", "Afternoon", "Evening"]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    for k, (m, lab, c, off) in enumerate([("05", "5月", PAPER_BAR, -0.1), ("10", "10月", PAPER_EDGE, 0.1)]):
        for i, per in enumerate(pers):
            h = g[(g["month"] == m) & (g["period"] == per)]
            kk, n = int(h["completed"].sum()), len(h)
            lo, hi = wilson(kk, n)
            ax.plot([i + off, i + off], [lo, hi], color=c, lw=2.5)
            ax.scatter([i + off], [kk / n], color=c, s=110, zorder=5,
                       marker="o" if m == "05" else "s", label=lab if i == 0 else None)
            ax.text(i + off + (-0.07 if m == "05" else 0.07), kk / n, f"{kk / n:.2f}",
                    fontsize=16, color=c, ha="right" if m == "05" else "left", va="center")
    ax.set_xticks(range(4), ["Night\n0–6時", "Morning\n6–12時", "Afternoon\n12–18時", "Evening\n18–24時"],
                  fontsize=18)
    ax.set_ylim(0.45, 1.02)
    ax.set_xlim(-0.55, 3.45)
    ax.set_ylabel("期限60分の完了確率", fontsize=19, color=INK2)
    ax.tick_params(axis="y", labelsize=16, colors=INK2)
    ax.legend(fontsize=18, frameon=False, loc="lower right")
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    save(fig, "s23_months.png")


def cross_reduction(train, test):
    T1, s1 = tables(train)
    T2, s2 = tables(test)
    out = []
    for d in [0, 6]:
        Ls = []
        for h in range(24):
            c = solve(T1, s1, "new", h, NV, d)
            e = T2[("us-east-1", TYPE, c["period"])]
            Ls.append(loss(e["p"], e["ub"], s2, "new"))
        out.append(np.mean(Ls))
    return 1 - out[1] / out[0]


def fig_cross(df):
    m = df["launch_time"].str[5:7]
    d5, d10 = df[m == "05"], df[m == "10"]
    rows = [("15日合算で選んで\n15日合算で評価", cross_reduction(df, df), PAPER_EDGE),
            ("5月で選んで\n10月で評価", cross_reduction(d5, d10), PAPER_RED),
            ("10月で選んで\n5月で評価", cross_reduction(d10, d5), PAPER_RED)]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    for i, (lab, r, c) in enumerate(rows):
        ax.bar(i, r * 100, color=c, width=0.55)
        ax.text(i, r * 100 + 1, f"−{r * 100:.0f}%", ha="center", va="bottom", fontsize=24,
                fontweight="bold", color=INK)
    ax.set_xticks(range(3), [r[0] for r in rows], fontsize=18)
    ax.set_ylim(0, 45)
    ax.set_ylabel("B1 の損失時間の削減率 [%]", fontsize=19, color=INK2)
    ax.tick_params(axis="y", labelsize=16, colors=INK2)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    save(fig, "s23_cross.png")



REGION_JA = {"us-east-1": "N.Virginia", "eu-west-1": "Ireland",
             "ap-northeast-1": "Tokyo", "ap-southeast-1": "Singapore"}
TYPES = ["c6a.large", "g4dn.xlarge", "t3.micro"]
PERIODS = ["Night", "Morning", "Afternoon", "Evening"]


def b1_combo(T, s, r, ty, delta):
    """リージョンとタイプを固定し, 開始時刻だけを選ぶ (B1). 24到着時刻の平均 L."""
    Ls = []
    for h in range(24):
        best = None
        for sh in range(delta + 1):
            c = T[(r, ty, period_at(r, h + sh))]
            key = (loss(c["pl"], c["ub"], s, "new"), sh)
            if best is None or key < best[0]:
                best = (key, c)
        c = best[1]
        Ls.append(loss(c["p"], c["ub"], s, "new"))
    return np.mean(Ls)


def fig_generalize(T, s):
    rows = []
    for r in REGIONS:
        for ty in TYPES:
            L0, L1 = b1_combo(T, s, r, ty, 0), b1_combo(T, s, r, ty, 6)
            ok = all(T[(r, ty, p)]["p"] < 1 for p in PERIODS)
            rows.append((f"{REGION_JA[r]}  {ty}", L0, L1, 1 - L1 / L0, ok))
    rel = [x for x in rows if x[4]]
    pooled = 1 - np.mean([x[2] for x in rel]) / np.mean([x[1] for x in rel])
    rows.sort(key=lambda x: (not x[4], -x[3]))
    fig, ax = plt.subplots(figsize=(13, 7.6))
    y = np.arange(len(rows))[::-1].astype(float)
    y[4:] = y[4:] - 1.3           # 信頼できる4つと残りの間を空ける
    y = y - y.min()
    for yi, (lab, L0, L1, red, ok) in zip(y, rows):
        if ok:
            ax.barh(yi, red * 100, color=PAPER_EDGE, height=0.68)
            col, w = INK, "bold"
        else:
            ax.barh(yi, red * 100, color=LIGHT_BAR, edgecolor=PAPER_BAR, hatch="//",
                    height=0.68, linewidth=1.2)
            col, w = MUTED, "normal"
        ax.text(red * 100 + 1.2, yi, f"−{red * 100:.0f}%", va="center", fontsize=17,
                color=col, fontweight=w)
        ax.text(-1.5, yi, lab, va="center", ha="right", fontsize=17,
                color=INK if ok else MUTED, fontweight=w)
    top = y[0] + 0.5
    ax.plot([pooled * 100] * 2, [y[3] - 0.45, top], color=PAPER_RED, lw=2, ls="--")
    ax.text(pooled * 100 + 1, top + 0.05, f"4つの平均  −{pooled * 100:.0f}%", color=PAPER_RED,
            fontsize=18, fontweight="bold", va="bottom")
    ax.text(0, y[0] + 1.75, "中断が全時間帯で観測されている組み合わせ", fontsize=17,
            color=INK2, fontweight="bold")
    ax.text(0, y[4] + 0.95, "中断0件の時間帯を含む組み合わせ（割り引いて見る）", fontsize=17,
            color=MUTED)
    ax.set_xlim(0, 112)
    ax.set_ylim(-0.6, y[0] + 2.5)
    ax.axis("off")
    save(fig, "s20b_generalize.png")
    return rows, pooled



def strat_combo(T, s, home, ty, regions, delta):
    """タイプ固定. home から出発し, regions と Δ の範囲で選ぶ. 24到着時刻の (L, 中断0件を選んだか)."""
    out = []
    for h in range(24):
        best = None
        for r in regions:
            for sh in range(delta + 1):
                c = T[(r, ty, period_at(r, h + sh))]
                key = (loss(c["pl"], c["ub"], s, "new"), sh)
                if best is None or key < best[0]:
                    best = (key, c)
        c = best[1]
        out.append((loss(c["p"], c["ub"], s, "new"), c["p"] == 1.0))
    return out


def fig_compare_table(T, s):
    strategies = [("B0", None, 0), ("B1", None, 6), ("B2", REGIONS, 0), ("B3", REGIONS, 6)]
    res = {}
    for ty in TYPES:
        for name, regs, d in strategies:
            v = []
            for home in REGIONS:
                v += strat_combo(T, s, home, ty, regs or [home], d)
            res[(ty, name)] = v
    rows = []
    for ty in TYPES + ["全体"]:
        tys = TYPES if ty == "全体" else [ty]
        L = {n: np.mean([x[0] for t_ in tys for x in res[(t_, n)]]) for n, _, _ in strategies}
        row = [ty if ty != "全体" else "12通りの平均", f"{L['B0']:.2f}"]
        for n in ["B1", "B2", "B3"]:
            row.append(f"{L[n]:.2f}（−{(1 - L[n] / L['B0']) * 100:.0f}%）")
        rows.append(row)
    z = {n: np.mean([x[1] for t_ in TYPES for x in res[(t_, n)]]) for n in ["B1", "B2", "B3"]}
    rows.append(["中断0件の条件を選んだ割合", "−"] + [f"{z[n] * 100:.0f}%" for n in ["B1", "B2", "B3"]])
    draw_table("s21_compare_table.png",
               ["タイプ", "B0 すぐ実行", "B1 時刻を選ぶ", "B2 リージョンを選ぶ", "B3 両方を選ぶ"],
               rows, [4.2, 2.4, 3.2, 3.2, 3.2], hl=(3,), size=(17, 4.6),
               notes="損失時間 L [分]（括弧内は B0 からの削減率）．d = 60分，Δ = 6時間．"
                     "タイプは固定，各タイプ4リージョン × 24到着時刻の平均")
    return rows



def fig_breakdown(T, s):
    combos = [(r, ty) for r in REGIONS for ty in TYPES]
    ok = {c: all(T[(c[0], c[1], p)]["p"] < 1 for p in PERIODS) for c in combos}
    L = {c: (b1_combo(T, s, c[0], c[1], 0), b1_combo(T, s, c[0], c[1], 6)) for c in combos}

    def red(cs):
        return 1 - np.mean([L[c][1] for c in cs]) / np.mean([L[c][0] for c in cs])

    rel = [c for c in combos if ok[c]]
    other = [c for c in combos if not ok[c]]
    rows = [("12通りすべて", red(combos), "all"),
            (f"中断が観測されている {len(rel)}つ", red(rel), "rel"),
            (f"中断0件の時間帯を含む {len(other)}つ", red(other), "other")]
    fig, ax = plt.subplots(figsize=(13, 4.8))
    ys = [2.6, 1.0, 0.0]
    for y, (lab, r, k) in zip(ys, rows):
        if k == "all":
            ax.barh(y, r * 100, color=NEUTRAL, height=0.62)
            col, w = INK2, "bold"
        elif k == "rel":
            ax.barh(y, r * 100, color=PAPER_EDGE, height=0.62)
            col, w = INK, "bold"
        else:
            ax.barh(y, r * 100, color=LIGHT_BAR, edgecolor=PAPER_BAR, hatch="//",
                    height=0.62, linewidth=1.2)
            col, w = MUTED, "normal"
        ax.text(r * 100 + 1.2, y, f"−{r * 100:.0f}%", va="center", fontsize=24,
                color=col, fontweight="bold")
        ax.text(-1.5, y, lab, va="center", ha="right", fontsize=20, color=col, fontweight=w)
    # 内訳の括弧
    ax.plot([-46, -46], [-0.3, 1.3], color=MUTED, lw=1.2, clip_on=False)
    ax.plot([-46, -44.5], [1.3, 1.3], color=MUTED, lw=1.2, clip_on=False)
    ax.plot([-46, -44.5], [-0.3, -0.3], color=MUTED, lw=1.2, clip_on=False)
    ax.text(-47, 0.5, "内訳", ha="right", va="center", fontsize=18, color=MUTED, clip_on=False)
    ax.annotate("← 主結果はこちら", xy=(rows[1][1] * 100 + 15, 1.0), fontsize=20,
                color=PAPER_RED, fontweight="bold", va="center")
    ax.text(rows[2][1] * 100 + 15, 0.0, "← たまたま中断0件の条件を選んだ分が上乗せ",
            fontsize=17, color=MUTED, va="center")
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, 3.2)
    ax.axis("off")
    save(fig, "s20c_breakdown.png")
    return rows



def fig_zero_share(T, s):
    names = [("B2", "リージョンを選ぶ", REGIONS, 0), ("B3", "両方を選ぶ", REGIONS, 6)]
    shares = []
    for n, lab, regs, d in names:
        v = [x[1] for ty in TYPES for home in REGIONS
             for x in strat_combo(T, s, home, ty, regs or [home], d)]
        shares.append(np.mean(v))
    fig, ax = plt.subplots(figsize=(9, 5.2))
    cols = [PAPER_RED, PAPER_RED]
    for i, (sh, c) in enumerate(zip(shares, cols)):
        ax.bar(i, sh * 100, color=c, width=0.55)
        ax.text(i, sh * 100 + 2, f"{sh * 100:.0f}%", ha="center", va="bottom", fontsize=28,
                fontweight="bold", color=INK)
    ax.set_xticks(range(2), [f"{n}\n{lab}" for n, lab, _, _ in names], fontsize=20)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 110)
    ax.set_yticks([])
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.set_title("「中断が一度も観測されていない条件」を選んだ割合", fontsize=20, color=INK2, pad=16)
    save(fig, "s21_zero_share.png")
    return shares


def fig_simple_b1(T, s):
    """信頼できる4つの組み合わせごとの B0〜B3 の損失時間. 最終行が4つの平均 (B1 −26% の出どころ)."""
    combos = [(r, ty) for r in REGIONS for ty in TYPES]
    ok = [c for c in combos if all(T[(c[0], c[1], p)]["p"] < 1 for p in PERIODS)]
    strategies = [("B0", None, 0), ("B1", None, 6), ("B2", REGIONS, 0), ("B3", REGIONS, 6)]
    res = {}
    for r, ty in ok:
        for n, regs, d in strategies:
            res[(r, ty, n)] = strat_combo(T, s, r, ty, regs or [r], d)
    ok.sort(key=lambda c: -np.mean([x[0] for x in res[(c[0], c[1], "B0")]]))

    def cell(L, L0):
        return f"{L:.2f}" if L0 is None else f"{L:.2f}（−{(1 - L / L0) * 100:.0f}%）"
    rows = []
    for r, ty in ok:
        L = {n: np.mean([x[0] for x in res[(r, ty, n)]]) for n, _, _ in strategies}
        rows.append([f"{REGION_JA[r]}  {ty}", cell(L["B0"], None)]
                    + [cell(L[n], L["B0"]) for n in ["B1", "B2", "B3"]])
    L = {n: np.mean([x[0] for r, ty in ok for x in res[(r, ty, n)]]) for n, _, _ in strategies}
    rows.append(["4つの平均", cell(L["B0"], None)] + [cell(L[n], L["B0"]) for n in ["B1", "B2", "B3"]])
    z = {n: np.mean([x[1] for r, ty in ok for x in res[(r, ty, n)]]) for n in ["B1", "B2", "B3"]}
    rows.append(["中断0件の条件を選んだ割合", "−"] + [f"{z[n] * 100:.0f}%" for n in ["B1", "B2", "B3"]])
    draw_table("s20c_simple.png",
               ["組み合わせ", "B0 すぐ実行", "B1 時刻を選ぶ", "B2 リージョンを選ぶ", "B3 両方を選ぶ"],
               rows, [4.4, 2.3, 3.2, 3.4, 3.2], hl=(len(rows) - 2,), size=(18, 5.2), fs=20,
               notes="損失時間 [分]（括弧内は B0 からの削減率），24通りの到着時刻の平均．"
                     "中断が4つの時間帯すべてで観測されている組み合わせ．Δ = 6時間，d = 60分")



def fig_hazard_table(df):
    """経過時間の区間ごとに, 区間の始めに稼働していた台数, 中断件数, 1分あたりの中断率."""
    def seg(lo, hi):
        c = int(((df["int"]) & (df["u"] >= lo) & (df["u"] < hi)).sum())
        risk = int(((~df["int"]) | (df["u"] >= lo)).sum())
        return risk, c, c / risk / (hi - lo) * 100
    bins = [(0, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 60)]
    rows = []
    for lo, hi in bins:
        risk, c, r = seg(lo, hi)
        rows.append([f"{lo}〜{hi}分", f"{risk:,}台", f"{c}件", f"{r:.3f}%"])
    a, b = seg(0, 30), seg(30, 60)
    rows.append(["前半 0〜30分", f"{a[0]:,}台", f"{a[1]}件", f"{a[2]:.3f}%"])
    rows.append(["後半 30〜60分", f"{b[0]:,}台", f"{b[1]}件", f"{b[2]:.3f}%"])
    draw_table("s13_hazard_table.png",
               ["起動からの経過時間", "区間の始めに稼働", "中断した数", "1分あたりの中断率"],
               rows, [3.6, 3.2, 2.6, 3.4], hl=(6, 7), size=(14, 5.6), fs=20,
               notes="起動に成功した全4,064台（15日間，4リージョン × 3タイプ）．"
                     "中断率 = 中断した数 ÷ 区間の始めに稼働していた台数 ÷ 区間の長さ")
    return rows



def fig_future():
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    fig, ax = plt.subplots(figsize=(16, 8.2))
    ax.set_xlim(-0.5, 160.8)
    ax.set_ylim(0, 82)
    ax.axis("off")

    def box(x, y, w, h, fc, ec, lw=1.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=2.2",
                                    fc=fc, ec=ec, lw=lw))

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=26,
                                     color=PAPER_EDGE, lw=2.2))

    # ── ① データを増やす ──
    ax.text(0, 79, "① データを増やす", fontsize=24, fontweight="bold", color=INK, va="top")
    box(0, 44, 46, 26, HEAD, GRID)
    ax.text(23, 66.5, "いま", ha="center", va="top", fontsize=17, color=INK2, fontweight="bold")
    ax.text(23, 61.5, "信頼できる組み合わせは\n12通り中 4つだけ", ha="center", va="top",
            fontsize=18, color=INK, linespacing=1.5)
    ax.text(23, 47.3, "中断0件の条件は評価できない", ha="center", va="center",
            fontsize=15, color=MUTED)
    arrow(47.5, 57, 54.5, 57)
    box(56, 44, 22, 26, "#FFFFFF", PAPER_EDGE, 2)
    ax.text(67, 66.5, "測定を増やす", ha="center", va="top", fontsize=17, color=PAPER_EDGE,
            fontweight="bold")
    ax.text(67, 60, "期間を延ばす\n試行を増やす", ha="center", va="top", fontsize=17,
            color=INK, linespacing=1.6)
    ax.text(0, 40, "→ 中断がまれな条件も評価でき，\n    B2・B3（リージョンを選ぶ）の効果を確かめられる",
            fontsize=17, color=INK2, va="top", linespacing=1.5)

    # ── ② ツール化 ──
    ax.text(84, 79, "② 実行条件を自動で決めるツールにする", fontsize=22, fontweight="bold",
            color=INK, va="top")
    box(84, 4, 76, 66, "#FFFFFF", GRID)
    ax.text(88, 66.5, "利用者が入れる条件", fontsize=17, color=INK2, fontweight="bold",
            va="top")
    params = [("処理時間", "60分"), ("待てる時間（許容遅延）", "6時間"),
              ("リージョンをまたげるか", "可 / 不可"), ("インスタンスタイプ", "固定 / 候補から選ぶ")]
    for i, (k, v) in enumerate(params):
        y = 58.5 - i * 7.2
        box(88, y - 2.9, 68, 5.8, HEAD, HEAD, 0)
        ax.text(91, y, k, fontsize=17, color=INK, va="center")
        ax.text(153, y, v, fontsize=17, color=PAPER_EDGE, va="center", ha="right",
                fontweight="bold")
    arrow(140, 30.5, 140, 24.5)
    ax.text(137.5, 27.5, "損失時間が最小の条件を選ぶ", ha="right", fontsize=15,
            color=MUTED, va="center")
    box(88, 8, 68, 15, PAPER_EDGE, PAPER_EDGE)
    ax.text(122, 19.3, "ツールが返す実行条件", ha="center", va="center", fontsize=17,
            color="#DCE5EE")
    ax.text(122, 12.6, "いつ ・ どこで ・ どのタイプで", ha="center", va="center", fontsize=22,
            color="white", fontweight="bold")

    # ① の下: パラメータと戦略の対応
    ax.text(0, 26.5, "入れる条件によって，評価した戦略に対応する", fontsize=17, color=INK2,
            fontweight="bold", va="top")
    rows = [("リージョンをまたげない", "B1（時刻を選ぶ）"),
            ("リージョンをまたげる・待てない", "B2（リージョンを選ぶ）"),
            ("リージョンをまたげる・待てる", "B3（両方を選ぶ）")]
    for i, (k, v) in enumerate(rows):
        y = 18.5 - i * 6.5
        ax.text(2, y, k, fontsize=16, color=INK, va="center")
        ax.text(47.5, y, "→", fontsize=16, color=MUTED, va="center", ha="center")
        ax.text(50.5, y, v, fontsize=16, color=PAPER_EDGE, va="center", fontweight="bold")
    save(fig, "s25_future.png")



def _box(ax, x, y, w, h, fc, ec, lw=1.5):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=2.2",
                                fc=fc, ec=ec, lw=lw))


def _arrow(ax, x1, y1, x2, y2):
    from matplotlib.patches import FancyArrowPatch
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=30,
                                 color=PAPER_EDGE, lw=2.5))


def fig_future_data():
    fig, ax = plt.subplots(figsize=(16, 5.2))
    ax.set_xlim(-0.5, 160.5)
    ax.set_ylim(0, 52)
    ax.axis("off")
    cols = [("いま", HEAD, GRID, INK2,
             "信頼できる組み合わせは\n12通り中 4つだけ",
             "中断0件の条件は\n評価できない"),
            ("やること", "#FFFFFF", PAPER_EDGE, PAPER_EDGE,
             "測定期間を延ばす\n試行回数を増やす",
             "いまは15日間・\n条件あたり最大90件"),
            ("得られること", PAPER_EDGE, PAPER_EDGE, "#DCE5EE",
             "中断がまれな条件も\n評価できる",
             "B2・B3（リージョンを選ぶ）\nの効果を確かめられる")]
    w, gap = 46, 11
    for i, (head, fc, ec, hc, body, note) in enumerate(cols):
        x = i * (w + gap)
        dark = fc == PAPER_EDGE
        _box(ax, x, 2, w, 48, fc, ec, 2 if ec == PAPER_EDGE else 1.5)
        ax.text(x + w / 2, 45, head, ha="center", va="top", fontsize=21, color=hc,
                fontweight="bold")
        ax.text(x + w / 2, 29.5, body, ha="center", va="center", fontsize=22,
                color="white" if dark else INK, fontweight="bold", linespacing=1.6)
        ax.text(x + w / 2, 11, note, ha="center", va="center", fontsize=16,
                color="#DCE5EE" if dark else MUTED, linespacing=1.5)
        if i < 2:
            _arrow(ax, x + w + 1.5, 26, x + w + gap - 1.5, 26)
    save(fig, "s25a_future_data.png")


def fig_future_app():
    fig, ax = plt.subplots(figsize=(16, 7.6))
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 76)
    ax.axis("off")
    # 入力: パラメータ
    ax.text(0, 74, "利用者が入れる条件", fontsize=20, color=INK2, fontweight="bold", va="top")
    params = [("処理時間", "60分"), ("待てる時間（許容遅延）", "6時間"),
              ("リージョンをまたげるか", "可 / 不可"), ("インスタンスタイプ", "固定 / 候補から選ぶ")]
    for i, (k, v) in enumerate(params):
        y = 63 - i * 9
        _box(ax, 0, y - 3.6, 72, 7.2, HEAD, HEAD, 0)
        ax.text(3, y, k, fontsize=19, color=INK, va="center")
        ax.text(69, y, v, fontsize=19, color=PAPER_EDGE, va="center", ha="right", fontweight="bold")
    _arrow(ax, 74, 49.5, 84, 49.5)
    ax.text(79, 53.5, "損失時間が\n最小の条件", ha="center", va="bottom", fontsize=14, color=MUTED)
    # 出力
    _box(ax, 86, 36, 72, 27, PAPER_EDGE, PAPER_EDGE)
    ax.text(122, 55, "ツールが返す実行条件", ha="center", va="center", fontsize=19,
            color="#DCE5EE")
    ax.text(122, 45, "いつ ・ どこで ・ どのタイプで", ha="center", va="center", fontsize=25,
            color="white", fontweight="bold")
    # 設定と戦略の対応
    ax.text(0, 25, "入れる条件の違い ＝ 今回評価した戦略の違い", fontsize=20, color=INK2,
            fontweight="bold", va="top")
    rows = [("リージョンをまたげない", "B1 時刻を選ぶ", "今回の主結果（−26%）"),
            ("リージョンをまたげる・待てない", "B2 リージョンを選ぶ", "データを増やして確かめる"),
            ("リージョンをまたげる・待てる", "B3 両方を選ぶ", "データを増やして確かめる")]
    for i, (k, v, n) in enumerate(rows):
        y = 16 - i * 6.5
        ax.text(2, y, k, fontsize=18, color=INK, va="center")
        ax.text(58, y, "→", fontsize=18, color=MUTED, va="center", ha="center")
        ax.text(62, y, v, fontsize=18, color=PAPER_EDGE, va="center", fontweight="bold")
        ax.text(105, y, n, fontsize=16, color=PAPER_RED if i == 0 else MUTED, va="center",
                fontweight="bold" if i == 0 else "normal")
    save(fig, "s25b_future_app.png")


if __name__ == "__main__":
    df = add_period(load())
    T, s = tables(df)
    fig_delta(T, s)
    fig_strategies(T, s)
    fig_table4(T, s)
    fig_strategies_table()
    fig_table5(T, s)
    fig_zero_prob()
    fig_choices(T, s)
    fig_months(df)
    fig_cross(df)
    fig_generalize(T, s)
    fig_compare_table(T, s)
    fig_breakdown(T, s)
    fig_zero_share(T, s)
    fig_simple_b1(T, s)
    fig_hazard_table(df)
    fig_future()
    fig_future_data()
    fig_future_app()


# ───────── アイコン (matplotlib で描く簡単な線画) ─────────
def _icon(ax, kind, cx, cy, r, color=PAPER_EDGE, bg=None, lw=2.6):
    from matplotlib.patches import Circle, Ellipse, Arc, Polygon, FancyBboxPatch
    if bg is not None:
        ax.add_patch(Circle((cx, cy), r * 1.45, fc=bg, ec="none", zorder=3))
    z = 4
    kw = dict(fill=False, ec=color, lw=lw, zorder=z)
    if kind == "clock":
        ax.add_patch(Circle((cx, cy), r, **kw))
        ax.plot([cx, cx], [cy, cy + 0.62 * r], color=color, lw=lw, zorder=z, solid_capstyle="round")
        ax.plot([cx, cx + 0.45 * r], [cy, cy], color=color, lw=lw, zorder=z, solid_capstyle="round")
    elif kind == "hourglass":
        pts = [(-.62, .95), (.62, .95), (.1, 0), (.62, -.95), (-.62, -.95), (-.1, 0)]
        ax.add_patch(Polygon([(cx + a * r, cy + b * r) for a, b in pts], closed=True, **kw))
        ax.add_patch(Polygon([(cx - .38 * r, cy - .9 * r), (cx + .38 * r, cy - .9 * r), (cx, cy - .45 * r)],
                             closed=True, fc=color, ec="none", zorder=z))
    elif kind == "globe":
        ax.add_patch(Circle((cx, cy), r, **kw))
        ax.add_patch(Ellipse((cx, cy), r * 0.95, 2 * r, **kw))
        ax.plot([cx - r, cx + r], [cy, cy], color=color, lw=lw * .8, zorder=z)
        for s in (1, -1):
            ax.plot([cx - .85 * r, cx + .85 * r], [cy + s * .5 * r] * 2, color=color, lw=lw * .8, zorder=z)
    elif kind == "server":
        for dy in (.48, -.48):
            ax.add_patch(FancyBboxPatch((cx - .9 * r, cy + dy * r - .36 * r), 1.8 * r, .72 * r,
                                        boxstyle=f"round,pad=0,rounding_size={.15 * r}", **kw))
            ax.add_patch(Circle((cx - .55 * r, cy + dy * r), .1 * r, fc=color, ec="none", zorder=z))
            ax.plot([cx - .1 * r, cx + .6 * r], [cy + dy * r] * 2, color=color, lw=lw * .8, zorder=z)
    elif kind == "db":
        top, bot, w = cy + .7 * r, cy - .7 * r, 1.6 * r
        ax.add_patch(Ellipse((cx, top), w, .55 * r, **kw))
        for y in (cy, bot):
            ax.add_patch(Arc((cx, y), w, .55 * r, theta1=180, theta2=360, ec=color, lw=lw, zorder=z))
        for s in (1, -1):
            ax.plot([cx + s * w / 2] * 2, [top, bot], color=color, lw=lw, zorder=z)
    elif kind == "calendar":
        ax.add_patch(FancyBboxPatch((cx - .85 * r, cy - .8 * r), 1.7 * r, 1.55 * r,
                                    boxstyle=f"round,pad=0,rounding_size={.15 * r}", **kw))
        ax.plot([cx - .85 * r, cx + .85 * r], [cy + .35 * r] * 2, color=color, lw=lw, zorder=z)
        for s in (-.42, .42):
            ax.plot([cx + s * r] * 2, [cy + .6 * r, cy + .98 * r], color=color, lw=lw, zorder=z,
                    solid_capstyle="round")
        for i in range(3):
            for j in range(2):
                ax.add_patch(Circle((cx + (i - 1) * .5 * r, cy - .05 * r - j * .42 * r), .09 * r,
                                    fc=color, ec="none", zorder=z))
    elif kind == "search":
        ax.add_patch(Circle((cx - .18 * r, cy + .18 * r), .58 * r, **kw))
        ax.plot([cx + .24 * r, cx + .8 * r], [cy - .24 * r, cy - .8 * r], color=color, lw=lw * 1.5,
                zorder=z, solid_capstyle="round")
    elif kind == "gear":
        n, pts = 8, []
        for k in range(n * 4):
            a = 2 * np.pi * k / (n * 4) + np.pi / (n * 4)
            rr = r if k % 4 in (1, 2) else .74 * r
            pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
        ax.add_patch(Polygon(pts, closed=True, fc=color, ec=color, lw=1, zorder=z))
        ax.add_patch(Circle((cx, cy), .3 * r, fc=bg or "white", ec="none", zorder=z + 1))
    elif kind == "pin":
        ax.add_patch(Circle((cx, cy + .25 * r), .58 * r, fc=color, ec="none", zorder=z))
        ax.add_patch(Polygon([(cx - .5 * r, cy + .02 * r), (cx + .5 * r, cy + .02 * r), (cx, cy - r)],
                             closed=True, fc=color, ec="none", zorder=z))
        ax.add_patch(Circle((cx, cy + .25 * r), .22 * r, fc=bg or "white", ec="none", zorder=z + 1))


def fig_future_icons():
    fig = plt.figure(figsize=(16.13, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.5, 160.8)
    ax.set_ylim(0, 90)
    ax.set_aspect("equal")
    ax.axis("off")

    # ── ① データを増やす ──
    _icon(ax, "db", 5, 83, 2.6, bg=LIGHT_BAR)
    ax.text(11.5, 83, "データを増やす", fontsize=26, fontweight="bold", color=INK, va="center")
    steps = [("db", "いま", "信頼できる組み合わせは 12通り中 4つだけ", "中断0件の条件は評価できない", HEAD, GRID, INK),
             ("calendar", "やること", "測定期間を延ばす・試行回数を増やす", "いまは 15日間・条件あたり最大90件", "white", PAPER_EDGE, INK),
             ("search", "得られること", "中断がまれな条件も評価できる", "B2・B3（リージョンを選ぶ）の効果を確かめられる", PAPER_EDGE, PAPER_EDGE, "white")]
    for i, (ic, head, main, sub, fc, ec, tc) in enumerate(steps):
        y0 = 54 - i * 25.5  # box bottom
        _box(ax, 0, y0, 76, 19, fc, ec, 2 if i else 1.5)
        dark = i == 2
        _icon(ax, ic, 9, y0 + 9.5, 3.3, color="white" if dark else PAPER_EDGE,
              bg="#4A6785" if dark else LIGHT_BAR, lw=3)
        ax.text(18, y0 + 15.2, head, fontsize=16, fontweight="bold",
                color="#DCE5EE" if dark else INK2, va="center")
        ax.text(18, y0 + 9.3, main, fontsize=20, fontweight="bold" if dark else "normal",
                color=tc, va="center")
        ax.text(18, y0 + 3.6, sub, fontsize=15, color="#DCE5EE" if dark else MUTED, va="center")
        if i < 2:
            _arrow(ax, 38, y0 - 0.8, 38, y0 - 5.6)

    # ── ② ツールにする ──
    _icon(ax, "gear", 89, 83, 2.6, bg=LIGHT_BAR)
    ax.text(95.5, 83, "実行条件を自動で決めるツールにする", fontsize=26, fontweight="bold", color=INK,
            va="center")
    _box(ax, 84, 36, 76, 37, "white", GRID)
    ax.text(88, 69.5, "利用者が入れる条件", fontsize=17, color=INK2, fontweight="bold", va="center")
    params = [("clock", "処理時間", "60分"), ("hourglass", "待てる時間（許容遅延）", "6時間"),
              ("globe", "リージョンをまたげるか", "可 / 不可"), ("server", "インスタンスタイプ", "固定 / 候補から選ぶ")]
    for i, (ic, k, v) in enumerate(params):
        y = 62 - i * 7.2
        _box(ax, 88, y - 3, 68, 6, HEAD, HEAD, 0)
        _icon(ax, ic, 92.3, y, 1.75, lw=2.2)
        ax.text(96.5, y, k, fontsize=17, color=INK, va="center")
        ax.text(153, y, v, fontsize=17, color=PAPER_EDGE, va="center", ha="right", fontweight="bold")

    # 中央: ツール
    _arrow(ax, 122, 35, 122, 28.5)
    _icon(ax, "gear", 122, 24.2, 2.6, bg=LIGHT_BAR)
    ax.text(127.5, 24.2, "損失時間が最小の条件を選ぶ", fontsize=16, color=INK2, va="center")
    _arrow(ax, 122, 19.6, 122, 15.6)

    # 出力
    _box(ax, 84, 0.5, 76, 14.5, PAPER_EDGE, PAPER_EDGE)
    for x, ic, word in [(99, "clock", "いつ"), (122, "pin", "どこで"), (145, "server", "どのタイプで")]:
        _icon(ax, ic, x, 10.6, 2.1, color="white", bg=None, lw=2.6) if ic != "pin" else \
            _icon(ax, ic, x, 10.6, 2.1, color="white", bg=PAPER_EDGE)
        ax.text(x, 4.3, word, ha="center", va="center", fontsize=20, color="white", fontweight="bold")
    save(fig, "s25_future_icons.png")


def fig_summary():
    fig = plt.figure(figsize=(16.13, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.5, 160.8)
    ax.set_ylim(0, 90)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.text(80, 82, "待てるなら，開始時刻を選ぶだけで損失時間を減らせる", ha="center", va="center",
            fontsize=28, fontweight="bold", color=INK)

    W, B, H = 49, 4, 66
    xs = [0, 55.5, 111]
    heads = [("calendar", "やったこと"), ("clock", "わかったこと"), ("gear", "今後")]
    for k, (x, (ic, head)) in enumerate(zip(xs, heads)):
        dark = k == 1
        _box(ax, x, B, W, H, PAPER_EDGE if dark else ("white" if k == 2 else HEAD),
             PAPER_EDGE if k else GRID, 2 if k else 1.5)
        _icon(ax, ic, x + 8, B + H - 8, 2.8, color="white" if dark else PAPER_EDGE,
              bg="#4A6785" if dark else LIGHT_BAR, lw=3)
        ax.text(x + 15, B + H - 8, head, fontsize=22, fontweight="bold",
                color="white" if dark else INK, va="center")

    # ① やったこと
    x = xs[0] + 4
    ax.text(x, 52, "15日間・4リージョン・3タイプで\nスポットインスタンスを実測", fontsize=18,
            color=INK, va="top", linespacing=1.6)
    ax.text(x, 36, "実測データだけから", fontsize=18, color=INK, va="top")
    ax.text(x, 30.5, "実行条件決定モデルを構築", fontsize=19, color=PAPER_EDGE,
            fontweight="bold", va="top")
    ax.text(x, 18, "完了確率 p と損失時間 L で\n「いつ・どこで・どのタイプで」\nを決める", fontsize=15,
            color=MUTED, va="top", linespacing=1.6)

    # ② わかったこと
    x = xs[1] + W / 2
    ax.text(x, 46, "−26%", ha="center", va="center", fontsize=60, fontweight="bold", color="white")
    ax.text(x, 34.5, "開始時刻を選ぶだけで（B1）\n損失時間が減る", ha="center", va="center",
            fontsize=18, color="white", fontweight="bold", linespacing=1.5)
    ax.text(x, 25, "信頼できる4つの組み合わせの平均\n許容遅延 6時間", ha="center", va="center",
            fontsize=14, color="#DCE5EE", linespacing=1.5)
    ax.plot([xs[1] + 5, xs[1] + W - 5], [18.5, 18.5], color="#5C7895", lw=1.2)
    ax.text(x, 12, "理由：長く動かしても\n中断されやすくならない", ha="center", va="center",
            fontsize=15, color="#DCE5EE", linespacing=1.5)

    # ③ 今後
    x = xs[2] + 4
    items = [("db", "データを増やす", "B2・B3（リージョンを選ぶ）\nの効果も確かめる", 49),
             ("gear", "実行条件を自動で\n決めるツールにする", "待てる時間などを入れると\n最適な条件を返す", 25)]
    for ic, main, sub, y in items:
        _icon(ax, ic, x + 3, y, 2.0, lw=2.4)
        ax.text(x + 8, y, main, fontsize=18, fontweight="bold", color=PAPER_EDGE, va="center",
                linespacing=1.4)
        ax.text(x + 8, y - 9.5, sub, fontsize=14, color=MUTED, va="center", linespacing=1.5)
    save(fig, "s26_summary.png")


def fig_summary_flow():
    """まとめ: 背景 → 課題 → 目的 → 観測 → モデル → 評価 → 今後 を1枚で."""
    fig = plt.figure(figsize=(16.13, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.5, 160.8)
    ax.set_ylim(0, 90)
    ax.set_aspect("equal")
    ax.axis("off")

    rows = [
        ("背景", "server", "スポットインスタンスは安いが，中断で再実行コストが増える",
         "中断されると最初からやり直しになる"),
        ("課題", "search", "既存の指標 SPS では，起動後いつまで残るか分からない",
         "SPS は「起動のしやすさ」の指標．同じ SPS でも中断率は時間帯で異なる"),
        ("目的", "pin", "タスクが完了まで生き残る実行条件を決める",
         "いつ・どこで・どのタイプで動かすかを，実測データだけから"),
        ("観測", "calendar", "15日間・4リージョン・3タイプで中断を測定",
         "完了確率は条件で変わる／長く動かしても中断されやすくはならない"),
        ("モデル", "gear", r"損失時間  $L = (1/p - 1)(\bar{u} + s)$  が最小の条件を選ぶ",
         r"$p$：完了確率，$\bar{u}$：中断までの平均稼働時間，$s$：起動にかかる時間"),
        ("評価", "clock", "開始時刻を選ぶだけで，損失時間が 26% 減る（B1）",
         "信頼できる4つの組み合わせの平均・許容遅延6時間"),
        ("今後", "db", "データを増やす／実行条件を自動で決めるツールにする",
         "B2・B3（リージョンを選ぶ）の効果も確かめる"),
    ]
    top, step, h = 88.5, 12.6, 11.2
    for i, (lab, ic, main, sub) in enumerate(rows):
        y0 = top - (i + 1) * step + (step - h)
        cy = y0 + h / 2
        hl = lab == "評価"
        _box(ax, 0, y0, 160, h, PAPER_EDGE if hl else (HEAD if i % 2 == 0 else "white"),
             PAPER_EDGE if hl else (HEAD if i % 2 == 0 else GRID), 1.2)
        ax.text(9, cy, lab, ha="center", va="center", fontsize=21, fontweight="bold",
                color="white" if hl else PAPER_EDGE)
        ax.plot([18, 18], [y0 + 2, y0 + h - 2], color="#5C7895" if hl else GRID, lw=1.5)
        _icon(ax, ic, 25, cy, 2.3, color="white" if hl else PAPER_EDGE,
              bg="#4A6785" if hl else LIGHT_BAR, lw=2.4)
        ax.text(32.5, cy + 2.2, main, fontsize=19, fontweight="bold", va="center",
                color="white" if hl else INK)
        ax.text(32.5, cy - 2.7, sub, fontsize=14.5, va="center",
                color="#DCE5EE" if hl else MUTED)
    save(fig, "s26_summary_flow.png")


def fig_unreliable(T, s):
    """B2・B3 が信頼できない理由: 中断0件の条件を選ぶ割合 (左) と, 0件 ≠ 中断しない (右)."""
    combos = [(r, ty) for r in REGIONS for ty in TYPES]
    ok = [c for c in combos if all(T[(c[0], c[1], p)]["p"] < 1 for p in PERIODS)]
    strategies = [("B1", "時刻を選ぶ", None, 6), ("B2", "リージョンを選ぶ", REGIONS, 0),
                  ("B3", "両方を選ぶ", REGIONS, 6)]
    shares = []
    for n, _, regs, d in strategies:
        v = [x[1] for r, ty in ok for x in strat_combo(T, s, r, ty, regs or [r], d)]
        shares.append(np.mean(v) * 100)
    print("zero-condition share (4 reliable combos):", np.round(shares, 1))

    fig = plt.figure(figsize=(16, 7))
    # 左: 棒グラフ
    ax = fig.add_axes([0.04, 0.16, 0.42, 0.66])
    cols = [PAPER_BAR, PAPER_RED, PAPER_RED]
    for i, (sh, c) in enumerate(zip(shares, cols)):
        ax.bar(i, sh, color=c, width=0.58)
        ax.text(i, sh + 3, f"{sh:.0f}%", ha="center", va="bottom", fontsize=30,
                fontweight="bold", color=INK)
    ax.set_xticks(range(3), [f"{n}\n{lab}" for n, lab, _, _ in strategies], fontsize=19, color=INK)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(0, 112)
    ax.set_yticks([])
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(length=0)
    fig.text(0.25, 0.93, "中断0件の条件を選んだ割合", ha="center", fontsize=22,
             fontweight="bold", color=INK)

    # 右: なぜ問題か
    tx = fig.add_axes([0.52, 0.04, 0.46, 0.9])
    tx.set_xlim(0, 100)
    tx.set_ylim(0, 100)
    tx.axis("off")
    _box(tx, 0, 0, 100, 94, HEAD, HEAD, 0)
    lo_p, _ = wilson(90, 90)
    up = (1 - lo_p) * 100   # 90回中0件のときの中断率の95%信頼区間の上限
    tx.text(5, 88, "中断0件 ≠ 中断しない", fontsize=26, fontweight="bold", color=INK, va="center")
    tx.text(5, 79, "90回中0件のときの，中断率の95%信頼区間", fontsize=18, color=INK2, va="center")
    # 区間の図 (0〜6%)
    x0, x1, vmax, yb = 8, 92, 6.0, 58
    xv = lambda v: x0 + (x1 - x0) * v / vmax
    tx.plot([x0, x1], [yb, yb], color=MUTED, lw=1.5)
    for v in range(0, 7, 2):
        tx.plot([xv(v)] * 2, [yb - 1.2, yb + 1.2], color=MUTED, lw=1.5)
        tx.text(xv(v), yb - 4.5, f"{v}%", ha="center", va="center", fontsize=14, color=MUTED)
    tx.plot([xv(0), xv(up)], [yb + 4.5] * 2, color=PAPER_RED, lw=9, solid_capstyle="butt")
    tx.plot(xv(0), yb + 4.5, "o", ms=16, color=PAPER_EDGE, zorder=5, clip_on=False)
    tx.text(xv(0) + 1, yb + 9.5, "点推定 0%", fontsize=15, color=PAPER_EDGE, va="center",
            fontweight="bold")
    tx.text(xv(up), yb + 9.5, f"上限 {up:.1f}%", fontsize=15, color=PAPER_RED, va="center",
            ha="center", fontweight="bold")
    tx.text(5, 44, f"→ 中断率は「0%」ではなく「0〜{up:.1f}% のどこか」", fontsize=18, color=INK,
            va="center")
    tx.plot([5, 95], [37, 37], color=GRID, lw=1.5)
    tx.text(5, 29, "評価では点推定（p ＝ 1，L ＝ 0）で計算される", fontsize=18, color=INK, va="center")
    tx.text(5, 21.5, "→ B2・B3 の削減効果は過大に見える", fontsize=18, color=PAPER_RED,
            fontweight="bold", va="center")
    tx.text(5, 11, "B1 は中断が観測された時間帯の中から選ぶ", fontsize=18, color=INK, va="center")
    tx.text(5, 4.5, "→ 効果を信頼できる", fontsize=18, color=PAPER_EDGE, fontweight="bold",
            va="center")
    save(fig, "s21_unreliable.png")


def fig_ci_table(T, s):
    """B0〜B3 の損失時間を, 選んだ条件の完了確率を Wilson 95% 区間の上限・下限に置き換えて計算した範囲.
    B2・B3 は点推定が小さいが, 区間の上限は点推定の数倍〜数十倍になる (= 値が統計的に定まらない)."""
    combos = [(r, ty) for r in REGIONS for ty in TYPES]
    ok = [c for c in combos if all(T[(c[0], c[1], p)]["p"] < 1 for p in PERIODS)]

    def picks(home, ty, regs, d):
        out = []
        for h in range(24):
            best = None
            for r in regs:
                for sh in range(d + 1):
                    c = T[(r, ty, period_at(r, h + sh))]
                    key = (loss(c["pl"], c["ub"], s, "new"), sh)
                    if best is None or key < best[0]:
                        best = (key, c)
            out.append(best[1])
        return out

    strategies = [("B0 すぐ実行", None, 0), ("B1 時刻を選ぶ", None, 6),
                  ("B2 リージョンを選ぶ", REGIONS, 0), ("B3 両方を選ぶ", REGIONS, 6)]
    rows = []
    for name, regs, d in strategies:
        cs = [c for r, ty in ok for c in picks(r, ty, regs or [r], d)]
        Lp, Llo, Lhi, z = [], [], [], []
        for c in cs:
            k = round(c["p"] * c["n"])
            lo, hi = wilson(k, c["n"])
            Lp.append(loss(c["p"], c["ub"], s, "new"))
            Llo.append(loss(hi, c["ub"], s, "new"))
            Lhi.append(loss(lo, c["ub"], s, "new"))
            z.append(c["p"] == 1.0)
        lp, llo, lhi = np.mean(Lp), np.mean(Llo), np.mean(Lhi)
        rows.append([name, f"{lp:.2f}分", f"{llo:.2f} 〜 {lhi:.2f}分", f"{lhi / lp:.1f}倍",
                     f"{np.mean(z) * 100:.0f}%"])
        print(rows[-1])
    draw_table("s21_ci_table.png",
               ["戦略", "損失時間\n（点推定）", "95%信頼区間で\n見た範囲", "上限は点推定の",
                "中断0件の条件を\n選んだ割合"],
               rows, [3.8, 2.6, 3.6, 2.8, 3.0], hl=(2, 3), size=(16, 4.6), fs=20,
               notes="信頼できる4つの組み合わせ，24通りの到着時刻の平均．Δ = 6時間，d = 60分．\n"
                     "範囲は，選んだ条件の完了確率を Wilson 95% 信頼区間の上限・下限に置き換えて求めた損失時間")
    return rows


def sim_reduction(T, s, M=20000, seed=1):
    """各条件の完了確率の不確かさ (Jeffreys 事前分布の Beta 事後分布) を損失時間・削減率に伝播させる.
    条件の選び方は測定データで固定し, 選んだ条件の p だけを M 回引き直して評価する."""
    combos = [(r, ty) for r in REGIONS for ty in TYPES]
    ok = [c for c in combos if all(T[(c[0], c[1], p)]["p"] < 1 for p in PERIODS)]
    keys = list(T.keys())
    idx = {k: i for i, k in enumerate(keys)}

    def picks(home, ty, regs, d):
        out = []
        for h in range(24):
            best = None
            for r in regs:
                for sh in range(d + 1):
                    kk = (r, ty, period_at(r, h + sh))
                    key = (loss(T[kk]["pl"], T[kk]["ub"], s, "new"), sh)
                    if best is None or key < best[0]:
                        best = (key, kk)
            out.append(best[1])
        return out

    st = [("B0", None, 0), ("B1", None, 6), ("B2", REGIONS, 0), ("B3", REGIONS, 6)]
    sel = {n: [k for r, ty in ok for k in picks(r, ty, regs or [r], d)] for n, regs, d in st}
    k = np.array([round(T[c]["p"] * T[c]["n"]) for c in keys])
    n = np.array([T[c]["n"] for c in keys])
    ub = np.array([T[c]["ub"] for c in keys])
    P = np.random.default_rng(seed).beta(k + 0.5, n - k + 0.5, size=(M, len(keys)))
    Lall = (1 / P - 1) * (ub + s)
    Ls = {nm: Lall[:, [idx[c] for c in sel[nm]]].mean(1) for nm in sel}
    pt = {nm: np.mean([loss(T[c]["p"], T[c]["ub"], s, "new") for c in sel[nm]]) for nm in sel}
    out = {}
    for nm in ["B1", "B2", "B3"]:
        red = (1 - Ls[nm] / Ls["B0"]) * 100
        out[nm] = dict(pt=(1 - pt[nm] / pt["B0"]) * 100, lo=np.percentile(red, 2.5),
                       med=np.percentile(red, 50), hi=np.percentile(red, 97.5))
    return out


def fig_ci_forest(T, s):
    res = sim_reduction(T, s)
    for k, v in res.items():
        print(k, {a: round(b, 1) for a, b in v.items()})
    labels = {"B1": "B1 時刻を選ぶ", "B2": "B2 リージョンを選ぶ", "B3": "B3 両方を選ぶ"}
    fig, ax = plt.subplots(figsize=(14, 5.2))
    names = ["B1", "B2", "B3"]
    for i, nm in enumerate(names):
        y = len(names) - 1 - i
        v = res[nm]
        c = PAPER_BAR if nm == "B1" else PAPER_RED
        ax.plot([v["lo"], v["hi"]], [y, y], color=c, lw=10, solid_capstyle="round", alpha=0.45)
        ax.plot(v["med"], y, "o", ms=16, color=c, zorder=4)
        ax.plot(v["pt"], y, "D", ms=15, mfc="white", mec=INK, mew=2.5, zorder=5)
        ax.text(v["lo"] - 2, y, f"{v['lo']:.0f}%", ha="right", va="center", fontsize=16, color=INK2)
        ax.text(max(v["hi"], v["pt"]) + 3, y, f"{v['hi']:.0f}%", ha="left", va="center",
                fontsize=16, color=INK2)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([labels[n] for n in reversed(names)], fontsize=19)
    ax.set_xlim(0, 112)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f"{x}%" for x in range(0, 101, 20)], fontsize=15)
    ax.set_ylim(-0.7, len(names) - 0.3)
    ax.set_xlabel("B0（すぐ実行）からの損失時間の削減率", fontsize=17, color=INK2)
    ax.grid(axis="x", color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK)
    # 凡例
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=MUTED, lw=10, alpha=0.45, label="95%区間"),
         Line2D([], [], marker="o", ls="", ms=13, color=MUTED, label="中央値"),
         Line2D([], [], marker="D", ls="", ms=12, mfc="white", mec=INK, mew=2, label="点推定（表の値）")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False,
              fontsize=15)
    save(fig, "s21_ci_forest.png")
    return res


def fig_appendix_optimistic(T, s):
    """付録: 中断0件の条件の点推定が楽観的になる理由.
    中断が起きた条件は点推定が範囲の内側, 0件の条件は点推定が範囲の端 (良い側) に張り付く."""
    from matplotlib.patches import Circle
    ex = [("中断が起きた条件", ("us-east-1", "c6a.large", "Night"), "N.Virginia  c6a.large  Night"),
          ("中断0件の条件", ("ap-northeast-1", "c6a.large", "Night"), "Tokyo  c6a.large  Night")]
    fig = plt.figure(figsize=(16.13, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.5, 160.8)
    ax.set_ylim(0, 90)
    ax.set_aspect("equal")
    ax.axis("off")

    LMAX, X0, X1 = 4.0, 60, 152
    xv = lambda v: X0 + (X1 - X0) * v / LMAX
    for row, (head, key, name) in enumerate(ex):
        c = T[key]
        k = round(c["p"] * c["n"])
        lo, hi = wilson(k, c["n"])
        Lpt, Llo, Lhi = (loss(c["p"], c["ub"], s, "new"), loss(hi, c["ub"], s, "new"),
                         loss(lo, c["ub"], s, "new"))
        print(name, k, c["n"], round(Lpt, 2), round(Llo, 2), round(Lhi, 2))
        top = 86 - row * 37
        zero = k == c["n"]
        _box(ax, 0, top - 33, 160, 33, HEAD if zero else "white", HEAD if zero else GRID, 1.2)
        ax.text(3, top - 4.5, head, fontsize=21, fontweight="bold",
                color=PAPER_RED if zero else PAPER_EDGE, va="center")
        ax.text(3, top - 9.5, name, fontsize=14, color=MUTED, va="center")
        # 90回の試行 (赤 = 中断)
        nint = c["n"] - k
        for i in range(c["n"]):
            cx, cy = 4.5 + (i % 15) * 2.55, top - 14.5 - (i // 15) * 2.55
            ax.add_patch(Circle((cx, cy), 0.95, color=PAPER_RED if i < nint else PAPER_BAR, lw=0))
        ax.text(3, top - 30.5, f"{c['n']}回中 {nint}回 中断", fontsize=17, color=INK, va="center",
                fontweight="bold")
        # 損失時間の数直線
        yb = top - 21
        ax.plot([X0, X1], [yb, yb], color=MUTED, lw=1.5)
        for v in range(0, int(LMAX) + 1):
            ax.plot([xv(v)] * 2, [yb - 0.8, yb + 0.8], color=MUTED, lw=1.5)
            ax.text(xv(v), yb - 3, f"{v}分", ha="center", va="center", fontsize=14, color=MUTED)
        ax.plot([xv(Llo), xv(Lhi)], [yb + 4] * 2, color=PAPER_RED if zero else PAPER_BAR, lw=12,
                solid_capstyle="butt", alpha=0.5)
        ax.plot(xv(Lpt), yb + 4, "D", ms=17, mfc="white", mec=INK, mew=2.8, zorder=5, clip_on=False)
        ax.text(xv(Lpt), yb + 9, f"表の値 {Lpt:.2f}分", ha="left" if zero else "center",
                va="center", fontsize=15, fontweight="bold", color=INK)
        ax.text(xv(Lhi) + 1.2, yb + 4, f"{Lhi:.2f}分", ha="left", va="center", fontsize=14,
                color=INK2)
        if not zero:
            ax.text(xv(Llo) - 1.2, yb + 4, f"{Llo:.2f}分", ha="right", va="center", fontsize=14,
                    color=INK2)
        ax.text(X0, top - 5, "損失時間 L：表の値 と 95%信頼区間でありうる範囲", fontsize=15,
                color=INK2, va="center")
        msg = ("表の値は範囲の端 → 悪い方にしかずれない" if zero
               else "表の値は範囲の内側 → 上にも下にもずれうる")
        ax.text(X0, top - 29.5, "→ " + msg, fontsize=18, fontweight="bold",
                color=PAPER_RED if zero else PAPER_EDGE, va="center")

    # まとめ
    res = sim_reduction(T, s)
    _box(ax, 0, 1, 160, 10.5, PAPER_EDGE, PAPER_EDGE)
    ax.text(80, 8.3, "B2・B3 は選んだ条件の 51%・90% が中断0件 → 表の削減率（87%・99%）は楽観的",
            ha="center", va="center", fontsize=18, fontweight="bold", color="white")
    ax.text(80, 3.8, f"不確かさを考えると  B2 は {res['B2']['lo']:.0f}〜{res['B2']['hi']:.0f}%，"
                     f"B3 は {res['B3']['lo']:.0f}〜{res['B3']['hi']:.0f}%  程度と見るべき",
            ha="center", va="center", fontsize=16, color="#DCE5EE")
    save(fig, "s99_appendix_optimistic.png")
