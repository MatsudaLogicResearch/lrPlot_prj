"""タイル状（facet）のグラフを PNG で出す。"""

import numpy as np
import pandas as pd

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable

import seaborn as sns

import sys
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
  row_unit_size        :int =400, 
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

  x_axis_name: list[str,,,]
    x-axis data-name in df_plot(column-name), 'by_row' or 'by_col'.  'by_row'/'by_col'= select from facet_row_name_list/facet_col_name. 

  y_axis_name: list[str...]
    y-axis data-name in df_plot(column-name), 'by_row' or 'by_col'.  'by_row'/'by_col'= select from facet_row_name_list/facet_col_name. 
  
  z_axis_name: list[str...]
    z-axis data-name in df_plot(column-name), 'by_row' or 'by_col'.  'by_row'/'by_col'= select from facet_row_name_list/facet_col_name. 
  
  facet_col_name_list: list[str,,,]
    x-tile(facet) element names. select from df_plot(column-name)

  facet_row_name_list: list[str,,,]
    y-tile(facet) element names. select from df_plot(column-name)
  
  legend_name:str
    legend name. select from df_plot(column-name)

  x_is_log:bool
    True=Log plot / False=Linear plot.
     
  y_is_log:bool
    True=Log plot / False=Linear plot.

  row_unit_size:int
    row size for 1-graph.

  title:str
    title name
  
  png_path:str
    output PNG file path & name.
    
  png_w_h:list[int,int]
    output PNG size[width, length]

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
  if png_w_h is None:
    png_w_h = [400, 600]

  #-- 入口の検査
  if len(df_plot) == 0:
    raise ValueError("df_plot is empty")

  #------------------------------------------------------------------------------------
  # make subplots
  #------------------------------------------------------------------------------------    

  #--グラフ列(X)の要因の設定
  if len(facet_col_name_list) == 1:
    facet_col_value_list=pd.Series(df_plot[facet_col_name_list[0]].unique()).sort_values()
  else:
    facet_col_value_list =[]                      
  
  #--グラフ行(Y)の要因の設定
  if len(facet_row_name_list) == 1:
    facet_row_value_list=pd.Series(df_plot[facet_row_name_list[0]].unique()).sort_values()
  else:
    facet_row_value_list=[]
  

  # Initialize figure with subplots
  facet_col_list = facet_col_value_list if len(facet_col_name_list)==1 else facet_col_name_list
  facet_row_list = facet_row_value_list if len(facet_row_name_list)==1 else facet_row_name_list


  #-- generate tile
  row_titles_head    = str(facet_row_name_list[0])+"=" if len(facet_row_name_list)==1 else ''
  column_titles_head = str(facet_col_name_list[0])+"=" if len(facet_col_name_list)==1 else ''

  row_titles    = list(map(lambda x: "["+ row_titles_head    + str(x) + "]", facet_row_list))      #-- < convert to string >
  column_titles = list(map(lambda x: "<"+ column_titles_head + str(x) + ">", facet_col_list))      #-- < convert to string >

  #-- generate multi-plot(canvas)。pyplot は使わない（呼び出し側の描画設定を変えないため）
  n_rows = len(facet_row_list)
  n_cols = len(facet_col_list)
  if n_rows == 0 or n_cols == 0:
    raise ValueError("facet_row_name_list / facet_col_name_list must not be empty")

  fig = Figure(figsize=(png_w_h[0]/100, png_w_h[1]/100), dpi=100, layout='constrained')
  with sns.axes_style("darkgrid"):
    axes = fig.subplots(n_rows, n_cols, squeeze=False)

  for c in range(n_cols):
    axes[0][c].set_title(column_titles[c])

  for r in range(n_rows):
    axes[r][n_cols-1].text(1.03, 0.5, row_titles[r], transform=axes[r][n_cols-1].transAxes,
                           rotation=270, ha='left', va='center', fontsize='large')

  #------------------------------------------------------------------------------------    
  # add trace(tile)
  #------------------------------------------------------------------------------------    

  #-- init
  flag_row_is_value=0;
  flag_col_is_value=0;

  facet_row_list=facet_row_name_list
  facet_col_list=facet_col_name_list
  
  #--- 行/列の要素要因を算出
  if(len(facet_row_name_list)==1):  #---- 特定データ種の要素を抽出
    flag_row_is_value=1
    facet_row_list   =facet_row_value_list

  if(len(facet_col_name_list)==1):  #---- 特定データ種の要素を抽出
    flag_col_is_value=1
    facet_col_list   =facet_col_value_list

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
  row=0
  col=0
  
  for row_name in facet_row_list:
    row = row+1
    col = 0
    
    row_name_str = row_name if isinstance(row_name,str) else str(row_name)

    for col_name in facet_col_list:
      col = col + 1
      
      col_name_str = col_name if isinstance(col_name, str) else str(col_name)

      print("[Info] row=" + row_name_str + ", col=" + col_name_str)

      ax = axes[row-1][col-1]

      #-- 各グラフのデータ要素選択

      df0_row = df_plot;
      df0_col = df_plot;
      df      = df_plot;      
      
      if(flag_row_is_value):
        df0_row = df_plot[(df_plot [facet_row_name_list[0]] == row_name)]
        df      = df     [(df      [facet_row_name_list[0]] == row_name)]
        
      if(flag_col_is_value):
        df0_col = df_plot[(df_plot [facet_col_name_list[0]] == col_name)]
        df      = df     [(df      [facet_col_name_list[0]] == col_name)]
        

      #-- X軸の選択
      if   (x_axis_name == 'by_row'):
        x_name = facet_row_name_list if (flag_row_is_value) else row_name
      elif (x_axis_name == 'by_col'):
        x_name = facet_col_name_list if (flag_col_is_value) else col_name
      else:
        x_name = x_axis_name

      x_max  = np.nanmax (df_plot[x_name])
      x_min  = np.nanmin (df_plot[x_name])

      #-- Y軸の選択      
      if (  y_axis_name == 'by_row'):
        y_name = facet_row_name_list if (flag_row_is_value) else row_name        
      elif (y_axis_name == 'by_col'):
        y_name = facet_col_name_list if (flag_col_is_value) else col_name
      else:
        y_name = y_axis_name

      y_max  = np.nanmax (df_plot[y_name])
      y_min  = np.nanmin (df_plot[y_name])

      #-- z軸の選択 (HeatMapを使用)   
      if (  z_axis_name == 'by_row'):
        z_name = facet_row_name_list if (flag_row_is_value) else row_name        
      elif (z_axis_name == 'by_col'):
        z_name = facet_col_name_list if (flag_col_is_value) else col_name
      elif (z_axis_name):
        z_name = z_axis_name
      else:
        z_name=''
      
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
  
