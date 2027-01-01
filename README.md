# lrPlot

pandas の DataFrame から、タイル状（facet）に並べたグラフを PNG で出す Python ライブラリ。

## インストール

```
pip install "lrPlot @ git+https://github.com/MatsudaLogicResearch/lrPlot_prj.git@1.4.0"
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

### タイルを多段に分ける（1.5.0 から）

`facet_col_name_list` / `facet_row_name_list` に list の list を渡すと、タイルを何段にも分けられる。`[0]` が外側、最後の段がグラフ側。タイルは全段の組み合わせで並び、データの無い組み合わせは空のタイルになる。

```python
#-- 横：corner の中に temp（見出しは上段 corner、下段 temp の 2 段）
xytile.f_gen_plot_png(df, "load", "delay",
                      facet_col_name_list=[["corner"], ["temp"]], facet_row_name_list=[["vdd"]],
                      legend_name="vdd", png_path="multi.png", png_w_h=[2400, 900])
```

- 段に列名を 1 つ書くと、その列の値ごとにタイルを分ける
- 段に列名を 2 つ以上書くと、列名そのものがタイルになる。X・Y・Z のどれかで `by_colN` / `by_rowN`（N は段の番号、0 が外側）を指定して、その列を軸に使う。`by_col` / `by_row` は `by_col0` / `by_row0` と同じ

```python
#-- 横：corner の中に delay / delay_x2（Y はタイルごとにその列）
xytile.f_gen_plot_png(df, "load", "by_col1",
                      facet_col_name_list=[["corner"], ["delay", "delay_x2"]], facet_row_name_list=[["temp"]],
                      legend_name="vdd", png_path="by_col1.png", png_w_h=[1800, 1000])
```

- 1 段だけなら、今までの `["corner"]` の書き方のままでよい

### PNG の大きさ（1.5.0 から）

| 渡したもの | PNG の大きさ |
|---|---|
| `png_w_h` | そのとおり（`row_unit_size` も渡していても `png_w_h` が優先） |
| `row_unit_size` だけ | タイル数から自動：幅 ＝ `row_unit_size` ×（横のタイル数 ＋ 外側の見出しの列数 × 0.08）、高さも同様 |
| どちらも無し | 400 × 600 |

`row_unit_size` はタイル 1 枚の一辺 [px]。タイルの数や段の数が変わっても、タイル 1 枚の大きさがほぼ同じになる。全体の題名・凡例・軸のラベルの分は足さない。

```python
xytile.f_gen_plot_png(df, "load", "delay",
                      facet_col_name_list=[["corner"], ["temp"]], facet_row_name_list=[["vdd"]],
                      legend_name="vdd", png_path="multi.png", row_unit_size=400)
```
- 列名を 2 つ以上書いた段を X・Y・Z のどれも使わないときは、`ValueError` で止まる（同じグラフが並ぶだけになるため）
- 引数の一覧は `python -m lrPlot` で表示できる
- 動く例：`examples/xytile_demo.py`（`python3 -m examples.xytile_demo` で `examples/out/` に PNG を 2 枚出す）
- 時間を測る例：`python3 -m examples.xytile_bench [出力先] [行数]`（既定は 10 万行）

## lrPymRPC 経由で使う

server 側に入れるパッケージは、呼び出し側の `req_pip.txt` に書く。lrPlot が使わないパッケージ（例：pandarallel）は lrPlot の依存に入っていないので、同じファイルに並べて書く。

```
lrPlot @ git+https://github.com/MatsudaLogicResearch/lrPlot_prj.git@1.4.0
```

## 描画

PNG は matplotlib で描く（ブラウザは使わない）。ネットワークの無い環境でも動く。10 万行の表でも、散布図・ヒートマップそれぞれ 1 秒以内に出せた（`examples/xytile_bench.py`）。

## 旧名 plot_xytile からの移行

1.3.1 までは `plot_xytile` という名前で配布していた。

- import を `import plot_xytile.plot_xytile as xytile` から `import lrPlot.xytile as xytile` に書き換える（呼び方は同じ）
- 旧版を入れた環境では `pip uninstall plot_xytile` で外す

## ライセンス

LogicResearch 公開ライセンス 1.0（`LICENSE` を参照）。
