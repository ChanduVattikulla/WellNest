import heapq
import collections
import sys

a = sys.stdin.read().split()
i = 0
if a:
    n = int(a[i]); i += 1
    m = int(a[i]); i += 1
    b = int(a[i]); i += 1
    k = int(a[i]); i += 1

    g = []
    u = 0
    while u <= n:
        g.append([])
        u += 1
    eInf = {}

    j = 0
    while j < m:
        u = int(a[i]); i += 1
        v = int(a[i]); i += 1
        t = int(a[i]); i += 1
        x = int(a[i]); i += 1
        g[u].append((v, t, x, -1))
        g[v].append((u, t, x, -1))
        eKey = (u, v) if u < v else (v, u)
        eInf[eKey] = (t, x)
        j += 1

    wb = [0] * (n + 1)
    j = 0
    while j < k:
        w = int(a[i]); i += 1
        wb[w] |= 1 << j
        j += 1

    rcnt = int(a[i]); i += 1
    refillFlags = [False] * (n + 1)
    j = 0
    while j < rcnt:
        r = int(a[i]); i += 1
        refillFlags[r] = True
        j += 1

    collapseCount = int(a[i]); i += 1
    cm = {}
    j = 0
    while j < collapseCount:
        u = int(a[i]); i += 1
        v = int(a[i]); i += 1
        eKey = (u, v) if u < v else (v, u)
        cm[eKey] = j
        j += 1

    u = 1
    while u <= n:
        h = []
        j = 0
        while j < len(g[u]):
            v, t, x, _ = g[u][j]
            eKey = (u, v) if u < v else (v, u)
            h.append((v, t, x, cm.get(eKey, -1)))
            j += 1
        g[u] = h
        u += 1

    s = int(a[i]); i += 1
    d = int(a[i]); i += 1
    fw = (1 << k) - 1
    nw = 1 << k
    nc = 1 << collapseCount
    inf = 10**15

    iw = wb[s]
    io = b
    dist = {(s, io, iw, 0): 0}

    if s == d and iw == fw:
        print(0, end="")
    else:
        pq = [(0, s, io, iw, 0)]
        ans = -1
        while pq:
            t, u, o, w, c = heapq.heappop(pq)
            if t != dist.get((u, o, w, c), inf):
                continue
            if u == d and w == fw:
                ans = t
                break

            j = 0
            while j < len(g[u]):
                v, cost, req, ci = g[u][j]
                j += 1
                if o < req:
                    continue
                cn = c
                if ci != -1:
                    if (c >> ci) & 1:
                        continue
                    cn = c | (1 << ci)
                on = o - req
                if refillFlags[v]:
                    on = b
                wn = w | wb[v]
                nTym = t + cost
                nextState = (v, on, wn, cn)
                if nTym < dist.get(nextState, inf):
                    dist[nextState] = nTym
                    heapq.heappush(pq, (nTym, v, on, wn, cn))

        print(ans, end="") #end


