"""lrPlot.xytile の入口の検査・引数を書き換えないこと・axis_margin=0 の PNG・文字列の軸・タイルの多段化・PNG の大きさ・データの無いタイルの列と行を消すことを確かめる。

使い方：python3 -m examples.xytile_check [出力先ディレクトリ]（既定は examples/out）
すべて通れば最後に [INF] all checks passed を出し、終了コード 0 で終わる。
"""
import os
import sys
import struct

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

  #-- 4. axis_margin=0 なら線形軸に余白を付けない（1.4.1 と同じ見た目）
  df_demo = _make_demo_table()
  png_margin0 = os.path.join(out_dir, "margin0_scatter.png")
  xytile.f_gen_plot_png(df_demo, "load", "delay",
                        facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                        legend_name="vdd", x_is_log=True,
                        title="scatter", png_path=png_margin0, png_w_h=[1200, 1000],
                        axis_margin=0)
  print(f"[INF] wrote {png_margin0} ({os.path.getsize(png_margin0)} bytes)", flush=True)

  #-- 5. X が文字列の列（カテゴリ）でも止まらない（1.4.2 では TypeError になっていた）
  png_str_x = os.path.join(out_dir, "str_x.png")
  xytile.f_gen_plot_png(df, "corner", "delay",
                        facet_col_name_list=["temp"], facet_row_name_list=["vdd"],
                        legend_name="load", title="str x",
                        png_path=png_str_x, png_w_h=[600, 400])
  print(f"[INF] OK str x: wrote {png_str_x} ({os.path.getsize(png_str_x)} bytes)", flush=True)

  #-- 6〜11. タイルの多段化（1.5.0）。見出しのまたがり方は PNG を目で見て確かめる
  df_m = df_demo.assign(delay_x2=df_demo["delay"] * 2)

  #-- PNG を出し、幅・高さ [px] を確かめる（11・13〜15・17 で使う）
  def _size(name, col, row, expect, df_in=df_m, y="delay", **kw):
    png = os.path.join(out_dir, name + ".png")
    xytile.f_gen_plot_png(df_in, "load", y, facet_col_name_list=col, facet_row_name_list=row,
                          legend_name="vdd", title=name, png_path=png, **kw)
    w_h = _png_size(png)
    if w_h != expect:
      raise AssertionError(f"{name}: PNG size {w_h} != expected {expect}")
    print(f"[INF] OK {name}: PNG size {w_h[0]} x {w_h[1]} px ({kw})", flush=True)

  df_s = df_m[df_m["corner"].isin(["ss", "ff"]) & df_m["temp"].isin([-40, 125]) & df_m["vdd"].isin([1.6, 2.0])]

  def _multi(name, df_in, x, y, col, row, w_h, **kw):
    png = os.path.join(out_dir, name + ".png")
    xytile.f_gen_plot_png(df_in, x, y, facet_col_name_list=col, facet_row_name_list=row,
                          legend_name=kw.pop("legend_name", "vdd"), title=name, png_path=png, png_w_h=w_h, **kw)
    print(f"[INF] OK {name}: wrote {png} ({os.path.getsize(png)} bytes)", flush=True)

  #-- 6. 横 2 段（値 × 値）：corner 3 × temp 3 = 横 9 枚
  _multi("multi_col2", df_m, "load", "delay", [["corner"], ["temp"]], [["vdd"]], [2400, 900])
  #-- 7. 縦 2 段（値 × 値）：temp 3 × vdd 3 = 縦 9 枚
  _multi("multi_row2", df_m, "load", "delay", [["corner"]], [["temp"], ["vdd"]], [1200, 2400], legend_name="corner")
  #-- 8. 縦横とも 2 段。縦の内側は列名の段（by_row1 で Y を選ぶ）：横 2×2、縦 2×2
  _multi("multi_both2", df_s, "load", "by_row1", [["corner"], ["vdd"]], [["temp"], ["delay", "delay_x2"]], [1600, 1600])
  #-- 9. 横 3 段：corner 2 × temp 2 × vdd 2 = 横 8 枚。縦は列名の段（by_row で Y を選ぶ）
  _multi("multi_col3", df_s, "load", "by_row", [["corner"], ["temp"], ["vdd"]], [["delay", "delay_x2"]], [2400, 800])
  #-- 10. 横の内側が列名の段（by_col1 で Y を選ぶ）：corner 3 × 列名 2 = 横 6 枚
  _multi("multi_by_col1", df_m, "load", "by_col1", [["corner"], ["delay", "delay_x2"]], ["temp"], [1800, 1000])
  #-- 11. データの無い組み合わせ（corner=ff かつ temp=125）はどの行にも無いので、その列を消す（1.5.1）。散布図とヒートマップ
  #--     大きさで列数を確かめる：横 8 枚 → 幅 300 x 8 = 2400
  df_e = df_m[~((df_m["corner"] == "ff") & (df_m["temp"] == 125))]
  _size("multi_empty", [["corner"], ["temp"]], [["vdd"]], (2400, 924), df_in=df_e, row_unit_size=300)
  _size("multi_empty_heatmap", [["corner"], ["temp"]], [["delay", "delay_x2"]], (2400, 624), df_in=df_e,
        y="vdd", z_axis_name="by_row0", row_unit_size=300)

  #-- 12. 多段の指定の誤りは入口で止まる
  def _err(name, col, y, message):
    _expect_error(name,
                  lambda: xytile.f_gen_plot_png(df_m, "load", y, facet_col_name_list=col, facet_row_name_list=["temp"],
                                                legend_name="vdd", png_path=os.path.join(out_dir, "never.png")),
                  message)

  _err("name level not used", [["corner"], ["delay", "delay_x2"]], "delay",
       "facet_col_name_list[1] has multiple column names but is not used by x/y/z_axis_name (use 'by_col1')")
  _err("level not exist", [["corner"], ["temp"]], "by_col2",
       "y_axis_name='by_col2' refers to facet_col_name_list[2], which does not exist")
  _err("refers value level", [["corner"]], "by_col0",
       "y_axis_name='by_col0' refers to facet_col_name_list[0], which has a single column (value facet)")
  _err("mixed list", ["corner", ["temp"]], "delay",
       "facet_col_name_list must be list[str] or list[list[str]]")
  _err("empty level", [["corner"], []], "delay",
       "facet_col_name_list[1] must be a non-empty list of column names")

  if os.path.exists(os.path.join(out_dir, "never.png")):
    raise AssertionError("never.png was written")

  #-- 13〜16. PNG の大きさ（1.5.0.a02）：png_w_h があればそのとおり、無ければ row_unit_size から、どちらも無ければ 400 x 600
  #-- 13. row_unit_size だけ：幅 = 300 x (横のタイル数 + 外側の見出しの列数 x 0.08)、高さも同様
  _size("size_unit_1level", ["corner"], ["temp"], (900, 900), row_unit_size=300)
  _size("size_unit_col2", [["corner"], ["temp"]], [["vdd"]], (2700, 924), row_unit_size=300)
  _size("size_unit_row2", [["corner"]], [["temp"], ["vdd"]], (924, 2700), row_unit_size=300)
  #-- 14. 両方渡したら png_w_h
  _size("size_both", ["corner"], ["temp"], (640, 480), row_unit_size=300, png_w_h=[640, 480])
  #-- 15. どちらも渡さなければ 400 x 600
  _size("size_default", ["corner"], ["temp"], (400, 600))
  #-- 16. row_unit_size が 0 以下なら止まる
  _expect_error("row_unit_size 0",
                lambda: xytile.f_gen_plot_png(df_m, "load", "delay", facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                                              legend_name="vdd", row_unit_size=0, png_path=os.path.join(out_dir, "never.png")),
                "row_unit_size must be positive")

  if os.path.exists(os.path.join(out_dir, "never.png")):
    raise AssertionError("never.png was written")

  #-- 17. データの無いタイルの列・行（1.5.1）
  #--     一部の行だけ空（corner=ff, temp=125 は vdd=1.6 だけ無い）なら列は消さず、空のタイルを残す：横 9 枚
  df_p = df_m[~((df_m["corner"] == "ff") & (df_m["temp"] == 125) & (df_m["vdd"] == 1.6))]
  _size("drop_partial", [["corner"], ["temp"]], [["vdd"]], (2700, 924), df_in=df_p, row_unit_size=300)
  #--     縦の組み合わせ（temp=125, vdd=2.0）がどの列にも無ければその行を消す：縦 8 枚 → 高さ 300 x 8 = 2400
  df_r = df_m[~((df_m["temp"] == 125) & (df_m["vdd"] == 2.0))]
  _size("drop_row", [["corner"]], [["temp"], ["vdd"]], (924, 2400), df_in=df_r, row_unit_size=300)
  #--     縦横とも：横は（ff, 125）の列、縦は（125, 2.0）の行を消す → 横 8 枚・縦 8 枚、外側の見出しは 1 段ずつ
  df_b = df_r[~((df_r["corner"] == "ff") & (df_r["temp"] == 125))]
  _size("drop_both", [["corner"], ["temp"]], [["temp"], ["vdd"]], (2424, 2424), df_in=df_b, row_unit_size=300)

  print("[INF] all checks passed", flush=True)


#-- PNG の幅・高さ [px]（IHDR チャンクから読む）
def _png_size(path):
  with open(path, "rb") as f:
    head = f.read(24)
  if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
    raise AssertionError(f"{path}: not a PNG")
  return struct.unpack(">II", head[16:24])


if __name__ == "__main__":
  main()
