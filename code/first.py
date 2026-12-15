import sys
import collections

lines = sys.stdin.read().splitlines()
if lines:
    n = int(lines[0].strip())
    nodes = [["sentinel", None, False, None, 1], ["sentinel", None, False, 0, None]]
    head = 0
    tail = 1
    undo = []

    i = 1
    while i <= min(n, len(lines) - 1):
        line = lines[i].strip()
        i += 1
        if not line:
            continue
        parts = line.split()
        cmd = parts[0]

        if cmd == "PRINT":
            c = parts[1]
            deleted = None

            if "a" <= c <= "z":
                p = nodes[tail][3]
                idx = len(nodes)
                nodes.append(["char", c, False, p, tail])
                nodes[p][4] = idx
                nodes[tail][3] = idx
                undo.append(("append", idx))

            elif "A" <= c <= "Z":
                cur = nodes[tail][3]
                while cur != head:
                    if nodes[cur][0] == "marker":
                        cur = head
                        break
                    if nodes[cur][0] == "char" and not nodes[cur][2]:
                        deleted = cur
                        p = nodes[cur][3]
                        q = nodes[cur][4]
                        nodes[p][4] = q
                        nodes[q][3] = p
                        break
                    cur = nodes[cur][3]

                p = nodes[tail][3]
                idx = len(nodes)
                nodes.append(["char", c, False, p, tail])
                nodes[p][4] = idx
                nodes[tail][3] = idx
                undo.append(("upper", deleted, idx))

            elif c == "#":
                p = nodes[tail][3]
                idx = len(nodes)
                nodes.append(["marker", None, False, p, tail])
                nodes[p][4] = idx
                nodes[tail][3] = idx
                undo.append(("append", idx))

            elif c == "~":
                cur = nodes[tail][3]
                while cur != head:
                    if nodes[cur][0] == "marker":
                        cur = head
                        break
                    if nodes[cur][0] == "char" and not nodes[cur][2]:
                        deleted = cur
                        p = nodes[cur][3]
                        q = nodes[cur][4]
                        nodes[p][4] = q
                        nodes[q][3] = p
                        break
                    cur = nodes[cur][3]
                if deleted is not None:
                    undo.append(("delete", deleted))

        elif cmd == "BACKSPACE":
            cur = nodes[tail][3]
            deleted = None
            while cur != head:
                if nodes[cur][0] == "marker":
                    cur = head
                    break
                if nodes[cur][0] == "char" and not nodes[cur][2]:
                    deleted = cur
                    p = nodes[cur][3]
                    q = nodes[cur][4]
                    nodes[p][4] = q
                    nodes[q][3] = p
                    break
                cur = nodes[cur][3]
            if deleted is not None:
                undo.append(("delete", deleted))

        elif cmd == "LOCK":
            cur = nodes[tail][3]
            while cur != head and nodes[cur][0] != "marker":
                if nodes[cur][0] == "char":
                    nodes[cur][2] = not nodes[cur][2]
                    undo.append(("lock", cur))
                    break
                cur = nodes[cur][3]

        elif cmd == "ERASE":
            k = int(parts[1])
            gone = []
            cur = nodes[tail][3]
            while cur != head and len(gone) < k:
                if nodes[cur][0] == "marker":
                    break
                prev = nodes[cur][3]
                if nodes[cur][0] == "char" and not nodes[cur][2]:
                    p = nodes[cur][3]
                    q = nodes[cur][4]
                    nodes[p][4] = q
                    nodes[q][3] = p
                    gone.append(cur)
                cur = prev
            if gone:
                undo.append(("erase", gone))

        elif cmd == "UNDO" and undo:
            act = undo.pop()
            kind = act[0]

            if kind == "append":
                idx = act[1]
                p = nodes[idx][3]
                q = nodes[idx][4]
                nodes[p][4] = q
                nodes[q][3] = p
            elif kind == "delete":
                idx = act[1]
                p = nodes[idx][3]
                q = nodes[idx][4]
                nodes[p][4] = idx
                nodes[q][3] = idx
            elif kind == "upper":
                idx = act[2]
                p = nodes[idx][3]
                q = nodes[idx][4]
                nodes[p][4] = q
                nodes[q][3] = p
                idx = act[1]
                if idx is not None:
                    p = nodes[idx][3]
                    q = nodes[idx][4]
                    nodes[p][4] = idx
                    nodes[q][3] = idx
            elif kind == "lock":
                idx = act[1]
                nodes[idx][2] = not nodes[idx][2]
            elif kind == "erase":
                j = len(act[1]) - 1
                while j >= 0:
                    idx = act[1][j]
                    p = nodes[idx][3]
                    q = nodes[idx][4]
                    nodes[p][4] = idx
                    nodes[q][3] = idx
                    j -= 1

    out = []
    cur = nodes[head][4]
    while cur != tail:
        if nodes[cur][0] == "char":
            out.append(nodes[cur][1])
        cur = nodes[cur][4]
    print("".join(out), end="")
