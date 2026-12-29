# CHANGELOG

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
