import heapq
import sys
import collections

inp_data = sys.stdin.read().split()
if inp_data:
    n = int(inp_data[0])
    m = int(inp_data[1])
    b = int(inp_data[2])
    k = int(inp_data[3])
    g = inp_data[4:4 + n]

    s = None
    r = 0
    while r < n:
        c = 0
        while c < m:
            if g[r][c] == "S":
                s = (r, c)
                break
            c = c+1
        if s is not None:
            break
        r = r+1

    if s is None:
        print(-1, end="")
    else:
        qn = 1 << k
        inf = 10**9
        d = [[[[inf] * qn for x in range(b + 1)] for y in range(m)] for z in range(n)]
        srow, scol = s
        d[srow][scol][b][0] = 0
        pq = [(0, srow, scol, b, 0)]
        ds = ((-1, 0), (1, 0), (0, -1), (0, 1))

        ans = -1
        while pq:
            t, r, c, o, kmask = heapq.heappop(pq)
            if t != d[r][c][o][kmask]:
                continue
            if g[r][c] == "X":
                ans = t
                break

            i = 0
            while i < 4:
                rstep, cstep = ds[i]
                nr, nc = r + rstep, c + cstep
                i += 1
                if not (0 <= nr < n and 0 <= nc < m):
                    continue

                cell = g[nr][nc]
                if cell == "#":
                    continue
                if "A" <= cell <= "E":
                    gIndex = ord(cell) - ord("A")
                    if gIndex < k and not ((kmask >> gIndex) & 1):
                        continue

                no = o
                if cell == "F":
                    if o < 1:
                        continue
                    no = o - 1
                    cost = 2
                elif cell == "M":
                    cost = 3
                else:
                    cost = 1

                if cell == "O":
                    no = b
                nxtMask = kmask
                if "a" <= cell <= "e":
                    si = ord(cell) - ord("a")
                    if si < k:
                        nxtMask = kmask | (1 << si)

                nt = t + cost
                if nt < d[nr][nc][no][nxtMask]:
                    d[nr][nc][no][nxtMask] = nt
                    heapq.heappush(pq, (nt, nr, nc, no, nxtMask))

        print(ans, end="")


