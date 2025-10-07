from typing import List
import numpy as np

from hierarchies import Hierarchies
# class Node:
#     """
#     一般化変換のLatticeを構築するNodeクラス
#     height: Nodeの一般化レベルの高さ
#     generalization: 一般化の定義を保持する辞書
#     from_nodes: このノードに至るエッジを持つノードのリスト
#     to_nodes: このノードから出るエッジを持つノードのリスト

#     generalization should be:
#     [
#         ("dim1", level1),
#         ("dim2", level2),
#         ...
#         ("dimN", levelN)
#     ]
#     """

#     def __init__(self, generalization: List[tuple], **kwargs):
#         self.height: int
#         self.generalization: List[tuple] = generalization  # [(column, level), ...]
#         self.from_nodes: list["Node"] = []
#         self.to_nodes: list["Node"] = []
#         self.marked: bool = False
#         self.deleted: bool = False
#         self.graph_gen_parents: list["Node"] = []

#         # init height
#         self.height = sum([tup[1] for tup in self.generalization])

#     def is_root(self) -> bool:
#         """
#         このノードがルートノードかどうかを確認する
#         return: True if this node is root, False otherwise
#         """
#         return len(self.from_nodes) == 0

#     def is_marked(self) -> bool:
#         """
#         k匿名性を満たすNodeとしてマークされているかを確認
#         """
#         return self.marked

#     def mark(self) -> None:
#         """
#         k匿名性を満たすNodeとしてマークする
#         """
#         self.marked = True

#     def add_dst_node(self, dst: "Node") -> None:
#         """
#         遷移先のノードを追加する
#         param dst: toノード
#         """
#         self.to_nodes.append(dst)

#     def add_src_node(self, src: "Node") -> None:
#         """
#         遷移元のノードを追加する
#         param src: fromノード
#         """
#         self.from_nodes.append(src)

#     def add_inclement_parent(self, parent: List["Node"]) -> None:
#         """
#         一般化レベルが上がる親ノードを追加する
#         param parent: 親ノード
#         """
#         self.graph_gen_parents.extend(parent)

#     def __lt__(self, other):
#         """PriorityQueueでの比較用, heightで比較"""
#         return self.height < other.height

#     def delete(self) -> None:
#         """
#         このノードを削除する
#         """
#         self.deleted = True
#         for dst_node in self.to_nodes:
#             dst_node.from_nodes.remove(self)

#     def __hash__(self):
#         """
#         Nodeオブジェクトのハッシュ値をgeneralization辞書の内容に基づいて定義
#         辞書はハッシュ不可能なので、タプルに変換してハッシュ値を計算
#         """
#         # 辞書のitemsをソートしてタプルに変換することで、キーの順序が異なっても同じハッシュ値になるようにする
#         return hash(frozenset(self.generalization.items()))


class Node:
    """
    一般化変換のLatticeの要素となるNodeクラス
    Lattice[a][b][c]には一般化変換(a,b,c)に対応するNodeクラスが格納される
    attributes:
        generalizationtuple: 一般化の定義を保持するタプル (例: (0,1,2) )
        height: Nodeの一般化レベルの高さ
        tagged: k匿名性を満たすNodeとしてマークされているかどうか
        criterion: ノードの優先度指標 (c1,c2,c3のタプル)
    functions:
        getchildrentuple(): 子ノードのgeneralizationタプルをリストで返す (例: [(0,1,3), (0,2,2), (1,1,2)])
        tag(): k匿名性を満たすNodeとしてマークする
        __le__(): PriorityQueueやでの比較用, self<=other -> True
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
        ノードの優先度指標を計算して設定する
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
        self.criterion = (c1, c2, c3)

    def get_upper_neighbor_index(self, hierarchies: Hierarchies) -> List[tuple]:
        """
        このノードの上側nodeのgeneralizationタプルをリストで返す
        return: list of upper-child nodes' generalization tuples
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
        このノードの下側nodeのgeneralizationタプルをリストで返す
        return: list of lower-child nodes' generalization tuples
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