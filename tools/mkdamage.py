#!/usr/bin/env python3
"""Writes the damaged object stores the tests read.

    python3 tools/mkdamage.py loose REPO      a loose object with a valid zlib stream and a bad header,
                                              and one that is not a zlib stream; prints their ids
    python3 tools/mkdamage.py cycle REPO      a pack of two reference deltas, each the base of the other,
                                              with an index; prints their ids

Neither is something git writes, so the tests that need them cannot ask git
for them.
"""
import hashlib, os, struct, sys, zlib

def put_loose(repo, oid, data):
    d = os.path.join(repo, '.git', 'objects', oid[:2])
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, oid[2:]), 'wb').write(data)

def entry_header(typ, size):
    b = (typ << 4) | (size & 15); size >>= 4
    out = bytearray()
    while size:
        out.append(b | 0x80); b = size & 0x7f; size >>= 7
    out.append(b)
    return bytes(out)

if sys.argv[1] == 'loose':
    repo = sys.argv[2]
    a, b = 'ab' + '0' * 38, 'cd' + '1' * 38
    put_loose(repo, a, zlib.compress(b'blob x\0abc'))
    put_loose(repo, b, b'this is not zlib at all')
    print(a, b)
elif sys.argv[1] == 'cycle':
    repo = sys.argv[2]
    ids = ['11' + '2' * 38, '33' + '4' * 38]
    delta = bytes([3, 3, 3]) + b'abc'
    entries = []
    for me, other in ((ids[0], ids[1]), (ids[1], ids[0])):
        entries.append(entry_header(7, len(delta)) + bytes.fromhex(other) + zlib.compress(delta))
    body = b'PACK' + struct.pack('>II', 2, 2)
    offsets = []
    for e in entries:
        offsets.append(len(body)); body += e
    pack = body + hashlib.sha1(body).digest()
    pdir = os.path.join(repo, '.git', 'objects', 'pack')
    os.makedirs(pdir, exist_ok=True)
    name = 'pack-' + hashlib.sha1(pack).hexdigest()
    open(os.path.join(pdir, name + '.pack'), 'wb').write(pack)
    order = sorted(range(2), key=lambda i: ids[i])
    fan = [0] * 256
    for i in order: fan[int(ids[i][:2], 16)] += 1
    cum, t = [], 0
    for c in fan: t += c; cum.append(t)
    idx = b'\xfftOc' + struct.pack('>I', 2) + b''.join(struct.pack('>I', c) for c in cum)
    idx += b''.join(bytes.fromhex(ids[i]) for i in order) + b''.join(struct.pack('>I', 0) for _ in order)
    idx += b''.join(struct.pack('>I', offsets[i]) for i in order) + pack[-20:]
    idx += hashlib.sha1(idx).digest()
    open(os.path.join(pdir, name + '.idx'), 'wb').write(idx)
    print(*ids)
