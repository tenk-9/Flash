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
        self.max_height: int = sum([h.max_generalization_level for h in self.hierarchies])

        # Lattice本体を初期化
        self.lattice = np.full(self.shape, fill_value=None, dtype=object)
        for g_tuple in np.ndindex(self.shape):
            # Nodeクラスを配置していく
            self.lattice[g_tuple] = Node(g_tuple)
            self.lattice[g_tuple].calculate_criterion(self.hierarchies)
        
        self.top = self.lattice[tuple([dim - 1 for dim in self.shape])]

    def __getitem__(self, key: tuple) -> Node:
        return self.lattice[key]

    def get_nodes_at_height(self, height: int) -> List[Node]:
        """
        高さheightのノードをすべて取得する
        param height: 取得したいノードの高さ
        return: 高さheightのノードのリスト
        """
        nodes = []
        tar_node_idx = []

        # height個のitemをn個に分配する
        dim = len(self.shape)
        for bars in itertools.combinations(range(height + dim - 1), dim - 1):
            seps = [-1] + list(bars) + [height + dim - 1]  # 区切りの位置
            coordinate = tuple(seps[i + 1] - seps[i] - 1 for i in range(dim)) # 各次元に分配される数 -> Nodeの座標
            # 一般化変換で定義された範囲を逸脱していなければ、候補に追加
            if all(coordinate[i] < self.shape[i] for i in range(dim)):
                tar_node_idx.append(coordinate)
        nodes = [self[idx] for idx in tar_node_idx]

        return nodes
