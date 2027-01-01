# CHANGELOG

## [1.5.0] 2027-01-01

- 1.5.0.a01・a02 をまとめた正式版（タイルの多段化、PNG の大きさの自動化）。詳細は a01・a02 の項を参照
- 変更：examples/xytile_demo.py を最新の書き方にした（row_unit_size で大きさを決める、多段のタイルと by_col1 の例を追加）
- 整理：README と examples/req_pip.txt から版番号を外した（TAG なしで main の最新が入る。版を固定するときは末尾に @TAG名）

## [1.5.0.a02] 2027-01-01

- 追加：png_w_h を渡さず row_unit_size を渡したとき、PNG の大きさをタイル数から自動で決める（幅 ＝ row_unit_size ×（横のタイル数 ＋ 外側の見出しの列数 × 0.08）、高さも同様）。row_unit_size はタイル 1 枚の一辺 [px]
- 変更：row_unit_size の既定を 400 から None にした（1.4.3 までは lrPlot の中で使っていなかった）。png_w_h を渡したときは今まで通りそのとおり、どちらも渡さないときは今まで通り 400 × 600
- 変更：row_unit_size が 0 以下なら ValueError で止める

## [1.5.0.a01] 2027-01-01

- 追加：facet_col_name_list / facet_row_name_list に list の list（多段）を渡せるようにした。[0] が外側、最後の段がグラフ側。タイルは全段の組み合わせで並べ、データの無い組み合わせは空のタイルにする。外側の段の見出しは、同じ値のタイルにまたがって描く
- 追加：x_axis_name / y_axis_name / z_axis_name に by_colN / by_rowN（N は段の番号、0 が外側）を指定できるようにした。by_col / by_row は by_col0 / by_row0 と同じ
- 変更：列名を 2 つ以上書いた段を X・Y・Z のどれも使わないとき、ValueError で止める（1.4.3 までは止まらず、同じグラフを並べていた）
- 変更：by_col / by_row が、列名を 1 つだけ書いた段（値で分ける段）を指すとき、ValueError で止める
- 1 段の書き方（["corner"]）はそのまま使える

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
