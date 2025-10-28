# Flash - Python Implementation

k-匿名化アルゴリズム Flash のPython実装です。

## 概要
Flashは、データセットのk-匿名性を担保しつつ、情報損失を最小化する最適な一般化変換を効率的に探索するアルゴリズムです。Bottom-upな探索と予測タグ付けを組み合わせることで、効率的にk-匿名性を満たす最適解（情報損失が最小の一般化変換）を探索します。

> [Kohlmayer, F., *et al.*, "Flash: Efficient, Stable and Optimal K-Anonymity." *In Proc. Privacy, Security, Risk and Trust and 2012 International Confernece on Social Computing*, 2012.](https://ieeexplore.ieee.org/document/6406297)

## セットアップ

### 1. Python環境の構築

#### uvを使う場合（推奨）
```bash
# uvのインストール（https://docs.astral.sh/uv/getting-started/installation/）
$ uv sync
```

#### condaを使う場合
```bash
# condaのインストール（https://docs.conda.io/projects/conda/en/latest/user-guide/install/）
$ conda env create -f conda_env.yaml
```

### 2. プログラムの実行

#### 基本的な使い方
```bash
$ uv run python main.py --k 10 --q_cols sex workclass marital-status
```

#### 出力先を指定する場合
```bash
$ uv run python main.py --k 10 --q_cols sex workclass marital-status --output my_result
```
結果は`my_result/`ディレクトリに保存されます。`--output`を省略した場合は、`result/result_sex_workclass_marital-status_k10_20250128_123456/`のような形式で自動生成されます。

#### 実行結果
実行すると、k-匿名性を満たす最適な一般化変換（最小情報損失）が発見されます。結果として、最適なNodeオブジェクトと、それに対応する一般化変換済みのDataFrameが返されます。

```
Flash result:
Best generalization found (k=10):
  [('sex', 0), ('workclass', 1), ('marital-status', 0)]
  Height: 1
  Criterion: (1, 0.33, 0.15)
```

#### コマンドラインオプション
```
usage: main.py [-h] [--dataset DATASET] [--k K] [--q_cols Q_COLS [Q_COLS ...]] [--verbose] [--dropna] [--output OUTPUT]

options:
  -h, --help            ヘルプを表示
  --dataset DATASET     使用するデータセット（デフォルト: 'adult'、現在は'adult'のみ対応）
  --k K                 k-匿名性のパラメータ（デフォルト: 10）
  --q_cols Q_COLS [Q_COLS ...]
                        一般化する準識別子のリスト（例: 'workclass', 'education'）
                        独自の一般化階層を使う場合は末尾に _ を付ける（例: 'workclass_'）
  --verbose             詳細な出力を有効化
  --dropna              NaNを含むレコードを削除
  --size_limit SIZE_LIMIT
                        デバッグ用: データセットのレコード数を制限
  --output OUTPUT       結果の出力先ディレクトリ。未指定の場合は準識別子名、k値、
                        タイムスタンプから自動生成（例: adult_sex_workclass_k10_20250128_123456）
```

## データと一般化階層について

### ディレクトリ構造
```
.
├── .data/
│   ├── .hierarchy/          # 標準の一般化階層定義
│   │   ├── adult_hierarchy_age.csv
│   │   ├── adult_hierarchy_workclass.csv
│   │   └── ...
│   ├── sex.txt              # 独自の一般化階層定義
│   └── workClass.txt
├── main.py
├── pyproject.toml
└── src/
    ├── flash.py
    ├── lattice.py
    ├── node.py
    ├── hierarchies.py
    └── ...
```

### 一般化階層の定義形式

#### 標準形式（`.data/.hierarchy/`内）
セミコロン区切りで、左から右へ一般化の段階を定義します。
```
Private;Non-Government;*
Self-emp-not-inc;Non-Government;*
Federal-gov;Government;*
Local-gov;Government;*
...
```

#### 独自形式（`.data/`直下）
タブのインデントで階層構造を表現します。
```
Work
    Working
        Individual
            Private
            ...
    Not_working
        Unemployed
            Without-pay
            ...
        outlier
            ?
```

### 独自の一般化階層を使う場合

**利用方法：**
```bash
# 準識別子名の末尾に _ を付けて指定
$ uv run python main.py --k 10 --q_cols sex_ workclass_
```
- 現在利用可能: `workclass_`, `sex_`

**新しい独自階層を追加する場合：**
1. `.data/`ディレクトリにファイルを配置
2. `src/utils.py`の`hierarchy_filepaths`に以下の形式で追加
   ```python
   columnName_: "./data/fileName"
   ```
