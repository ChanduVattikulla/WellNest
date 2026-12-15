import collections
import sys

a = sys.stdin.read().split()
i = 0
if a:
    n = int(a[i]); i += 1
    m = int(a[i]); i += 1
    s = int(a[i]); i += 1
    d = int(a[i]); i += 1
    pop = []
    u = 0
    while u < n:
        pop.append(int(a[i])); i += 1
        u += 1
    roads = []
    j = 0
    while j < m:
        u = int(a[i]) - 1; i += 1
        v = int(a[i]) - 1; i += 1
        c = int(a[i]); i += 1
        tt = int(a[i]); i += 1
        ck = int(a[i]); i += 1
        roads.append((u, v, c, tt, ck))
        j += 1
    ctr = []
    j = 0
    while j < d:
        z = int(a[i]) - 1; i += 1
        capacity = int(a[i]); i += 1
        ctr.append((z, capacity))
        j += 1
    h = int(a[i]); i += 1

    src, snk = 0, 1
    tot = 2 + n * (h + 1)
    g = []
    u = 0
    while u < tot:
        g.append([])
        u += 1

    inf = 10**9
    u = 0
    while u < n:
        if pop[u] > 0:
            v = 2 + u * (h + 1)
            g[src].append([v, len(g[v]), pop[u]])
            g[v].append([src, len(g[src]) - 1, 0])
        u += 1

    u = 0
    while u < n:
        t = 0
        while t < h:
            x = 2 + u * (h + 1) + t
            y = x + 1
            g[x].append([y, len(g[y]), inf])
            g[y].append([x, len(g[x]) - 1, 0])
            t += 1
        u += 1

    j = 0
    while j < m:
        u, v, c, tt, ck = roads[j]
        md = min(ck - 1, h - tt)
        t = 0
        while t <= md:
            x = 2 + u * (h + 1) + t
            y = 2 + v * (h + 1) + t + tt
            if c > 0:
                g[x].append([y, len(g[y]), c])
                g[y].append([x, len(g[x]) - 1, 0])
            t += 1
        j += 1

    j = 0
    while j < d:
        z, capacity = ctr[j]
        x = 2 + z * (h + 1) + h
        if capacity > 0:
            g[x].append([snk, len(g[snk]), capacity])
            g[snk].append([x, len(g[x]) - 1, 0])
        j += 1

    mflow = 0
    while True:
        lv = [-1] * tot
        lv[src] = 0
        q = collections.deque([src])
        while q:
            u = q.popleft()
            j = 0
            while j < len(g[u]):
                v, rev, capacity = g[u][j]
                if capacity > 0 and lv[v] == -1:
                    lv[v] = lv[u] + 1
                    q.append(v)
                j += 1
        if lv[snk] == -1:
            break

        ptr = [0] * tot
        while True:
            vs = [src]
            es = []
            while vs and vs[-1] != snk:
                u = vs[-1]
                while ptr[u] < len(g[u]):
                    v, rev, capacity = g[u][ptr[u]]
                    if capacity > 0 and lv[v] == lv[u] + 1:
                        break
                    ptr[u] += 1
                if ptr[u] == len(g[u]):
                    lv[u] = -1
                    vs.pop()
                    if es:
                        pu,pren = es.pop()
                        ptr[pu] += 1
                else:
                    es.append((u, ptr[u]))
                    vs.append(g[u][ptr[u]][0])
            if not vs:
                break

            aug = inf
            j = 0
            while j < len(es):
                u, ei = es[j]
                aug = min(aug, g[u][ei][2])
                j += 1
            j = 0
            while j < len(es):
                u, ei = es[j]
                v, rev, capacity = g[u][ei]
                g[u][ei][2] -= aug
                g[v][rev][2] += aug
                if g[u][ei][2] == 0:
                    ptr[u] += 1
                j += 1
            mflow += aug
    print(mflow,end="")
