import pandas as pd
import itertools
from typing import List
import numpy as np


from node import Node
from utils import vprint
from hierarchies import Hierarchies


class Lattice:
    """
    一般化変換のLatticeを表すクラス
    準識別子がn個のとき、n次元の配列にNodeを格納する
    e.g. 準識別子が3つのとき、3次元配列の各要素が該当する一般化変換のNodeとなる。(0,2,5)であれば、一つ目の準識別子の一般化レベルが0, 2つ目は2, 3つ目は5。

    Attributes:
        hierarchies (Hierarchies): 各準識別子の一般化階層の定義
        shape (tuple): Latticeの形状（各次元は対応する準識別子の最大一般化レベル+1）
        max_height (int): Latticeの最大高さ（全準識別子の最大一般化レベルの合計）
        lattice (np.ndarray): Node オブジェクトを格納する多次元配列
        top (Node): Lattice の最上位ノード（全ての準識別子が最大レベルで一般化された状態）

    Example:
        # 3つの準識別子を持つLatticeを作成
        hierarchies = Hierarchies(["hierarchy_0.csv", "hierarchy_1.csv", "hierarchy_2.csv"])
        lattice = Lattice(hierarchies)

        ## latticeの情報にアクセス
        lattice.max_height >> 6
        lattice.top >> Node(1,2,3)
        lattice.get_nodes_at_height(2) >> Node(0,0,2), Node(0,2,0), Node(1,0,1), Node(1,1,0), Node(0,1,1)

        # Nodeにアクセス
        node = lattice[(0,1,3)]
        node >> Node(0,1,3)
    """

    def __init__(self, hierarchies: Hierarchies) -> None:
        """
        Q: 準識別子のリスト
        """
        # 一般化階層の定義クラス
        self.hierarchies: Hierarchies = hierarchies
        # Latticeの形状
        self.shape: tuple = tuple(
            [hierarchy.max_generalization_level + 1 for hierarchy in self.hierarchies]
        )
        self.max_height: int = sum(
            [h.max_generalization_level for h in self.hierarchies]
        )

        # Lattice本体を初期化
        self.lattice = np.full(self.shape, fill_value=None, dtype=object)
        for g_tuple in np.ndindex(self.shape):
            # Nodeクラスを配置していく
            self.lattice[g_tuple] = Node(g_tuple)
            self.lattice[g_tuple].calculate_criterion(self.hierarchies)

        self.top = self.lattice[tuple([dim - 1 for dim in self.shape])]

    def __getitem__(self, key: tuple) -> Node:
        """
        指定した一般化変換に対応するNodeを返す
        Args:
            key (tuple): 準識別子の一般化変換を表すtuple。準識別子の順番はHierarchiesのインスタンス生成時に指定した順番に依存する。
        return:
            Node: 指定した一般化レベルのNodeクラスインスタンス
        """
        return self.lattice[key]

    def get_nodes_at_height(self, height: int) -> List[Node]:
        """
        高さheightのノードをすべて取得する
        Args
            height: 取得したいノードの高さ
        return:
            List[Node]: 高さheightのノードのリスト
        """
        nodes = []
        tar_node_idx = []

        # height個のitemをn個に分配する
        dim = len(self.shape)
        for bars in itertools.combinations(range(height + dim - 1), dim - 1):
            seps = [-1] + list(bars) + [height + dim - 1]  # 区切りの位置
            coordinate = tuple(
                seps[i + 1] - seps[i] - 1 for i in range(dim)
            )  # 各次元に分配される数 -> Nodeの座標
            # 一般化変換で定義された範囲を逸脱していなければ、候補に追加
            if all(coordinate[i] < self.shape[i] for i in range(dim)):
                tar_node_idx.append(coordinate)
        nodes = [self[idx] for idx in tar_node_idx]

        return nodes
