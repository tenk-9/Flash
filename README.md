# Flash - Python Implementation

k-匿名化アルゴリズム Flash のPython実装です。

## 概要
Flashは、データセットのk-匿名性を担保しつつ、情報損失を最小化する最適な一般化変換を効率的に探索するアルゴリズムです。Bottom-upな探索と予測的剪定（pruning）を組み合わせることで探索空間を削減し、k-匿名性を満たす最適解（情報損失が最小の一般化変換）を高速に発見します。

### Incognitoとの違い
- **Incognito**: k-匿名性を満たす**すべての**一般化変換を列挙
- **Flash**: k-匿名性を満たす**最適な**一般化変換を1つ発見（情報損失が最小）

Flashは最適化問題として扱うため、多数の解から選択する必要がなく、実用的な匿名化処理に適しています。

### 参考文献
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
usage: main.py [-h] [--dataset DATASET] [--k K] [--q_cols Q_COLS [Q_COLS ...]] [--verbose] [--dropna]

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

## アルゴリズムについて

Flashアルゴリズムは以下の戦略で効率的に最適解を探索します：

1. **Bottom-up探索**: 情報損失が少ない（一般化レベルが低い）ノードから探索
2. **二分探索**: パス上で二分探索を行い、効率的にk-匿名性をチェック
3. **予測的剪定**: k-匿名性の単調性を利用して探索不要なノードをスキップ
   - あるノードがk-匿名性を満たす → その上位ノードも満たす
   - あるノードがk-匿名性を満たさない → その下位ノードも満たさない
4. **優先度指標（criterion）**: 情報損失を評価し、最適なノードを選択

詳細は論文を参照してください。
