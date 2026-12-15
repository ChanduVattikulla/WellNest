import re
import sys

sys.setrecursionlimit(10000)
a = sys.stdin.read().split()
if a:
    H = int(a[0])
    W = int(a[1])
    K = int(a[2])
    blocks = []
    areas = []
    bi = 0
    ok = True

    while bi < K and ok:
        seq = a[3 + bi]
        x = 0
        y = 0
        ve = {}
        ms = re.findall(r'([NSEW])(\d+)', seq)
        mi = 0
        while mi < len(ms):
            dr = ms[mi][0]
            d = int(ms[mi][1])
            if dr == 'N':
                r = y
                while r < y + d:
                    if r not in ve:
                        ve[r] = []
                    ve[r].append(x)
                    r += 1
                y += d
            elif dr == 'S':
                r = y - d
                while r < y:
                    if r not in ve:
                        ve[r] = []
                    ve[r].append(x)
                    r += 1
                y -= d
            elif dr == 'E':
                x += d
            else:
                x -= d
            mi += 1

        cells = set()
        rs = list(ve.keys())
        ri = 0
        while ri < len(rs):
            r = rs[ri]
            xs = ve[r]
            xs.sort()
            xi = 0
            while xi + 1 < len(xs):
                c = xs[xi]
                while c < xs[xi + 1]:
                    cells.add((c, r))
                    c += 1
                xi += 2
            ri += 1

        areas.append(len(cells))
        cur = list(cells)
        forms = []
        seen = set()
        oi = 0
        while oi < 4:
            minx = cur[0][0]
            miny = cur[0][1]
            pi = 1
            while pi < len(cur):
                px, py = cur[pi]
                if px < minx:
                    minx = px
                if py < miny:
                    miny = py
                pi += 1
            pts = []
            pi = 0
            while pi < len(cur):
                px, py = cur[pi]
                pts.append((px - minx, py - miny))
                pi += 1
            pts.sort()
            ww = 0
            hh = 0
            pi = 0
            while pi < len(pts):
                px, py = pts[pi]
                if px + 1 > ww:
                    ww = px + 1
                if py + 1 > hh:
                    hh = py + 1
                pi += 1
            rows = [0] * hh
            pi = 0
            while pi < len(pts):
                px, py = pts[pi]
                rows[py] |= 1 << px
                pi += 1
            form = (hh, ww, tuple(rows))
            if form not in seen:
                seen.add(form)
                forms.append(form)
            rot = []
            pi = 0
            while pi < len(cur):
                px, py = cur[pi]
                rot.append((py, -px))
                pi += 1
            cur = rot
            oi += 1

        valid = []
        oi = 0
        while oi < len(forms):
            if forms[oi][0] <= H and forms[oi][1] <= W:
                valid.append(forms[oi])
            oi += 1
        if not valid:
            ok = False
        else:
            blocks.append(valid)
        bi += 1

    if not ok:
        print('GAME OVER!',end="")
    else:
        places = []
        bi = 0
        while bi < K:
            pl = []
            oi = 0
            while oi < len(blocks[bi]):
                ph, pw, rows = blocks[bi][oi]
                col = 0
                while col <= W - pw:
                    sh = []
                    ri = 0
                    while ri < len(rows):
                        sh.append(rows[ri] << col)
                        ri += 1
                    pl.append((ph, tuple(sh)))
                    col += 1
                oi += 1
            places.append(pl)
            bi += 1

        rem = [0] * (K + 1)
        bi = K - 1
        while bi >= 0:
            rem[bi] = rem[bi + 1] + areas[bi]
            bi -= 1

        best = H + 1
        seen = set()
        stack = [(0, [0] * H, 0, 0)]
        while stack:
            idx, board, ch, ca = stack.pop()
            if idx == K:
                if ch < best:
                    best = ch
                continue
            low = (ca + rem[idx] + W - 1) // W
            if ch >= best or low >= best:
                continue
            state = (idx, tuple(board[:ch]))
            if state in seen:
                continue
            seen.add(state)

            cand = []
            pi = 0
            while pi < len(places[idx]):
                ph, sh = places[idx][pi]
                sr = H - ph
                blocked = False
                ri = 0
                while ri < ph:
                    if board[sr + ri] & sh[ri]:
                        blocked = True
                        break
                    ri += 1
                if not blocked:
                    row = sr
                    while row > 0:
                        drop = True
                        ri = 0
                        while ri < ph:
                            if board[row - 1 + ri] & sh[ri]:
                                drop = False
                                break
                            ri += 1
                        if drop:
                            row -= 1
                        else:
                            break
                    nh = max(ch, row + ph)
                    if nh < best:
                        cand.append((nh, row, ph, sh))
                pi += 1

            ci = len(cand) - 1
            while ci >= 0:
                nh, row, ph, sh = cand[ci]
                nb = board[:]
                ri = 0
                while ri < ph:
                    nb[row + ri] |= sh[ri]
                    ri += 1
                stack.append((idx + 1, nb, nh, ca + areas[idx]))
                ci -= 1

        if best > H:
            print('GAME OVER!',end="")
        else:
            print(best,end="")
