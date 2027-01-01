"""タイル状（facet）のグラフを PNG で出す。"""

import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable

import seaborn as sns

import sys
import itertools
import numbers
import inspect
import argparse
from typing import get_type_hints
import re

from lrPlot import __version__
__all__ = ['f_gen_plot_png']   #--- public function
#------------------------------------------------------------------------------
# function
#------------------------------------------------------------------------------

def parse_numpy_doc(doc: str):
    arg_docs = {}
    return_doc = None
    summary = ""

    lines = [line.rstrip() for line in doc.splitlines() if line.strip() != '']

    if lines:
        summary = lines[0]

    in_params = False
    in_returns = False

    for i, line in enumerate(lines):
        line = line.strip()

        if line.lower() == "parameters":
            in_params = True
            in_returns = False
            continue
        elif line.lower() == "returns":
            in_params = False
            in_returns = True
            continue
        elif re.match(r'^[-]+$', line):  # セクション区切りの横線
            continue

        if in_params:
            m = re.match(r'^(\w+)\s*:\s*([\w\[\], ]+)', line)
            if m and i + 1 < len(lines):
                arg_name = m.group(1)
                desc = lines[i + 1].strip()
                arg_docs[arg_name] = desc
        elif in_returns and return_doc is None and i + 1 < len(lines):
            return_doc = lines[i + 1].strip()

    return summary, arg_docs, return_doc
    

# color palet
def _get_colorpalette(colorpalette, n_colors):
    return list(sns.color_palette(colorpalette, n_colors))


# 線形軸の範囲（両端にデータの幅 × margin の余白を足す）。幅が 0・NaN のときは None（matplotlib に任せる）
# 数値でない軸（日時など。文字列のカテゴリは _category_order で別に扱う）は余白を付けず、最小値・最大値をそのまま返す（1.4.1 と同じ）
def _is_real(v):
    return isinstance(v, numbers.Real) and not isinstance(v, bool)

def _lim_with_margin(v_min, v_max, margin):
    if not (_is_real(v_min) and _is_real(v_max)):
      return (v_min, v_max)
    width = v_max - v_min
    if not width > 0:
      return None
    return (v_min - width * margin, v_max + width * margin)


# 文字列の列（カテゴリ）なら、df_plot 全体のカテゴリを並べ替えた list を返す（全タイル共通の並び順）。それ以外は None
def _category_order(ser):
    if not isinstance(ser, pd.Series) or not pd.api.types.is_string_dtype(ser):
      return None
    return list(map(str, pd.Series(ser.dropna().unique()).sort_values()))


# カテゴリの軸の範囲。margin > 0 なら両端に 0.5 カテゴリ分の余白、0 なら余白なし（カテゴリが 1 つなら None）
def _category_lim(n, margin):
    if margin > 0:
      return (-0.5, n - 0.5)
    return (0, n - 1) if n > 1 else None


# タイルの段（facet）を list[list[str]] にそろえる。中身が文字列の list は 1 段として扱う（1.4.x の書き方）
def _normalize_facet(lst, arg_name):
    if len(lst) == 0:
      return []
    if all(isinstance(e, str) for e in lst):
      return [list(lst)]
    if all(isinstance(e, (list, tuple)) for e in lst):
      levels = [list(e) for e in lst]
      for k, names in enumerate(levels):
        if len(names) == 0 or not all(isinstance(n, str) for n in names):
          raise ValueError(f"{arg_name}[{k}] must be a non-empty list of column names")
      return levels
    raise ValueError(f"{arg_name} must be list[str] or list[list[str]]")


# 1 段分のタイル。列名が 1 つなら値の段（その列の値を並べ替えてタイルに）、2 つ以上なら列名の段（列名そのものがタイル）
def _make_level(df_plot, names):
    if len(names) == 1:
      keys = list(pd.Series(df_plot[names[0]].unique()).sort_values())
      return dict(names=names, is_value=True, keys=keys, labels=[names[0] + "=" + str(v) for v in keys])
    return dict(names=names, is_value=False, keys=list(names), labels=[str(n) for n in names])


