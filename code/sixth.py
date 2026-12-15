import heapq
import sys

data = iter(map(int, sys.stdin.buffer.read().split()))
try:
    n = next(data)
except StopIteration:
    n = 0

if n:
    m = next(data)
    src = next(data) - 1
    dst = next(data) - 1
    limit = next(data)
    keyN = next(data)
    switchN = next(data)

    adj = [[] for room in range(n)]
    for edge in range(m):
        a = next(data) - 1
        b = next(data) - 1
        cost = next(data)
        req = next(data)
        adj[a].append((b, edge, cost, req))
        adj[b].append((a, edge, cost, req))

    keysAt = [0] * n
    for key in range(keyN):
        room = next(data) - 1
        keysAt[room] |= 1 << key

    unlocks = [0] * n
    disables = [0] * n
    for switch in range(switchN):
        room = next(data) - 1
        unlockN = next(data)
        for item in range(unlockN):
            door = next(data) - 1
            unlocks[room] |= 1 << door
        disableN = next(data)
        for item in range(disableN):
            door = next(data) - 1
            disables[room] |= 1 << door

    specByRoom = [-1] * n
    specRooms = []
    for room in range(n):
        if room != dst and (keysAt[room] or unlocks[room] or disables[room]):
            specByRoom[room] = len(specRooms)
            specRooms.append(room)

    specN = len(specRooms)
    if src == dst:
        print(0, end="")
    else:
        startKeys = keysAt[src]
        seen = 0
        if specByRoom[src] != -1:
            seen |= 1 << specByRoom[src]

        doorMask = (1 << m) - 1
        specMask = (1 << specN) - 1
        keyMask = (1 << keyN) - 1
        startCode = (((src << keyN) | startKeys) << specN | seen) << m
        dist = {startCode: 0}
        pq = [(0, startCode)]
        answer = -1

        while pq:
            time, code = heapq.heappop(pq)
            if time != dist.get(code):
                continue

            opened = code & doorMask
            code >>= m
            visited = code & specMask
            code >>= specN
            keys = code & keyMask
            room = code >> keyN

            if room == dst:
                answer = time
                break

            disabled = 0
            swOpen = 0
            for bit, switchRoom in enumerate(specRooms):
                if visited & (1 << bit):
                    disabled |= disables[switchRoom]
                    swOpen |= unlocks[switchRoom]

            for nextRoom, door, cost, req in adj[room]:
                nextTime = time + cost
                if nextTime > limit:
                    continue

                doorBit = 1 << door
                if disabled & doorBit:
                    continue

                nextKeys = keys
                nextOpen = opened
                if req > 0 and not ((opened | swOpen) & doorBit):
                    keyBit = 1 << (req - 1)
                    if not (keys & keyBit):
                        continue
                    nextKeys ^= keyBit
                    nextOpen |= doorBit

                nextSeen = visited
                special = specByRoom[nextRoom]
                if nextRoom != dst and special != -1 and not (visited & (1 << special)):
                    nextSeen |= 1 << special
                    nextKeys |= keysAt[nextRoom]

                nextCode = (((nextRoom << keyN) | nextKeys) << specN | nextSeen) << m | nextOpen
                if nextTime < dist.get(nextCode, limit + 1):
                    dist[nextCode] = nextTime
                    heapq.heappush(pq, (nextTime, nextCode))

        print(answer, end="")
