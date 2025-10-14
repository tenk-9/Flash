from typing import List
import numpy as np

from .hierarchies import Hierarchies

class Node:
    """
    一般化変換のLatticeの要素となるNodeクラス
    - Lattice
        - **List of Nodes**
        - Hierarchies
    
    attributes:
        generalization_tuple (tuple): 各準識別子の一般化レベルを定義するtuple (例: (0,1,2) )
        height (int): Node高さ、各準識別子の一般化レベルの和
        tagged (bool): 探索アルゴリズムによってk匿名性の確認が行われたか否かを表すbool
        criterion (tuple): ノードの優先度指標を表すベクトル note: self.calculate_criterion() is called in Lattice.__init__()
    
    example:
        node = Lattice[(0,1,2)]
        node.generalization_tuple >> (0,1,2)
        node.height >> 3
        node.criterion >> (3, 0.5, 0.4666)
        node.get_upper_neighbor_index(hierarchies) >> [(0,1,3), (0,2,2), (1,1,2)]
        node.get_lower_neighbor_index(hierarchies) >> [(0,1,1), (0,0,2)]
    """

    def __init__(self, generalization_tuple: tuple):
        self.generalization_tuple: tuple = generalization_tuple
        self.height: int = sum(generalization_tuple)
        self.tagged: bool = False
        self.k_ano: bool = False
        self.criterion: tuple = (
            None,
            None,
            None,
        )  # (c1,c2,c3). NOTE: self.calculate_criterion() should be called to set criterion value

    def calculate_criterion(self, hierarchies: "Hierarchies") -> None:
        """
        ノードの優先度指標を計算する
        detail: section 5-B in the paper
        """
        # 一般化レベルの高さ
        c1 = self.height
        # 各quasi-identifierの高さの割合の平均
        c2 = np.average(
            [
                height / hierarchies[j].max_generalization_level
                for j, height in enumerate(self.generalization_tuple)
            ]
        )
        # どれほどquasi-identifierの多様性が残っているか
        c3 = 1 - np.average(
            [
                hierarchies[j].get_distinct_labels(height)
                / hierarchies[j].get_distinct_labels(0)
                for j, height in enumerate(self.generalization_tuple)
            ]
        )
        self.criterion = (c1, float(c2), float(c3))

    def get_upper_neighbor_index(self, hierarchies: Hierarchies) -> List[tuple]:
        """
        このノードに隣接した上側nodeのgeneralizationタプルをリストで返す
        args:
            hierarchies: Hierarchies インスタンス
        return:
            List[tuple]: list of upper-child nodes' generalization tuples
        """
        children = []
        for i in range(len(self.generalization_tuple)):
            child = list(self.generalization_tuple)
            child[i] += 1
            if all(
                child[j] <= hierarchies[j].max_generalization_level
                for j in range(len(self.generalization_tuple))
            ):
                children.append(tuple(child))
        return children
    
    def get_lower_neighbor_index(self, hierarchies: Hierarchies) -> List[tuple]:
        """
        このノードに隣接した下側nodeのgeneralizationタプルをリストで返す
        args:
            hierarchies: Hierarchies インスタンス
        return:
            List[tuple]: list of lower-child nodes' generalization tuples
        """
        children = []
        for i in range(len(self.generalization_tuple)):
            child = list(self.generalization_tuple)
            child[i] -= 1
            if all(
                child[j] >= 0 and child[j] <= hierarchies[j].max_generalization_level
                for j in range(len(self.generalization_tuple))
            ):
                children.append(tuple(child))
        return children

    def tag(self) -> None:
        """
        確認済みNodeとしてマークする
        """
        self.tagged = True

    def check_as_k_ano(self) -> None:
        """
        k匿名なNodeとしてマークする
        """
        self.k_ano = True

    def __le__(self, other):
        """大小比較の定義、criterionで比較"""
        ## le metric in paper
        # iff = (
        #     (  # c1<c1
        #         self.criterion[0] < other.criterion[0]
        #     )
        #     or (
        #         # c1==c1 and c2<c2
        #         self.criterion[0] == other.criterion[0]
        #         and self.criterion[1] < other.criterion[1]
        #     )
        #     or (
        #         # c1==c1 and c2==c2 and c3<=c3
        #         self.criterion[0] == other.criterion[0]
        #         and self.criterion[1] == other.criterion[1]
        #         and self.criterion[2] <= other.criterion[2]
        #     )
        # )

        # same as above
        iff = self.criterion <= other.criterion
        return iff

    def __lt__(self, other):
        """PriorityQueueでの比較用, criterionで比較"""
        return self.criterion < other.criterion
    
    def __str__(self):
        """
        Node の情報を文字列で返す
        """
        gen_str = f"generalization={self.generalization_tuple}"
        height_str = f"height={self.height}"
        criterion_str = (
            f"criterion=({', '.join(f'{c:.4f}' if isinstance(c, float) else str(c) for c in self.criterion)})"
            if any(c is not None for c in self.criterion)
            else "criterion=None"
        )
        flags = []
        if self.tagged:
            flags.append("tagged")
        if self.k_ano:
            flags.append("k-anonymous")
        flag_str = f"[{', '.join(flags)}]" if flags else ""

        return f"Node({gen_str}, {height_str}, {criterion_str}) {flag_str}"
    
    def __repr__(self):
        """
        Node infomation in repr
        """
        return f"Node{self.generalization_tuple}"