# 軸の指定を読む。by_colN / by_rowN（N を省くと 0）なら (側, 段の番号)、それ以外は列名をそのまま返す
def _resolve_axis(name, arg_name, levels_of):
    m = re.fullmatch(r'by_(col|row)(\d*)', name) if isinstance(name, str) else None
    if m is None:
      return name
    side, k = m.group(1), int(m.group(2) or 0)
    levels = levels_of[side]
    if k >= len(levels):
      raise ValueError(f"{arg_name}='{name}' refers to facet_{side}_name_list[{k}], which does not exist")
    if levels[k]['is_value']:
      raise ValueError(f"{arg_name}='{name}' refers to facet_{side}_name_list[{k}], which has a single column (value facet)")
    return (side, k)


# タイルごとの軸の列名（段の参照ならそのタイルの列名）
def _axis_name(ref, keys_of):
    if isinstance(ref, tuple):
      side, k = ref
      return keys_of[side][k]
    return ref


# 段の組み合わせ 1 つに当たる行（値の段の条件をすべて満たす行）。列名の段は行を絞らない
def _combo_mask(df_plot, levels, combo):
    mask = np.ones(len(df_plot), dtype=bool)
    for level, i in zip(levels, combo):
      if level['is_value']:
        mask &= (df_plot[level['names'][0]] == level['keys'][i]).to_numpy()
    return mask


_HEAD_RATIO = 0.08      #-- 外側の段の見出しの幅（タイル 1 枚に対する割合）

# 外側の段の見出し。同じ値が続くタイルにまたがる軸を置き、文字だけ描く
#   col：上から list[0], list[1], ...（最後の段はタイルの set_title）
#   row：右から list[0], list[1], ...（最後の段はタイルの右の text）
#   combos は残したタイルの組み合わせ（データの無い列・行を外した後）
def _draw_outer_heads(fig, gs, levels, combos, side, n_col_head, n_cols):
    n_head = len(levels) - 1
    for k in range(n_head):
      for _, run in itertools.groupby(enumerate(combos), key=lambda t: t[1][:k+1]):
        run = list(run)
        i0, i1 = run[0][0], run[-1][0] + 1
        label = levels[k]['labels'][run[0][1][k]]
        if side == 'col':
          ax = fig.add_subplot(gs[k, i0:i1])
          ax.text(0.5, 0.5, "<" + label + ">", transform=ax.transAxes, ha='center', va='center', fontsize='large')
        else:
          ax = fig.add_subplot(gs[n_col_head + i0:n_col_head + i1, n_cols + (n_head-1-k)])
          ax.text(0.5, 0.5, "[" + label + "]", transform=ax.transAxes, rotation=270, ha='center', va='center', fontsize='large')
        ax.set_facecolor('#DDDDE6')
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
          s.set_visible(False)


