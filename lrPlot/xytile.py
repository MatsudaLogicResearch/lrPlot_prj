"""タイル状（facet）のグラフを PNG で出す。"""

import numpy as np
import pandas as pd
import plotly
import plotly.express as px

from plotly.subplots import make_subplots
import plotly.graph_objects as go

import seaborn as sns

import sys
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
    palette = sns.color_palette(
        colorpalette, n_colors)
    rgb = ['rgb({},{},{})'.format(*[x*256 for x in rgb])
           for rgb in palette]
    return rgb
    

#-- creage plot&png
def f_gen_plot_png(  
  df_plot              :pd.DataFrame,
  x_axis_name          :str, 
  y_axis_name          :str, 
  z_axis_name          :str ='', 
  facet_col_name_list  :list[str]=[], 
  facet_row_name_list  :list[str]=[],
  legend_name          :str='', 
  x_is_log             :bool=False , 
  y_is_log             :bool=False, 
  row_unit_size        :int =400, 
  title                :str='Title',
  png_path             :str='graph.png', 
  png_w_h              :list[int]=[400,600],
  z_min_val            =None,
  z_max_val            =None,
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

  Reterns
  ----------
  None
  
  """
  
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
  y_title       = '<< Y tile:' + str(facet_row_name_list[0]) + '>>' if len(facet_row_name_list)==1 else '<< Y tile >>',
  x_title       = '[[ X tile:' + str(facet_col_name_list[0]) + ']]' if len(facet_col_name_list)==1 else '[[ X tile ]]',
  
  row_titles_head    = str(facet_row_name_list[0])+"=" if len(facet_row_name_list)==1 else ''
  column_titles_head = str(facet_col_name_list[0])+"=" if len(facet_col_name_list)==1 else ''
  
  #-- generate multi-plot(canvas)
  fig = make_subplots(rows          = len(facet_row_list),
                      cols          = len(facet_col_list),
                      row_titles    = list(map(lambda x: "["+ row_titles_head    + str(x) + "]", facet_row_list)),      #-- < convert to string >
                      column_titles = list(map(lambda x: "<"+ column_titles_head + str(x) + ">", facet_col_list)),      #-- < convert to string >
                      row_heights   = [row_unit_size] * len(facet_row_list),
                     )
                       
                       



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
  df_plot['_legend'] = df_plot[legend_name].astype(str)  #-- convert to string
  n_legends=len(sorted(df_plot['_legend'].unique()))
  colors = _get_colorpalette('hls', n_legends)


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

      
      # graph (legend:凡例の数だけ重ね書き)

      
      ii=0
      for ll in sorted(df['_legend'].unique()):
        dff=df[df['_legend'] == ll]
        legend_label = legend_name + ":" + ll
        show_legend = ll not in used_legends  # 最初だけ True

        if z_name:
          fig.add_trace(go.Heatmap(x=dff[x_name], y=dff[y_name], z=dff[z_name], colorscale = 'Jet', zmin=z_min, zmax=z_max), row=row,col=col)
        else:
          fig.add_trace(go.Scatter(x=dff[x_name], y=dff[y_name], legendgroup=ll, name=legend_label, showlegend=show_legend, mode='markers', marker={'size':4, 'color':colors[ii]}), row=row,col=col)

        used_legends.add(ll)
        ii=ii+1
        

      # aligment X/Y scale, log
      if z_name:
          fig.update_xaxes(type='category', categoryorder='array', categoryarray=x_order)
          fig.update_yaxes(type='category', categoryorder='array', categoryarray=y_order)
      else:
        if (x_is_log):
          fig.update_xaxes(type='log', row=row, col=col)
        elif ( (x_min is not None) &  (x_max is not None)):
          fig.update_xaxes(range=[x_min, x_max], row=row ,col=col)
        
        if (y_is_log):        
          fig.update_yaxes(type='log', row=row, col=col)
        elif ( (y_min is not None) &  (y_max is not None)):
          fig.update_yaxes(range=[y_min, y_max], row=row ,col=col)



      

      # title
      fig.update_xaxes(title_text=x_name, row=row, col=col)
      fig.update_yaxes(title_text=y_name, row=row, col=col)

      

  #------------------------------------------------------------------------------------    
  # top
  #------------------------------------------------------------------------------------    
  # タイトル(全体)
 
  fig.update_layout(
      title=dict(text =''.join(title), xref='paper', yref='paper'),
  )
              
    
  
  
  # PNG出力

  fig.write_image(png_path, width=png_w_h[0], height=png_w_h[1])
    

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
  
