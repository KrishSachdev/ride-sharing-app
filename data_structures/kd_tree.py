import math
import heapq
import itertools

class KDTreeNode:
    def __init__(self, point, axis, left=None, right=None, data=None):
        self.point = point
        self.axis = axis
        self.left = left
        self.right = right
        self.data = data

class KDTree:
    def __init__(self, points):
        self.root = self._build(list(points), 0)

    def _build(self, points, depth):
        if not points: return None
        axis = depth % 2
        points.sort(key=lambda x: x[0][axis])
        median = len(points) // 2
        return KDTreeNode(
            point=points[median][0],
            axis=axis,
            left=self._build(points[:median], depth + 1),
            right=self._build(points[median + 1:], depth + 1),
            data=points[median][1],
        )

    def nearest_neighbor(self, target, k=1):
        best = []  # max-heap of (-dist, tiebreak, data), root holds the worst of the k best
        counter = itertools.count()

        def search(node):
            if node is None: return
            dist = math.hypot(node.point[0] - target[0], node.point[1] - target[1])
            if len(best) < k:
                heapq.heappush(best, (-dist, next(counter), node.data))
            elif dist < -best[0][0]:
                heapq.heappop(best)
                heapq.heappush(best, (-dist, next(counter), node.data))
            axis = node.axis
            diff = target[axis] - node.point[axis]
            close = node.left if diff < 0 else node.right
            far = node.right if diff < 0 else node.left
            search(close)
            if len(best) < k or abs(diff) < -best[0][0]:
                search(far)

        search(self.root)
        result = []
        while best:
            result.append(heapq.heappop(best)[2])
        return result[::-1]
