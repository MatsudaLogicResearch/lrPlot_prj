"""lrPlot.xytile の使い方の例。

乱数で作った表から、タイル状の散布図とヒートマップを PNG で出す。
使い方：python3 -m examples.xytile_demo [出力先ディレクトリ]（既定は examples/out）
"""
import os
import sys
import platform
from importlib import metadata

import numpy as np
import pandas as pd

import lrPlot
import lrPlot.xytile as xytile


def _dist_version(name):
  try:
    return metadata.version(name)
  except metadata.PackageNotFoundError:
    return "not installed"


def _make_table():
  #-- corner 3 種 × temp 3 種 × vdd 3 種 × load 5 種 = 135 行
  rng = np.random.default_rng(0)
  k_corner = {"ss": 1.3, "tt": 1.0, "ff": 0.8}
  rows = []
  for corner, k in k_corner.items():
    for temp in [-40, 25, 125]:
      for vdd in [1.6, 1.8, 2.0]:
        for load in [0.01, 0.02, 0.05, 0.1, 0.2]:
          delay = k * (0.05 + 2.0 * load) * (1.8 / vdd) * (1.0 + 0.002 * (temp - 25))
          delay *= 1.0 + 0.02 * rng.standard_normal()
          rows.append(dict(corner=corner, temp=temp, vdd=vdd, load=load, delay=delay))
  return pd.DataFrame(rows)


def main():
  out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("examples", "out")
  os.makedirs(out_dir, exist_ok=True)

  lines = []
  def log(msg):
    print(msg, flush=True)
    lines.append(msg)

  log(f"[INF] python  : {platform.python_version()}")
  log(f"[INF] lrPlot  : {lrPlot.__version__} ({os.path.dirname(lrPlot.__file__)})")
  for name in ["pandas", "numpy", "matplotlib", "seaborn"]:
    log(f"[INF] {name:8s}: {_dist_version(name)}")

  df = _make_table()
  log(f"[INF] table rows: {len(df)}")

  #-- 1. 散布図：x=load（対数）、y=delay、列=corner、行=temp、凡例=vdd。PNG の大きさはタイル 1 枚の一辺（row_unit_size）から決める
  png_scatter = os.path.join(out_dir, "scatter.png")
  xytile.f_gen_plot_png(df, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", x_is_log=True,
                        title="scatter", png_path=png_scatter, row_unit_size=350)

  #-- 2. ヒートマップ：x=vdd、y=temp、z=delay、列=corner、行=load
  png_heatmap = os.path.join(out_dir, "heatmap.png")
  xytile.f_gen_plot_png(df, "vdd", "temp", z_axis_name="delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["load"],
                        legend_name="corner",
                        title="heatmap", png_path=png_heatmap, row_unit_size=300)

  #-- 3. 散布図（点を大きく）：1 と同じ指定に marker_size を足す（面積 [pt^2]、既定 8）
  png_scatter_marker = os.path.join(out_dir, "scatter_marker.png")
  xytile.f_gen_plot_png(df, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", x_is_log=True,
                        title="scatter (marker_size=40)", png_path=png_scatter_marker, png_w_h=[1200, 1000],
                        marker_size=40)

  #-- 4. タイルを多段に：横は corner の中に temp（見出し 2 段）、縦は vdd
  png_multi = os.path.join(out_dir, "multi.png")
  xytile.f_gen_plot_png(df, "load", "delay",
                        facet_col_name_list=[["corner"], ["temp"]], facet_row_name_list=[["vdd"]],
                        legend_name="vdd", x_is_log=True,
                        title="multi-level facet", png_path=png_multi, row_unit_size=300)

  #-- 5. 列名の段：横は corner の中に delay / delay_ps（ns と ps）。Y は by_col1 でタイルごとにその列
  png_by_col1 = os.path.join(out_dir, "by_col1.png")
  xytile.f_gen_plot_png(df.assign(delay_ps=df["delay"] * 1000), "load", "by_col1",
                        facet_col_name_list=[["corner"], ["delay", "delay_ps"]], facet_row_name_list=[["temp"]],
                        legend_name="vdd", x_is_log=True,
                        title="by_col1", png_path=png_by_col1, row_unit_size=300)

  for p in [png_scatter, png_heatmap, png_scatter_marker, png_multi, png_by_col1]:
    log(f"[INF] wrote {p} ({os.path.getsize(p)} bytes)")

  with open(os.path.join(out_dir, "xytile_demo.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
  log("[INF] done")


if __name__ == "__main__":
  main()
