from pathlib import Path
from typing import List, Any
import pandas as pd


class Hierarchies:
    """
    [i]にi番目の準識別子のHierarchyを格納
    generatorで各Hierarchyにアクセスできる
    .apply_mapping(df)でdfの当該列をintにmapping
    """

    def __init__(self, hierarchy_csv_paths: List[Path]):
        """
        init Hierarchies from list of csv paths
        param hierarchy_csv_paths: list of paths to hierarchy csv files
            hierarchy csv file should be in the format like:
                United-States;North America;*
                Cambodia;Asia;*
                England;Europe;*
                Puerto-Rico;North America;*
                ...
        """
        self.hierarchies = {}  # {label: Hierarchy}
        # read csv files for each path
        for path in hierarchy_csv_paths:
            label = path.stem.split("_")[
                -1
            ]  # adult_hierarchy_marital-status.csv -> marital-status
            self.hierarchies[label] = Hierarchy(path, label)

    def __getitem__(self, key: int) -> "Hierarchy":
        return list(self.hierarchies.values())[key]

    # def __getitem__(self, label: str) -> "Hierarchy":
    #     return self.hierarchies[label]

    def __iter__(self):
        for hierarchy in self.hierarchies.values():
            yield hierarchy

    def __len__(self):
        return len(self.hierarchies)

    def apply_mapping(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        各hierarchyのint_mappingをdf全体に適用する
        hierarchyに定義されていない列はそのまま

        param: df: 変換前のdataframe
        return: int_mapping適用後のdf
        """
        for hierarchy in self:
            print(hierarchy.label)

            # FIXME: ここの変換を実装 -> adultで動くかどうかテスト

        return df


class Hierarchy:
    """
    準識別子の一般化階層を表すクラス
    .max_generalization_levelで最大の一般化レベルを取得可能
    .get_distinct_labels(level)でそのレベルのdistinctな値の数を取得可能
    __getitem__(level)で変換テーブルにアクセス可能
    """

    def __init__(self, hierarchy_csv_path: Path, label: str) -> None:
        """
        init Hierarchy from csv path
        param hierarchy_csv_path: path to hierarchy csv file
            hierarchy csv file should be in the format like:
                United-States;North America;*
                Cambodia;Asia;*
                England;Europe;*
                Puerto-Rico;North America;*
                ...
        """
        self.label = label
        self.hierarchy_df = pd.read_csv(hierarchy_csv_path, sep=";", header=None)
        self.hierarchy_df_int, self.int_mapping = self._dataframe_to_int(
            self.hierarchy_df
        )
        self.hierarchy_dict = self._build_dict_hierarchy(self.hierarchy_df)
        self.max_generalization_level = self.hierarchy_df.shape[1] - 1
        self.distinct_counts = [
            self.hierarchy_df[i].nunique()
            for i in range(self.max_generalization_level + 1)
        ]

    def _dataframe_to_int(self, df: pd.DataFrame) -> tuple[pd.DataFrame, Any]:
        """
        convert dataframe values to globally unique integers
        param df: input dataframe
        return: dataframe with integer values like:
               0  1  2
            0  0  7  9
            1  1  8  9
            2  2  8  9
            3  3  8  9
            4  4  8  9
            5  5  8  9
            6  6  7  9
        """
        df_int = df.copy()
        stacked = df_int.T.stack()  # 列方向に連続になるように変換
        codes, uniques = pd.factorize(stacked)  # 一意なintにマッピング
        df_int = pd.Series(codes, index=stacked.index).unstack().T

        int_mapping = dict(
            zip(df.iloc[:, 0], df_int.iloc[:, 0])
        )  # {value_in_df: mapped_int}

        return df_int, int_mapping

    def _build_dict_hierarchy(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        読み込んだcsvから、辞書形式のhierarchyを構築する

        """
        hierarchy_df = pd.DataFrame(
            columns=["child", "child_level", "parent", "parent_level"]
        )
        for child_col in range(df.shape[1] - 1):
            for parent_col in range(child_col + 1, df.shape[1]):
                csvf = df.iloc[:, [child_col, parent_col]]
                csvf = csvf.drop_duplicates()
                append_df = pd.DataFrame(csvf.values, columns=["child", "parent"])
                append_df["child_level"] = child_col
                append_df["parent_level"] = parent_col
                hierarchy_df = pd.concat([hierarchy_df, append_df], ignore_index=True)

        return hierarchy_df

    def get_distinct_labels(self, level: int) -> int:
        """
        指定された一般化レベルにおけるdistinctな値の数を取得
        """
        return self.distinct_counts[level]

    def __getitem__(self, key):
        return self.hierarchy_df_int[key]
