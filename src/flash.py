from typing import List
import queue
from node import Node
from lattice import Lattice


class Flash:
    def __init__(self, lattice: Lattice):
        self.lattice = lattice

    def run(self):
        heap = queue.PriorityQueue()

        # bottom-upな幅探索
        for bottom_level in range(self.lattice.max_height + 1):
            for node in self.lattice.get_nodes_at_height(bottom_level):
                if not node.tagged:
                    # 深さ優先にpathを探索
                    path = self.find_path(node)
                    # pathについて二分探でk-匿名性を確認、満たさないnodeはheapに入る
                    self.check_path(path, heap)

                    # heapに入ったnode(k-匿名性を満たさない)について、その一段上のnodeを始点とする縦のpathを探索
                    while not heap.empty():
                        node = heap.get()
                        if not node.tagged:
                            child_idx = node.getchildrenidx(self.lattice.hierarchies)
                            child_nodes = [self.lattice[idx] for idx in child_idx]
                            for child in child_nodes:
                                if not child.tagged:
                                    path = self.find_path(child)
                                    self.check_path(path, heap)

    def find_path(self, start_node: Node) -> List[Node]:
        return [start_node]

    def check_path(self, path: List[Node], heap: queue.PriorityQueue) -> None:
        heap.put(path[0])
