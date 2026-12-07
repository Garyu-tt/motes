"""Deterministic, synthetic voxel routing primitive; not biological anatomy."""
from collections import deque
from dataclasses import dataclass, field

Point = tuple[int, int, int]
DIRECTIONS = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))

@dataclass
class Volume:
    shape: Point
    cells: dict[Point, str] = field(default_factory=dict)

    def inside(self, p):
        return len(p)==3 and all(0 <= x < n for x,n in zip(p,self.shape))

    def place(self, tissue, points):
        points=set(points)
        if not tissue or not points or any(not self.inside(p) or p in self.cells for p in points):
            raise ValueError("invalid or occupied cells; placement unchanged")
        self.cells.update((p,tissue) for p in points)

    def route(self, tissue, start, end):
        if not self.inside(start) or not self.inside(end) or start in self.cells or end in self.cells:
            raise ValueError("endpoints must be free and in bounds")
        q=deque([start]); parent={start:None}
        while q and end not in parent:
            p=q.popleft()
            for d in DIRECTIONS:
                n=tuple(a+b for a,b in zip(p,d))
                if self.inside(n) and n not in self.cells and n not in parent:
                    parent[n]=p; q.append(n)
        if end not in parent:
            raise ValueError("no valid route")
        path=[]; p=end
        while p is not None:
            path.append(p); p=parent[p]
        path.reverse()
        self.place(tissue,path)
        return path

    def damage(self, points):
        return {p:self.cells.pop(p) for p in set(points) if p in self.cells}

def demo():
    v=Volume((12,8,5))
    v.place("organ_a",((x,y,z) for x in range(3,7) for y in range(2,6) for z in range(1,4)))
    v.place("organ_b",((x,y,z) for x in range(8,11) for y in range(4,7) for z in range(1,4)))
    path=v.route("nerve",(1,4,2),(10,2,2))
    return v,path

if __name__=="__main__":
    import json
    v,path=demo()
    print(json.dumps({"synthetic":True,"shape":v.shape,"cells":[[list(p),t] for p,t in sorted(v.cells.items())],"nerve":path}))
