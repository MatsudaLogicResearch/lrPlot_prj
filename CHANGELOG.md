# CHANGELOG

## [1.4.3] 2026-12-30

- 修正：X・Y が文字列の列（カテゴリ）のとき、1.4.2 で TypeError になっていた
- 変更：散布図の文字列の軸は、df_plot 全体のカテゴリを並べ替えた全タイル共通の順にし、両端に 0.5 カテゴリ分の余白を付ける（axis_margin=0 なら余白なし）。並びは文字列の順（"10" は "9" より前）
- 変更：日時など、数値でも文字列でもない軸は 1.4.1 と同じく余白を付けない

## [1.4.2] 2026-12-30

- 追加：f_gen_plot_png に axis_margin（線形軸の両端の余白、データの幅に対する割合、既定 0.05）を加えた。端のマーカが枠で切れなくなる
- 変更：既定で余白が付くため、散布図の見た目が 1.4.1 と変わる。axis_margin=0 で 1.4.1 と同じ

## [1.4.1] 2026-12-30

- 1.4.1.a01・a02 をまとめた正式版（marker_size の追加、df_plot を書き換えない、入口で空の指定を止める）。詳細は a01・a02 の項を参照

## [1.4.1.a02] 2026-12-30

- 修正：f_gen_plot_png が呼び出し元の df_plot に _legend 列を書き込んでいた
- 修正：既定引数に list を使っていた（facet_col_name_list・facet_row_name_list・png_w_h の既定値を None にした。省略したときの動きは同じ）
- 変更：df_plot が 0 行のとき、facet の指定が空のときは、入口で ValueError を出して止める（matplotlib の分かりにくいエラーで止まっていた）
- 追加：examples/xytile_check.py（上の 3 点を確かめる）

## [1.4.1.a01] 2026-12-30

- 追加：f_gen_plot_png に marker_size（散布図の点の大きさ、面積 [pt²]、既定 8）を加えた。指定しなければ 1.4.0 と同じ

## [1.4.0] 2026-12-29

- 1.4.0.a01・a02 をまとめた正式版。plot_xytile 1.3.1 からの変更は a01・a02 の項を参照

## [1.4.0.a02] 2026-12-29

- 変更：描画を plotly＋kaleido から matplotlib に置き換えた（ブラウザを使わない）。引数と呼び方は変えていない。見た目（フォント・目盛りなど）は変わる
- 変更：依存から plotly・kaleido を外し、matplotlib を加えた
- 変更：凡例の色を値ごとに固定した（タイルによって色がずれない）
- 修正：ヒートマップで数値のカテゴリ（2.0 と 2 など）が別の列になり、空の列ができていた
- 修正：ヒートマップのカラーバーが凡例の値ごとに重ねて描かれていた。右側に 1 本だけにした
- 変更：ヒートマップのカテゴリが 10 個を超えるときは目盛りを間引く
- 追加：examples/xytile_bench.py（10 万行の時間を測る）

## [1.4.0.a01] 2026-12-29

- 変更：パッケージ名を plot_xytile から lrPlot に改めた（`import lrPlot.xytile as xytile`）
- 変更：setup.py を pyproject.toml に置き換え、リポジトリ直下を pip パッケージにした
- 変更：依存を plotly 5.24.1・kaleido 0.2.1 に固定した（Chrome を使わずに PNG を書き出すため）
- 変更：ライセンスを LogicResearch 公開ライセンス 1.0 にした
- 削除：console_scripts の `plot_xytile` コマンド（起動できなかった）。代わりに `python -m lrPlot`
- 削除：依存から argparse（標準ライブラリ）
- 削除：コメントアウトしていたコード
- 追加：examples/xytile_demo.py

BREAKING CHANGE：import を書き換える必要がある。旧版は `pip uninstall plot_xytile` で外す。

## 1.3.1 以前

plot_xytile として配布していた（このリポジトリには履歴を含めない）。