# カテゴリの軸の目盛りと範囲を決める（カテゴリが多いときは最大 10 個程度に間引く）
def _set_category_axis(set_ticks, set_lim, order, margin):
    step = max(1, -(-len(order) // 10))
    set_ticks(range(0, len(order), step), order[::step])
    lim = _category_lim(len(order), margin)
    if lim is not None:
      set_lim(*lim)
    

#-- creage plot&png
def f_gen_plot_png(  
  df_plot              :pd.DataFrame,
  x_axis_name          :str, 
  y_axis_name          :str, 
  z_axis_name          :str ='', 
  facet_col_name_list  :list[str] | None=None,
  facet_row_name_list  :list[str] | None=None,
  legend_name          :str='', 
  x_is_log             :bool=False , 
  y_is_log             :bool=False, 
  row_unit_size        :int | None=None,
  title                :str='Title',
  png_path             :str='graph.png', 
  png_w_h              :list[int] | None=None,
  z_min_val            =None,
  z_max_val            =None,
  marker_size          :float=8,
  axis_margin          :float=0.05,
  ):

  """
  create PNG with multi-tile plot from df_plot.
  
  Parameters
  ----------
  df_plot: dataframe
    data for plot.

  x_axis_name: str
    x-axis column-name in df_plot, or 'by_colN' / 'by_rowN' (N = level of facet_col/row_name_list, 0 = outer. 'by_col' = 'by_col0'). the level must have 2 or more column-names.

  y_axis_name: str
    y-axis column-name in df_plot, or 'by_colN' / 'by_rowN' (same as x_axis_name).

  z_axis_name: str
    z-axis column-name in df_plot for heatmap, or 'by_colN' / 'by_rowN' (same as x_axis_name). '' = scatter plot.

  facet_col_name_list: list[list[str]]
    x-tile(facet) levels. [0] = outer, last = next to graph. each level: 1 column-name = tile per value of the column, 2 or more column-names = tile per column-name (use by_colN). list[str] = 1 level. tile-columns / tile-rows with no data in any tile are removed.

  facet_row_name_list: list[list[str]]
    y-tile(facet) levels (same as facet_col_name_list). [0] = outer (rightmost).
  
  legend_name:str
    legend name. select from df_plot(column-name)

  x_is_log:bool
    True=Log plot / False=Linear plot.
     
  y_is_log:bool
    True=Log plot / False=Linear plot.

  row_unit_size:int
    size of 1 tile [px]. used only when png_w_h is not given: PNG size = row_unit_size x (number of tiles + outer header levels x 0.08).

  title:str
    title name
  
  png_path:str
    output PNG file path & name.
    
  png_w_h:list[int,int]
    output PNG size [width, height] in px. has priority over row_unit_size. if neither is given, [400, 600].

  z_min_val:None
    set min value of Z if you set.

  z_max_val:None
    set max value of Z if you set.

  marker_size:float
    marker size of scatter plot (area in pt^2, same as matplotlib scatter 's'). not used for heatmap.

  axis_margin:float
    margin of linear X/Y axis as a ratio of data range (both ends). 0 = no margin. not used for log axis and heatmap.

  Reterns
  ----------
  None

  """

  #-- 既定値（list を既定引数にすると呼び出しの間で共有されるため、ここで作る）
  if facet_col_name_list is None:
    facet_col_name_list = []
  if facet_row_name_list is None:
    facet_row_name_list = []

  #-- 入口の検査
  if len(df_plot) == 0:
    raise ValueError("df_plot is empty")
  if row_unit_size is not None and not row_unit_size > 0:
    raise ValueError("row_unit_size must be positive")

  #------------------------------------------------------------------------------------
  # タイルの段（facet）
  #------------------------------------------------------------------------------------

  #-- 多段の形（list[list[str]]）にそろえる。今の 1 段の書き方（list[str]）も受け付ける
  col_levels = _normalize_facet(facet_col_name_list, "facet_col_name_list")
  row_levels = _normalize_facet(facet_row_name_list, "facet_row_name_list")
  if len(col_levels) == 0 or len(row_levels) == 0:
    raise ValueError("facet_row_name_list / facet_col_name_list must not be empty")

  #-- 各段のタイル（値の段：列の値、列名の段：列名）
  col_levels = [_make_level(df_plot, names) for names in col_levels]
  row_levels = [_make_level(df_plot, names) for names in row_levels]

  #-- 軸の指定（by_colN / by_rowN）を読み取り、段の参照を検査する
  levels_of = {'col': col_levels, 'row': row_levels}
  x_ref = _resolve_axis(x_axis_name, "x_axis_name", levels_of)
  y_ref = _resolve_axis(y_axis_name, "y_axis_name", levels_of)
  z_ref = _resolve_axis(z_axis_name, "z_axis_name", levels_of)
  refs  = {r for r in (x_ref, y_ref, z_ref) if isinstance(r, tuple)}
  for side in ('col', 'row'):
    for k, level in enumerate(levels_of[side]):
      if not level['is_value'] and (side, k) not in refs:
        raise ValueError(f"facet_{side}_name_list[{k}] has multiple column names but is not used by x/y/z_axis_name (use 'by_{side}{k}')")

  #-- タイルは全段の組み合わせ（外側の段から順に並べる）
  col_combos = list(itertools.product(*[range(len(l['keys'])) for l in col_levels]))
  row_combos = list(itertools.product(*[range(len(l['keys'])) for l in row_levels]))

  #-- データの無いタイルの列・行を外す（列・行ごとに判断。一部だけ空のタイルは空のまま残す）
  row_masks = [_combo_mask(df_plot, row_levels, c) for c in row_combos]
  col_masks = [_combo_mask(df_plot, col_levels, c) for c in col_combos]
  has_data  = np.array([[(rm & cm).any() for cm in col_masks] for rm in row_masks])
  row_combos = [c for c, h in zip(row_combos, has_data.any(axis=1)) if h]
  col_combos = [c for c, h in zip(col_combos, has_data.any(axis=0)) if h]
  n_rows = len(row_combos)
  n_cols = len(col_combos)

  #------------------------------------------------------------------------------------
  # make subplots
  #------------------------------------------------------------------------------------

  n_col_head = len(col_levels) - 1      #-- 外側の段の見出し（上に足す行の数）
  n_row_head = len(row_levels) - 1      #-- 外側の段の見出し（右に足す列の数）

  #-- PNG の大きさ：png_w_h があればそのとおり、無ければ row_unit_size（タイル 1 枚の一辺）から、どちらも無ければ既定
  if png_w_h is None and row_unit_size is not None:
    png_w_h = [round(row_unit_size * (n_cols + n_row_head * _HEAD_RATIO)),
               round(row_unit_size * (n_rows + n_col_head * _HEAD_RATIO))]
  elif png_w_h is None:
    png_w_h = [400, 600]

  #-- generate multi-plot(canvas)。pyplot は使わない（呼び出し側の描画設定を変えないため）
  fig = Figure(figsize=(png_w_h[0]/100, png_w_h[1]/100), dpi=100, layout='constrained')

  gs =fig.add_gridspec(n_col_head + n_rows, n_cols + n_row_head,
                        height_ratios=[_HEAD_RATIO] * n_col_head + [1] * n_rows,
                        width_ratios =[1] * n_cols + [_HEAD_RATIO] * n_row_head)
  with sns.axes_style("darkgrid"):
    axes = np.array([[fig.add_subplot(gs[n_col_head + r, c]) for c in range(n_cols)] for r in range(n_rows)])
  _draw_outer_heads(fig, gs, col_levels, col_combos, 'col', n_col_head, n_cols)
  _draw_outer_heads(fig, gs, row_levels, row_combos, 'row', n_col_head, n_cols)

  #-- いちばん内側の段の見出し（タイルごと）
  col_inner = col_levels[-1]
  row_inner = row_levels[-1]
  for c in range(n_cols):
    axes[0][c].set_title("<" + col_inner['labels'][col_combos[c][-1]] + ">")

  for r in range(n_rows):
    axes[r][n_cols-1].text(1.03, 0.5, "[" + row_inner['labels'][row_combos[r][-1]] + "]", transform=axes[r][n_cols-1].transAxes,
                           rotation=270, ha='left', va='center', fontsize='large')

  #------------------------------------------------------------------------------------
  # add trace(tile)
  #------------------------------------------------------------------------------------

  #-- 凡例の設定(colorsは、全データでまとめて作成しておく)
  df_plot = df_plot.assign(_legend=df_plot[legend_name].astype(str))  #-- convert to string（呼び出し元の df_plot は書き換えない）
  legend_values = sorted(df_plot['_legend'].unique())
  n_legends=len(legend_values)
  colors = _get_colorpalette('hls', n_legends)
  color_of = dict(zip(legend_values, colors))             #-- 凡例の値ごとに色を固定（タイルによって色がずれない）
  z_norm = None                                           #-- ヒートマップの色の範囲（全タイル共通）


  # --- 既に凡例として使った _legend 名を記録
  used_legends = set()

  #--- タイル処理
  for row, row_combo in enumerate(row_combos):
    row_keys = [row_levels[k]['keys'][i] for k, i in enumerate(row_combo)]

    for col, col_combo in enumerate(col_combos):
      col_keys = [col_levels[k]['keys'][i] for k, i in enumerate(col_combo)]

      print("[Info] row=" + "/".join(map(str, row_keys)) + ", col=" + "/".join(map(str, col_keys)))

      ax = axes[row][col]

      #-- 各グラフのデータ要素選択（値の段すべての条件で絞る。0 行なら空のタイル）
      df = df_plot
      for levels, keys in ((row_levels, row_keys), (col_levels, col_keys)):
        for level, key in zip(levels, keys):
          if level['is_value']:
            df = df[df[level['names'][0]] == key]

      keys_of = {'row': row_keys, 'col': col_keys}

      #-- X軸の選択
      x_name = _axis_name(x_ref, keys_of)
      x_max  = np.nanmax (df_plot[x_name])
      x_min  = np.nanmin (df_plot[x_name])

      #-- Y軸の選択
      y_name = _axis_name(y_ref, keys_of)
      y_max  = np.nanmax (df_plot[y_name])
      y_min  = np.nanmin (df_plot[y_name])

      #-- z軸の選択 (HeatMapを使用)
      z_name = _axis_name(z_ref, keys_of)

      if z_name:
        z_max  = np.nanmax (df_plot[z_name]) if z_max_val is None else z_max_val
        z_min  = np.nanmin (df_plot[z_name]) if z_min_val is None else z_min_val
        
        #-- XYはソート後に、文字列型としておく
        x_order = list(map(str, pd.Series(df_plot[x_name].unique()).sort_values()))
        y_order = list(map(str, pd.Series(df_plot[y_name].unique()).sort_values()))

      
      #-- 散布図で文字列の軸（カテゴリ）は、全タイル共通の並び順の位置（0, 1, 2, ...）に置いて描く
      x_cat = None if z_name else _category_order(df_plot[x_name])
      y_cat = None if z_name else _category_order(df_plot[y_name])
      x_cat_index = {v: i for i, v in enumerate(x_cat)} if x_cat is not None else None
      y_cat_index = {v: i for i, v in enumerate(y_cat)} if y_cat is not None else None

      # graph (legend:凡例の数だけ重ね書き)
      if z_name:
        #-- ヒートマップ：XY をカテゴリ（文字列）の格子にし、並び順とデータを同じ文字列で対応付ける
        x_index = {v: i for i, v in enumerate(x_order)}
        y_index = {v: i for i, v in enumerate(y_order)}
        grid = np.full((len(y_order), len(x_order)), np.nan)

      for ll in sorted(df['_legend'].unique()):
        dff=df[df['_legend'] == ll]
        used_legends.add(ll)

        if z_name:
          xi = dff[x_name].map(str).map(x_index).to_numpy()
          yi = dff[y_name].map(str).map(y_index).to_numpy()
          grid[yi, xi] = dff[z_name].to_numpy()
        else:
          xs = dff[x_name] if x_cat_index is None else dff[x_name].map(x_cat_index)
          ys = dff[y_name] if y_cat_index is None else dff[y_name].map(y_cat_index)
          ax.scatter(xs, ys, s=marker_size, color=color_of[ll], linewidths=0)

      # aligment X/Y scale, log
      if z_name:
        z_norm = Normalize(vmin=z_min, vmax=z_max)
        ax.pcolormesh(np.arange(len(x_order)+1)-0.5, np.arange(len(y_order)+1)-0.5,
                      np.ma.masked_invalid(grid), cmap='jet', norm=z_norm)
        #-- カテゴリが多いときは目盛りを間引く（最大 10 個程度。文字が重ならないように）
        x_step = max(1, -(-len(x_order) // 10))
        y_step = max(1, -(-len(y_order) // 10))
        ax.set_xticks(range(0, len(x_order), x_step), x_order[::x_step])
        ax.set_yticks(range(0, len(y_order), y_step), y_order[::y_step])
        ax.set_xlim(-0.5, len(x_order)-0.5)
        ax.set_ylim(-0.5, len(y_order)-0.5)
        ax.grid(False)
      else:
        if x_cat is not None:
          _set_category_axis(ax.set_xticks, ax.set_xlim, x_cat, axis_margin)
        elif (x_is_log):
          ax.set_xscale('log')
        else:
          x_lim = _lim_with_margin(x_min, x_max, axis_margin)
          if x_lim is not None:
            ax.set_xlim(*x_lim)

        if y_cat is not None:
          _set_category_axis(ax.set_yticks, ax.set_ylim, y_cat, axis_margin)
        elif (y_is_log):
          ax.set_yscale('log')
        else:
          y_lim = _lim_with_margin(y_min, y_max, axis_margin)
          if y_lim is not None:
            ax.set_ylim(*y_lim)

      # title
      ax.set_xlabel(str(x_name))
      ax.set_ylabel(str(y_name))

      

  #------------------------------------------------------------------------------------    
  # top
  #------------------------------------------------------------------------------------    
  # タイトル(全体)
 
  fig.suptitle(''.join(title), x=0.02, ha='left', fontsize='x-large')

  # 凡例（散布図）とカラーバー（ヒートマップ）は右側に 1 つだけ
  if z_norm is not None:
    fig.colorbar(ScalarMappable(norm=z_norm, cmap='jet'), ax=axes, location='right', pad=0.06, fraction=0.03, aspect=40)
  else:
    handles = [Line2D([], [], linestyle='', marker='o', markersize=4, color=color_of[ll]) for ll in legend_values if ll in used_legends]
    labels  = [legend_name + ":" + ll for ll in legend_values if ll in used_legends]
    fig.legend(handles, labels, loc='outside right upper', frameon=False)

  # PNG出力
  fig.savefig(png_path)
    

def main():
  #-- create parser
  parser = argparse.ArgumentParser()
  
  #-- define parameter
  parser.add_argument('-v',"--version"     ,action='version', version=f'%(prog)s {__version__}')
  
  #-- parse
  args = parser.parse_args()  
  
  #-- call(公開関数の一覧を表示)
  this_module=sys.modules[__name__]
  
  print("Sorry, this library does not support CLI. Plsease use following functions in your python script.\n")

  print("==== public API functions ====")
  for name in getattr(this_module, '__all__', []):
      func = getattr(this_module, name, None)
      if not inspect.isfunction(func):
          continue

      sig = inspect.signature(func)
      type_hints = get_type_hints(func)
      doc = inspect.getdoc(func) or ""
      summary, arg_docs, return_doc = parse_numpy_doc(doc)

      print(f"func: {name}")

      print(f"  summary: {summary}")

      print(f"  param  :")
      for param in sig.parameters.values():
          pname = param.name
          ptype = type_hints.get(pname, "no-type")
          pdesc = arg_docs.get(pname, "（-）")
          print(f"    {pname} ({ptype}): {pdesc}")

      rtype = type_hints.get('return', None)
      if rtype is None or rtype is type(None):
          # 戻り値なしの場合
          print(f"  return: None")
      else:
          print(f"  return: {rtype} - {return_doc or '（no-desc）'}")
            

if __name__ == "__main__":
  main();
  
