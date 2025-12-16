from typing import List
import queue
import time
from .node import Node
from .lattice import Lattice
from .hierarchies import Hierarchies
from . import df_operations
from .utils import vprint
import pandas as pd
import json
from pathlib import Path
from datetime import datetime


class Flash:
    """
    Flashアルゴリズムにより、情報損失の最も少ないk匿名性を満たす一般化変換を探索する
    Ref: https://ieeexplore.ieee.org/document/6406297

    example:
        hierarchies = Hierarchies(["hierarchy_0.csv", "hierarchy_1.csv", "hierarchy_2.csv"])
        lattice = Lattice(hierarchies)
        data = utils.fetch_dataset()

        flash = Flash(lattice, data, 10)
        flash.run() > Node(0,2,1)
    """

    # メンバ関数たちは純粋関数ではないが、論文の疑似コードと対応をとるためなので、許してください…

    def __init__(self, lattice: Lattice, raw_data: pd.DataFrame, k: int):
        self.lattice = lattice
        self.raw_data_df = raw_data
        self.k = k
        self.best_node = None
        self.check_count = 0

    def run(self):
        start_time = time.perf_counter()

        heap = queue.PriorityQueue()
        heap_optims = queue.PriorityQueue()

        # bottom-upな幅探索
        for bottom_level in range(self.lattice.max_height + 1):
            vprint(
                f"===============level: {bottom_level}, {len(self.lattice.get_nodes_at_height(bottom_level))}"
            )
            for node in self.lattice.get_nodes_at_height(bottom_level):
                if not node.tagged:
                    vprint(f"path from {node}")

                    # 深さ優先にpathを探索
                    path = self.find_path(node)
                    # pathについて二分探でk-匿名性を確認、満たさないnodeはheapに入る
                    self.check_path(path, heap, heap_optims)

                    # heapに入ったnode(k-匿名性を満たさない)について、その一段上のnodeを始点とする縦のpathを探索
                    while not heap.empty():
                        node = heap.get()
                        child_idx = node.get_upper_neighbor_index(
                            self.lattice.hierarchies
                        )
                        child_nodes = [self.lattice[idx] for idx in child_idx]
                        for child in child_nodes:
                            if not child.tagged:
                                path = self.find_path(child)
                                self.check_path(path, heap, heap_optims)
        if heap_optims.empty():
            raise Exception("No generalization satisfies this condition.")
        self.best_node = heap_optims.get()

        # memo execution time
        self.execution_time = time.perf_counter() - start_time

    def get_result(self) -> dict[Node, pd.DataFrame]:
        """
        実行結果を取得する
        return:
            dict: {最良の一般化変換を表すNode: 変換後のDataFrame}
        """
        if self.best_node is None:
            raise ValueError("Flash.run() should be called before get_result().")

        generalized_df = self._generalize(
            self.raw_data_df,
            self.lattice.hierarchies,
            self.best_node.generalization_tuple,
        )

        return {self.best_node: generalized_df}

    def find_path(self, start_node: Node) -> List[Node]:
        """
        start_nodeを始点として、untaggedなNodeから構成されるパスを作成
        TOPまでたどり着くか、上側の隣接Nodeがすべてtaggedになったら探索を終了する
        パスを構成するNodeの候補が複数ある場合は、一番初めに知覚したNodeを追加する（criterion等による順位付けは行わない）
        param:
            start_node: 始点のNodeインスタンス
        return:
            Pathを構築するNodeのリスト
        """
        path = []
        node = start_node
        path.append(node)

        # nodeがtop-nodeになったらbreak
        while node != self.lattice.top:
            # 子ノードを探索していく
            old_node = node
            child_idx = old_node.get_upper_neighbor_index(self.lattice.hierarchies)
            child_nodes = [self.lattice[idx] for idx in child_idx]
            for child in child_nodes:
                # 未探索の周辺nodeを探索する
                # i.e. find_path()でpathに採用されなかった（評価関数の値が最小でなかった）周辺nodeを確認する
                if not child.tagged:
                    path.append(child)
                    break

            # nodeが更新されない（周辺nodeがすべてtagged, pathが伸びなかった）時はbreak
            if path[-1] == node:
                break
            else:
                node = child

        return path

    def check_path(
        self,
        path: List[Node],
        heap: queue.PriorityQueue,
        heap_optims: queue.PriorityQueue,
    ) -> None:
        """
        self.find_path()で取得したパス内のNodeについて、二分探でk匿名を満たす最下Nodeを探索する
        探索にあたり、k匿名を満たさないと判断されたNodeは次の探索始点Nodeとしてheapに追加
        k匿名性を満たすNodeは最良Nodeの候補としてheap_optimsに追加

        args:
            path (List[Node]): チェック対象のPath、大きいindexがTOPに近い並び順を想定
            heap: 探索始点Nodeの候補priority-queue
            heap_optim: k匿名なNodeのpriority-queue
        """
        low, high = 0, len(path) - 1
        optim: Node = None  # init.
        tar_col_names = self.lattice.hierarchies.col_names

        # 二分探
        while low <= high:
            mid = (low + high) // 2
            node = path[mid]
            vprint(f"k-ano check @ {node}")
            node.tag()

            # tupleで定義された一般化変換を実施
            generalized_df = self._generalize(
                self.raw_data_df, self.lattice.hierarchies, node.generalization_tuple
            )

            # 一般化変換後のdfについて、k匿名性を確認
            # print("check k_ano")
            k_ano = df_operations.is_k_anonymous(generalized_df, tar_col_names, self.k)
            self.check_count += 1
            if k_ano:
                # k匿名なら、最良候補としてメモ
                optim = node
                node.check_as_k_ano()

                # 上側のnodeについて、k_ano=Trueとして予測タグ付けする
                vprint("tagging_upper")
                self._tagging_upper_nodes(node)

                high = mid - 1

            else:
                # k匿名でないなら、深さ探索のroot候補としてheapにメモ
                heap.put(node)

                # 下側のnodeについて、k_ano=Falseとして予測タグ付けする
                vprint("tagging_lower")
                self._tagging_lower_nodes(node)

                low = mid + 1

        # 当該path内の最良ノードをグローバルなoptimum_heapに追加
        if optim is not None:
            heap_optims.put(optim)

    def _generalize(
        self,
        raw_df: pd.DataFrame,
        hierarchies: Hierarchies,
        generalization_tuple: tuple,
    ) -> pd.DataFrame:
        """
        tupleからgeneralizationのdictを構築して、generalizeする
        """

        generalization_mappings = []
        # 各準識別子について、一般化レベルに応じた変換辞書を持ってくる
        for idx, generalization_level in enumerate(generalization_tuple):
            # 準識別子名と変換辞書を取得
            col_name, hierarchy = list(hierarchies.hierarchies.items())[idx]
            value_mapping = hierarchy.hierarchy_dict
            # 準識別子名の列を追加（）
            value_mapping["column"] = col_name

            generalization_mappings.append(
                value_mapping[
                    (value_mapping["parent_level"] == generalization_level)
                    & (value_mapping["child_level"] == 0)
                ]
            )
        generalization_mappings = pd.concat(generalization_mappings, ignore_index=True)

        # 得られたdfをもとに変換を実施
        generalized_df = df_operations.generalize(raw_df, generalization_mappings)

        return generalized_df

    def _tagging_upper_nodes(self, start_node: Node) -> set[Node]:
        """
        start_nodeから到達できる上位のNodeについて、untaggedなものを探索し、k匿名性を満たすnodeとして予測taggingする
        param: start_node: 探索開始Node
        return: 新規にタグづけされたNodeのset
        """
        found_nodes = set()
        upper_neighbors_idx = start_node.get_upper_neighbor_index(
            self.lattice.hierarchies
        )
        upper_neighbors = [self.lattice[idx] for idx in upper_neighbors_idx]

        for upper_neighbor in upper_neighbors:
            if upper_neighbor.tagged:
                # タグ付けされていた場合は、それより奥を探索する必要はない
                pass
            else:
                # 下側の隣接nodeをメモ
                found_nodes.add(upper_neighbor)
                upper_neighbor.tag()
                upper_neighbor.check_as_k_ano()

                # 隣接nodeからの枝をdfs
                found_nodes.update(self._tagging_upper_nodes(upper_neighbor))

        return found_nodes

    def _tagging_lower_nodes(self, start_node: Node) -> set[Node]:
        """
        start_nodeから到達できる下方向のNodeについて、untaggedなものを探索し、k匿名性を満たさないnodeとして予測taggingする
        param: start_node: 探索開始Node
        return: 新規にタグづけされたNodeのset
        """
        found_nodes = set()
        lower_neighbors_idx = start_node.get_lower_neighbor_index(
            self.lattice.hierarchies
        )
        lower_neighbors = [self.lattice[idx] for idx in lower_neighbors_idx]

        for lower_neighbor in lower_neighbors:
            if lower_neighbor.tagged:
                # タグ付けされていた場合は、それより奥を探索する必要はない
                pass
            else:
                # 下側の隣接nodeをメモ
                found_nodes.add(lower_neighbor)
                lower_neighbor.tag()

                # 隣接nodeからの枝をdfs
                found_nodes.update(self._tagging_lower_nodes(lower_neighbor))

        return found_nodes

    def print_result(self) -> None:
        """
        Flashの実行結果を表示する
        """
        if self.best_node is None:
            print("\nFlash result: No solution found.")
            return

        print("\nFlash result:")
        print(f"Best generalization found (k={self.k}):")

        # 一般化レベルを準識別子名と共に表示
        conditions = [
            (col_name, level)
            for col_name, level in zip(
                self.lattice.hierarchies.col_names,
                self.best_node.generalization_tuple,
            )
        ]
        print(f"  {conditions}")
        print(f"  Height: {self.best_node.height}")
        print(f"  Criterion: {self.best_node.criterion}")
        print()
        print(f"  Execution time: {self.execution_time:.2f} seconds")
        print()

    def verify_result(self) -> bool:
        """
        Flashの実行結果を検証する

        Returns:
            bool: 検証結果 (True: 正常, False: 異常)
        """
        if self.best_node is None:
            print("Verification failed: No solution found.")
            return False

        print("Verifying Flash result...")

        # 最適ノードの一般化変換を適用
        generalized_df = self._generalize(
            self.raw_data_df,
            self.lattice.hierarchies,
            self.best_node.generalization_tuple,
        )

        # k-匿名性を確認
        tar_col_names = self.lattice.hierarchies.col_names
        k_anonymous = df_operations.is_k_anonymous(
            generalized_df, tar_col_names, self.k
        )

        if not k_anonymous:
            print(
                f"Verification FAILED: Best node {self.best_node.generalization_tuple} "
                f"does not satisfy k-anonymity (k={self.k})."
            )
            return False

        print(
            f"Verification PASSED: Best node {self.best_node.generalization_tuple} "
            f"satisfies k-anonymity (k={self.k})."
        )

        # グループサイズの統計情報を表示（verbose時）
        group_sizes = generalized_df.groupby(tar_col_names, dropna=False).size()
        vprint(f"Group sizes:\n{group_sizes}")
        vprint(f"Min group size: {group_sizes.min()}")
        vprint(f"Max group size: {group_sizes.max()}")
        vprint(f"Mean group size: {group_sizes.mean():.2f}")

        return True

    def save_result(self, output_dir: str) -> None:
        """
        Flashの実行結果を指定されたディレクトリに保存する

        Args:
            output_dir: 出力先ディレクトリのパス
        """
        if self.best_node is None:
            print("Cannot save result: No solution found.")
            return

        # 出力ディレクトリを作成
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 一般化変換後のDataFrameを取得
        result = self.get_result()
        node, generalized_df = list(result.items())[0]

        # CSVとして保存
        csv_path = output_path / "generalized_data.csv"
        generalized_df.to_csv(csv_path, index=False)
        print(f"Generalized data saved to: {csv_path}")

        # メタデータを作成
        tar_col_names = self.lattice.hierarchies.col_names
        group_sizes = generalized_df.groupby(tar_col_names, dropna=False).size()

        metadata = {
            "k": self.k,
            "quasi_identifiers": tar_col_names,
            "generalization_levels": dict(
                zip(tar_col_names, node.generalization_tuple)
            ),
            "best_node": {
                "generalization_tuple": node.generalization_tuple,
                "height": node.height,
                "criterion": {
                    "c1": node.criterion[0],
                    "c2": float(node.criterion[1]),
                    "c3": float(node.criterion[2]),
                },
            },
            "data_statistics": {
                "original_records": len(self.raw_data_df),
                "generalized_records": len(generalized_df),
                "min_group_size": int(group_sizes.min()),
                "max_group_size": int(group_sizes.max()),
                "mean_group_size": float(group_sizes.mean()),
                "num_groups": len(group_sizes),
            },
            "execution_time": self.execution_time,
            "check_count": self.check_count,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        # JSONとして保存
        json_path = output_path / "metadata.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        print(f"Metadata saved to: {json_path}")

        print(f"\nResults successfully saved to: {output_path.absolute()}")
