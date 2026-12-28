#!/usr/bin/env python3
"""comsys/main.tex 6〜7章 (実行条件決定モデルと評価) の数値を再計算する.

データは本測定 (5月+10月の15日合算). 損失時間の式は --formula で切り替える.
  old     : L = (1/p - 1) * ū + s          (初版. 再試行ごとの起動時間を数えていない)
  restart : L = (1/p - 1) * (ū + s) + s    (d を上回る分すべて. 最初の起動 s も含む)
  new     : L = (1/p - 1) * (ū + s)        (現行. 中断によって増えた分だけ. p=1 なら 0)

出力: 表4 (決定例), 表5 (許容遅延ごとの B1), 表6 (戦略ごとの比較), 6.2節の値.
選択には Wilson の95%下側信頼限界 p̃, 評価には点推定 p を使う (原稿 6.2節).
"""
import argparse
import itertools

import numpy as np
import pandas as pd

from make_figures import REGION_TZ, classify_period, load
from make_slide_figures import add_period, wilson

D = 60
MIN_FAIL = 3   # 中断がこれ未満の条件では ū に全条件をまとめた値を使う
REGIONS = ["us-east-1", "eu-west-1", "ap-northeast-1", "ap-southeast-1"]
TYPE = "c6a.large"
BASE = pd.Timestamp("2026-05-20T00:00:00Z")   # 時差の計算用 (測定期間中は夏時間)


def loss(p, ub, s, formula):
    if formula == "old":
        return (1 / p - 1) * ub + s
    if formula == "restart":
        return (1 / p - 1) * (ub + s) + s
    return (1 / p - 1) * (ub + s)


def tables(df, d=D):
    s = df["startup_s"].astype(float).mean() / 60.0
    pool = df[df["int"] & (df["u"] < d)]["u"].mean()
    T = {}
    for (r, t, per), g in df.groupby(["region", "instance_type", "period"]):
        n = len(g)
        k = int(((~g["int"]) | (g["u"] >= d)).sum())
        f = g[g["int"] & (g["u"] < d)]
        T[(r, t, per)] = dict(p=k / n, pl=wilson(k, n)[0], n=n,
                              ub=f["u"].mean() if len(f) >= MIN_FAIL else pool)
    return T, s


def period_at(r, h):
    return classify_period((BASE + pd.Timedelta(hours=h)).astimezone(REGION_TZ[r]).hour)


def solve(T, s, formula, t0, regions, delta):
    best = None
    for r, sh in itertools.product(regions, range(delta + 1)):
        c = T[(r, TYPE, period_at(r, t0 + sh))]
        key = (loss(c["pl"], c["ub"], s, formula), sh)
        if best is None or key < best[0]:
            best = (key, r, sh, c)
    _, r, sh, c = best
    return dict(region=r, shift=sh, period=period_at(r, t0 + sh), p=c["p"],
                L=loss(c["p"], c["ub"], s, formula))


def run(formula):
    df = add_period(load())
    T, s = tables(df)
    nv = ["us-east-1"]
    print(f"\n===== formula = {formula}  (s = {s * 60:.2f} 秒) =====")

    print("\n[N.Virginia c6a.large の時間帯別]")
    for per in ["Night", "Morning", "Afternoon", "Evening"]:
        c = T[("us-east-1", TYPE, per)]
        print(f"  {per:9s} p={c['p']:.3f} ū={c['ub']:.1f} L={loss(c['p'], c['ub'], s, formula):.2f}")

    print("\n[表4 決定例 (Δ=6)]")
    for h in [0, 4, 10, 16, 22]:
        b0 = solve(T, s, formula, h, nv, 0)
        b1 = solve(T, s, formula, h, nv, 6)
        print(f"  UTC{h:2d}時 {b0['period']:9s} L={b0['L']:.2f} 遅延{b1['shift']} "
              f"{b1['period']:9s} L={b1['L']:.2f}")
    print(f"  24時刻の平均 即時 L={np.mean([solve(T, s, formula, h, nv, 0)['L'] for h in range(24)]):.2f}"
          f" 決定後 L={np.mean([solve(T, s, formula, h, nv, 6)['L'] for h in range(24)]):.2f}")

    print("\n[表5 許容遅延ごと]")
    B0 = [solve(T, s, formula, h, nv, 0) for h in range(24)]
    L0 = np.mean([x["L"] for x in B0])
    p0 = np.mean([x["p"] for x in B0])
    print(f"  B0 L={L0:.2f} p={p0:.3f}")
    for delta in [0, 3, 6, 12]:
        B1 = [solve(T, s, formula, h, nv, delta) for h in range(24)]
        L1 = np.mean([x["L"] for x in B1])
        print(f"  Δ={delta:2d} B1 L={L1:.2f} 削減率={(1 - L1 / L0) * 100:.1f}% "
              f"p={np.mean([x['p'] for x in B1]):.3f} 平均遅延={np.mean([x['shift'] for x in B1]):.2f} "
              f"即時={sum(x['shift'] == 0 for x in B1)}")

    print("\n[表6 戦略ごと (Δ=6)]")
    for name, regs, delta in [("B0", nv, 0), ("B1", nv, 6),
                              ("B2", REGIONS, 0), ("B3", REGIONS, 6)]:
        R = [solve(T, s, formula, h, regs, delta) for h in range(24)]
        L = np.mean([x["L"] for x in R])
        print(f"  {name} L={L:.2f} 削減率={(1 - L / L0) * 100:.1f}%")

    print(f"\n[6.2節] B0 の損失時間 {L0:.2f}分 = 1時間のジョブの {L0 / 60 * 100:.1f}%")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--formula", choices=["old", "restart", "new", "all"], default="new")
    a = ap.parse_args()
    for f in (["old", "restart", "new"] if a.formula == "all" else [a.formula]):
        run(f)
