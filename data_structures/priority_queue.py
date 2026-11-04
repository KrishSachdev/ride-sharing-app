import heapq
import itertools

class PriorityQueue:
    def __init__(self):
        self.elements = []
        self._counter = itertools.count()  # tie-breaker so items never get compared

    def empty(self):
        return not self.elements

    def put(self, item, priority):
        heapq.heappush(self.elements, (priority, next(self._counter), item))

    def get(self):
        return heapq.heappop(self.elements)[2]
