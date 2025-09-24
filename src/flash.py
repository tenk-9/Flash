from typing import List
import queue
from node import Node
from lattice import Lattice
import df_operations
import pandas as pd


class Flash:
    # メンバ関数たちは純粋関数ではないが、論文の疑似コードと対応をとるためなので、許してください…

    def __init__(self, lattice: Lattice):
        self.lattice = lattice
        self.k = 5  # TODO: ここをちゃんと引数でとる

    def run(self):
        heap = queue.PriorityQueue()  # FIXME: 深いNodeと浅いNodeのどっちが優先される？
        heap_optims = (
            queue.PriorityQueue()
        )  # FIXME: 深いNodeと浅いNodeのどっちが優先される？

        # bottom-upな幅探索
        for bottom_level in range(self.lattice.max_height + 1):
            for node in self.lattice.get_nodes_at_height(bottom_level):
                if not node.tagged:
                    # 深さ優先にpathを探索
                    path = self.find_path(node)
                    # pathについて二分探でk-匿名性を確認、満たさないnodeはheapに入る
                    self.check_path(path, heap, heap_optims)

                    # heapに入ったnode(k-匿名性を満たさない)について、その一段上のnodeを始点とする縦のpathを探索
                    while not heap.empty():
                        node = heap.get()
                        if not node.tagged:
                            child_idx = node.getchildrenidx(self.lattice.hierarchies)
                            child_nodes = [self.lattice[idx] for idx in child_idx]
                            for child in child_nodes:
                                if not child.tagged:
                                    path = self.find_path(child)
                                    self.check_path(path, heap, heap_optims)

    def find_path(self, start_node: Node) -> List[Node]:
        """
        start_nodeを始点とする、TOPノードへのパスを構築
        criterion等は考慮せず貪欲にやっていく
        param:
            start_node: 始点のNodeクラス
        return:
            Pathを構築するNodeのリスト
        """
        path = []
        node = start_node

        while node != self.lattice.top:
            path.append(node)
            child_idx = node.getchildrenidx(self.lattice.hierarchies)
            child_nodes = [self.lattice[idx] for idx in child_idx]
            for child in child_nodes:
                if not child.tagged:
                    node = child
                    break

        return path

    def check_path(
        self,
        path: List[Node],
        heap: queue.PriorityQueue,
        heap_optims: queue.PriorityQueue,
    ) -> None:
        """
        pathについて二分探する
        k匿名を満たすNodeは最良ノードの候補としてheap_optimsにメモしておく
        """
        low, high = 0, len(path) - 1
        optim: Node = path[0]  # init.

        while low <= high:
            mid = (low + high) // 2
            node = path[mid]

            # generalized_df = df_operations.generalize(df, node.generalization_tuple)
            # if df_operations.is_k_anonymus(generalized_df, k):
            #     # k匿名なら、タグ付けして最良候補としてメモ
            #     node.tag()
            #     optim = node
            #     high = mid - 1
            # else:
            #     # k匿名でないなら、探索候補のheapにメモ
            #     heap.put(node)
            #     low = mid + 1

        # 当該path内の最良ノードをグローバルなoptimum_heapに追加
        heap_optims.put(optim)

    def _generalize(
        self, raw_df: pd.DataFrame, generalization_tuple: tuple
    ) -> pd.DataFrame:
        """
        tupleからgeneralizationのdictを構築して、generalizeする
        """
        hierarchies = self.lattice.hierarchies
        # TODO: ここを書く
        ## intにマッピングするのは、とりあえずおいておいて、今までのdf_operationでうまくいくように
        ## tupleから、今まで使っていたhierarchyの辞書を構築できるように
