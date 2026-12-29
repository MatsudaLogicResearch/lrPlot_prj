"""lrPlot.xytile の大きなデータでの時間を測る。

乱数で 10 万行の CSV を作り、読み込んで散布図とヒートマップの PNG を出す。段階ごとの時間を表示する。
使い方：python3 -m examples.xytile_bench [出力先ディレクトリ] [行数]（既定は examples/out、100000 行）
"""
import os
import sys
import time

import numpy as np
import pandas as pd

import lrPlot
import lrPlot.xytile as xytile


def main():
  out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("examples", "out")
  n_rows  = int(sys.argv[2]) if len(sys.argv) > 2 else 100000
  os.makedirs(out_dir, exist_ok=True)

  lines = []
  def log(msg):
    print(msg, flush=True)
    lines.append(msg)

  log(f"[INF] lrPlot  : {lrPlot.__version__}")
  log(f"[INF] rows    : {n_rows}")

  #-- CSV を作る：corner 3 種 × temp 3 種（タイル 9 枚）、vdd 3 種（凡例）、load・delay は連続値、
  #--   ヒートマップ用に格子の xg・yg（各 20 値）
  t0 = time.perf_counter()
  rng = np.random.default_rng(0)
  df = pd.DataFrame(dict(
    corner = rng.choice(["ss", "tt", "ff"], n_rows),
    temp   = rng.choice([-40, 25, 125], n_rows),
    vdd    = rng.choice([1.6, 1.8, 2.0], n_rows),
    load   = 10 ** rng.uniform(-2, -0.7, n_rows),
    xg     = rng.integers(0, 20, n_rows),
    yg     = rng.integers(0, 20, n_rows),
  ))
  df["delay"] = (0.05 + 2.0 * df["load"]) * (1.8 / df["vdd"]) * (1.0 + 0.02 * rng.standard_normal(n_rows))
  csv_path = os.path.join(out_dir, "bench.csv")
  df.to_csv(csv_path, index=False)
  t1 = time.perf_counter()
  log(f"[INF] write csv : {t1 - t0:.2f} s ({os.path.getsize(csv_path)} bytes)")

  #-- 読み込み
  df = pd.read_csv(csv_path)
  t2 = time.perf_counter()
  log(f"[INF] read csv  : {t2 - t1:.2f} s")

  #-- 散布図
  png_scatter = os.path.join(out_dir, "bench_scatter.png")
  xytile.f_gen_plot_png(df, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", x_is_log=True,
                        title=f"scatter {n_rows} rows", png_path=png_scatter, png_w_h=[1200, 1000])
  t3 = time.perf_counter()
  log(f"[INF] scatter   : {t3 - t2:.2f} s ({os.path.getsize(png_scatter)} bytes)")

  #-- ヒートマップ
  png_heatmap = os.path.join(out_dir, "bench_heatmap.png")
  xytile.f_gen_plot_png(df, "xg", "yg", z_axis_name="delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd",
                        title=f"heatmap {n_rows} rows", png_path=png_heatmap, png_w_h=[1200, 1000])
  t4 = time.perf_counter()
  log(f"[INF] heatmap   : {t4 - t3:.2f} s ({os.path.getsize(png_heatmap)} bytes)")

  os.remove(csv_path)   #-- CSV は大きいので持ち帰らない
  with open(os.path.join(out_dir, "xytile_bench.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
  log("[INF] done")


if __name__ == "__main__":
  main()
