"""lrPlot.xytile の入口の検査・引数を書き換えないこと・axis_margin=0 の PNG・文字列の軸を確かめる。

使い方：python3 -m examples.xytile_check [出力先ディレクトリ]（既定は examples/out）
すべて通れば最後に [INF] all checks passed を出し、終了コード 0 で終わる。
"""
import os
import sys

import pandas as pd

import lrPlot
import lrPlot.xytile as xytile
from examples.xytile_demo import _make_table as _make_demo_table


def _make_table():
  rows = []
  for corner in ["ss", "tt", "ff"]:
    for load in [0.01, 0.1]:
      rows.append(dict(corner=corner, temp=25, vdd=1.8, load=load, delay=load * 2.0))
  return pd.DataFrame(rows)


def _expect_error(name, func, message):
  try:
    func()
  except ValueError as e:
    if str(e) != message:
      raise AssertionError(f"{name}: unexpected message: {e}")
    print(f"[INF] OK {name}: ValueError({e})", flush=True)
    return
  raise AssertionError(f"{name}: ValueError was not raised")


def main():
  out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("examples", "out")
  os.makedirs(out_dir, exist_ok=True)
  print(f"[INF] lrPlot  : {lrPlot.__version__} ({os.path.dirname(lrPlot.__file__)})", flush=True)

  #-- 1. 呼び出し元の df を書き換えない
  df = _make_table()
  cols_before = list(df.columns)
  xytile.f_gen_plot_png(df, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", title="check",
                        png_path=os.path.join(out_dir, "check.png"))
  if list(df.columns) != cols_before:
    raise AssertionError(f"df columns changed: {cols_before} -> {list(df.columns)}")
  print(f"[INF] OK df not modified: columns={list(df.columns)}", flush=True)

  #-- 2. 0 行の df は入口で止まる
  _expect_error("empty df",
                lambda: xytile.f_gen_plot_png(df.iloc[0:0], "load", "delay",
                                              facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                                              legend_name="vdd",
                                              png_path=os.path.join(out_dir, "never.png")),
                "df_plot is empty")

  #-- 3. facet の指定を省略すると入口で止まる
  _expect_error("no facet",
                lambda: xytile.f_gen_plot_png(df, "load", "delay", legend_name="vdd",
                                              png_path=os.path.join(out_dir, "never.png")),
                "facet_row_name_list / facet_col_name_list must not be empty")

  if os.path.exists(os.path.join(out_dir, "never.png")):
    raise AssertionError("never.png was written")

  #-- 4. axis_margin=0 は 1.4.1 と同じ PNG になる（xytile_demo の 1 枚目と同じ指定。比べるのは呼び出し側で cmp する）
  df_demo = _make_demo_table()
  png_margin0 = os.path.join(out_dir, "margin0_scatter.png")
  xytile.f_gen_plot_png(df_demo, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", x_is_log=True,
                        title="scatter", png_path=png_margin0, png_w_h=[1200, 1000],
                        axis_margin=0)
  print(f"[INF] wrote {png_margin0} ({os.path.getsize(png_margin0)} bytes) : compare with scatter.png of 1.4.1", flush=True)

  #-- 5. X が文字列の列（カテゴリ）でも止まらない（1.4.2 では TypeError になっていた）
  png_str_x = os.path.join(out_dir, "str_x.png")
  xytile.f_gen_plot_png(df, "corner", "delay",
                        facet_col_name_list=["temp"], facet_row_name_list=["vdd"],
                        legend_name="load", title="str x",
                        png_path=png_str_x, png_w_h=[600, 400])
  print(f"[INF] OK str x: wrote {png_str_x} ({os.path.getsize(png_str_x)} bytes)", flush=True)

  print("[INF] all checks passed", flush=True)


if __name__ == "__main__":
  main()
