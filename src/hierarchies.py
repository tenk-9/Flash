from pathlib import Path
from typing import List, Any
import pandas as pd


class Hierarchies:
    """
    各準識別子の一般化階層の定義を扱うクラス

    Attributes:
        hierarchies: 準識別子名をkey, Hierarchyをvalueとする辞書 i.e. {"age": Hierarchy(...), "country": Hierarchy(...)}
        col_names:   準識別子名のリスト i.e. list(self.hierarchies.keys())

    Note:
        - インデックスを用いてHierarchyを取得するとき、各準識別子のインデックスはインスタンス化時に指定したcsvのpathの順番に依存
        - 準識別子名はcsvのファイル名から自動抽出される i.e. adult_hierarchy_marital-status.csv -> marital-status

    examples:
        hierarchies = Hierarchies(["hierarchy_0.csv", "hierarchy_1.csv", "hierarchy_2.csv"])
        hierarchies[0] >> ( Hierarchy() instance defined by "hierarchy_0.csv" )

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
        self.col_names = list(self.hierarchies.keys())

    def __getitem__(self, key: int) -> "Hierarchy":
        return list(self.hierarchies.values())[key]

    def __iter__(self):
        for hierarchy in self.hierarchies.values():
            yield hierarchy

    def __len__(self):
        return len(self.hierarchies)


class Hierarchy:
    """
    単一の準識別子の一般化階層を表すクラス

    attiributes:
        label (str): 準識別子の名前
        hierarchy_df (pd.DataFrame): CSVから読み込んだ一般化階層のDataFrame
        hierarchy_df_int (pd.DataFrame): 一般化階層の値をintにマッピングしたもの（論文内で使用しているが、本実装では使用しない）
        hierarchy_dict: 一般化階層の変換DataFrame
        max_generalization_level: 当該準識別子の最大一般化レベル
        distinct_counts: 一般化レベルiにおけるユニークな値の数の配列

    examples:
        hierarchies = Hierarchies(["hierarchy_0.csv", "hierarchy_1.csv", "hierarchy_2.csv"])
        hierarchy = hierarchies[0]
        hierarchy.max_generalization_level >> 2
        hierarchy.get_distinct_labels(0) >> 100
        hierarchy.get_distinct_labels(1) >> 20
        hierarchy.get_distinct_labels(2) >> 1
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
        return: hierarchyを表現する辞書DataFrame
                                child child_level              parent parent_level
            0      Married-civ-spouse           0      spouse present            1
            1                Divorced           0  spouse not present            1
            ...
            7      Married-civ-spouse           0                   *            2
            ...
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

        Args:
        level (int): 一般化レベル（0から max_generalization_level まで）

        Returns:
            int: 指定されたレベルにおけるユニークな値の数
        """
        return self.distinct_counts[level]

    def __getitem__(self, key):
        return self.hierarchy_df_int[key]
