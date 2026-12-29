# lrPlot

pandas の DataFrame から、タイル状（facet）に並べたグラフを PNG で出す Python ライブラリ。

## インストール

```
pip install "lrPlot @ git+https://github.com/MatsudaLogicResearch/lrPlot_prj.git@1.4.0.a02"
```

## 使い方

```python
import lrPlot.xytile as xytile

xytile.f_gen_plot_png(df, "load", "delay",
                      facet_col_name_list=["corner"], facet_row_name_list=["temp"],
                      legend_name="vdd", x_is_log=True,
                      title="scatter", png_path="scatter.png", png_w_h=[1200, 1000])
```

- `z_axis_name` を指定するとヒートマップになる
- 引数の一覧は `python -m lrPlot` で表示できる
- 動く例：`examples/xytile_demo.py`（`python3 -m examples.xytile_demo` で `examples/out/` に PNG を 2 枚出す）
- 時間を測る例：`python3 -m examples.xytile_bench [出力先] [行数]`（既定は 10 万行）

## lrPymRPC 経由で使う

server 側に入れるパッケージは、呼び出し側の `req_pip.txt` に書く。lrPlot が使わないパッケージ（例：pandarallel）は lrPlot の依存に入っていないので、同じファイルに並べて書く。

```
lrPlot @ git+https://github.com/MatsudaLogicResearch/lrPlot_prj.git@1.4.0.a02
```

## 描画

PNG は matplotlib で描く（ブラウザは使わない）。ネットワークの無い環境でも動く。10 万行の表でも、散布図・ヒートマップそれぞれ 1 秒以内に出せた（`examples/xytile_bench.py`）。

## 旧名 plot_xytile からの移行

1.3.1 までは `plot_xytile` という名前で配布していた。

- import を `import plot_xytile.plot_xytile as xytile` から `import lrPlot.xytile as xytile` に書き換える（呼び方は同じ）
- 旧版を入れた環境では `pip uninstall plot_xytile` で外す

## ライセンス

LogicResearch 公開ライセンス 1.0（`LICENSE` を参照）。
