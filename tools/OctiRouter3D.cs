// SlabBoard V23 — Direction-Aware 8-Way Octilinear (0/45/90/135 deg) 3D Bus Router
// Strict 135-deg-only turns (0x 90-deg corners, 0x <90-deg acid traps!), straight-bus continuity,
// 3W channel spacing, differential-pair coupling, wide power-trunk halos & distinct per-task lanes.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.CompilerServices;

static class OctiRouter3D
{
    struct HeapItem
    {
        public int f;
        public int g;
        public int state; // idx * 9 + dir (dir 0..7 = move dir, 8 = via/start)
    }

    sealed class MinHeap
    {
        private HeapItem[] a = new HeapItem[524288];
        public int Count = 0;

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public void Clear() { Count = 0; }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public void Push(int f, int g, int state)
        {
            if (Count == a.Length) Array.Resize(ref a, a.Length * 2);
            int i = Count++;
            while (i > 0)
            {
                int p = (i - 1) >> 1;
                if (a[p].f < f || (a[p].f == f && a[p].g <= g)) break;
                a[i] = a[p];
                i = p;
            }
            a[i].f = f;
            a[i].g = g;
            a[i].state = state;
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public HeapItem Pop()
        {
            var top = a[0];
            int n = --Count;
            if (n > 0)
            {
                var last = a[n];
                int lf = last.f, lg = last.g;
                int i = 0;
                while (true)
                {
                    int l = (i << 1) + 1;
                    if (l >= n) break;
                    int r = l + 1;
                    int best = (r < n && (a[r].f < a[l].f || (a[r].f == a[l].f && a[r].g < a[l].g))) ? r : l;
                    if (lf < a[best].f || (lf == a[best].f && lg <= a[best].g)) break;
                    a[i] = a[best];
                    i = best;
                }
                a[i] = last;
            }
            return top;
        }
    }

    static int nx, ny, nl, nTasks, planeSz, totalSz, stateSz;
    static int[] staticObs;
    static int[] viaObs;
    static byte[] staticViaCenter;
    static byte[] layerDir;
    static int[] tasks; // 11 ints per task: [net, sx, sy, sl, tx, ty, tl, isPwr, partnerNet, sReqDir, tReqDir]
    static byte[] proxCost;

    // Track/via ownership uses unique route ID (rid = ti + 1) so even multi-pin branches of the SAME net
    // never overlap (0-deg duplicates) or create 3-way same-layer T-junctions (45/90-deg)!
    static int[] cellOwner;
    static int[] cellCount;
    static int[] diagGuard;
    static int[] diagCount;
    static int[] diagColCount;
    static int[] colOwner;
    static int[] colCount;
    static int[] viaOwner;
    static int[] viaCount;
    static int[] histTrack;
    static int[] histVia;

    static List<int>[] taskNodes;
    static List<int>[] taskDiags;
    static List<int>[] taskVias;
    static int[] taskNet;
    static byte[] taskIsPwr;

    static Dictionary<int, Dictionary<int, int>> multiCell;
    static Dictionary<int, Dictionary<int, int>> multiDiag;
    static Dictionary<int, Dictionary<int, int>> multiCol;
    static Dictionary<int, Dictionary<int, int>> multiVia;

    static int[] gScore;
    static int[] parentState;
    static int[] closedStamp;
    static int runStamp;
    static int[] touched;
    static int touchedCnt;
    static MinHeap heap;

    static readonly int[] dxArr = { -1,  1,  0,  0, -1,  1, -1,  1 };
    static readonly int[] dyArr = {  0,  0, -1,  1, -1, -1,  1,  1 };
    static readonly byte[] axArr = { 1,  1,  2,  2,  3,  3,  3,  3 };
    static readonly bool[] turnOk = new bool[72];  // [inDir * 8 + d]
    static readonly int[] turnCost = new int[72];  // [inDir * 8 + d]

    static int[] bfsQ;
    static int[] bfsStamp;
    static int curBfsStamp;

    static void InitTurnTables()
    {
        for (int inDir = 0; inDir < 9; inDir++)
        {
            for (int d = 0; d < 8; d++)
            {
                int k = inDir * 8 + d;
                if (inDir == 8)
                {
                    turnOk[k] = true;
                    turnCost[k] = 0;
                }
                else
                {
                    int dot = dxArr[inDir] * dxArr[d] + dyArr[inDir] * dyArr[d];
                    // dot > 0 <=> 180-deg straight (inDir == d) OR 135-deg interior angle (45-deg bend)!
                    // dot == 0 (90-deg corner) and dot < 0 (45-deg / 0-deg acute acid trap) are STRICTLY FORBIDDEN!
                    turnOk[k] = (dot > 0);
                    turnCost[k] = (inDir == d) ? 0 : 28;
                }
            }
        }
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static int OctileH(int x, int y, int tx, int ty, int scalePermil)
    {
        int dx = x >= tx ? x - tx : tx - x;
        int dy = y >= ty ? y - ty : ty - y;
        int mn = dx < dy ? dx : dy;
        int mx = dx > dy ? dx : dy;
        int raw = mn * 141 + (mx - mn) * 100;
        return (int)(((long)raw * scalePermil) / 1000);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static void AddCol(int p, int rid)
    {
        colCount[p]++;
        if (colCount[p] == 1) colOwner[p] = rid;
        else if (colOwner[p] != rid)
        {
            if (colOwner[p] > 0)
            {
                var d = new Dictionary<int, int>(4);
                d[colOwner[p]] = colCount[p] - 1;
                d[rid] = 1;
                multiCol[p] = d;
                colOwner[p] = -2;
            }
            else
            {
                var d = multiCol[p];
                int c; d.TryGetValue(rid, out c);
                d[rid] = c + 1;
            }
        }
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static void RemCol(int p, int rid)
    {
        colCount[p]--;
        if (colCount[p] == 0) { colOwner[p] = 0; multiCol.Remove(p); }
        else if (colOwner[p] == -2)
        {
            var d = multiCol[p];
            int c = d[rid] - 1;
            if (c <= 0) d.Remove(rid); else d[rid] = c;
            if (d.Count == 1)
            {
                foreach (var kv in d) colOwner[p] = kv.Key;
                multiCol.Remove(p);
            }
        }
    }

    static void AddCell(int idx, int rid)
    {
        cellCount[idx]++;
        if (cellCount[idx] == 1) cellOwner[idx] = rid;
        else if (cellOwner[idx] != rid)
        {
            if (cellOwner[idx] > 0)
            {
                var d = new Dictionary<int, int>(4);
                d[cellOwner[idx]] = cellCount[idx] - 1;
                d[rid] = 1;
                multiCell[idx] = d;
                cellOwner[idx] = -2;
            }
            else
            {
                var d = multiCell[idx];
                int c; d.TryGetValue(rid, out c);
                d[rid] = c + 1;
            }
        }
        int p = idx % planeSz;
        int y = p / nx;
        int x = p - y * nx;
        AddCol(p, rid);
        if (x > 0) AddCol(p - 1, rid);
        if (x + 1 < nx) AddCol(p + 1, rid);
        if (y > 0) AddCol(p - nx, rid);
        if (y + 1 < ny) AddCol(p + nx, rid);
    }

    static void RemCell(int idx, int rid)
    {
        cellCount[idx]--;
        if (cellCount[idx] == 0) { cellOwner[idx] = 0; multiCell.Remove(idx); }
        else if (cellOwner[idx] == -2)
        {
            var d = multiCell[idx];
            int c = d[rid] - 1;
            if (c <= 0) d.Remove(rid); else d[rid] = c;
            if (d.Count == 1)
            {
                foreach (var kv in d) cellOwner[idx] = kv.Key;
                multiCell.Remove(idx);
            }
        }
        int p = idx % planeSz;
        int y = p / nx;
        int x = p - y * nx;
        RemCol(p, rid);
        if (x > 0) RemCol(p - 1, rid);
        if (x + 1 < nx) RemCol(p + 1, rid);
        if (y > 0) RemCol(p - nx, rid);
        if (y + 1 < ny) RemCol(p + nx, rid);
    }

    static void AddDiag(int idx, int rid)
    {
        diagColCount[idx % planeSz]++;
        diagCount[idx]++;
        if (diagCount[idx] == 1) diagGuard[idx] = rid;
        else if (diagGuard[idx] != rid)
        {
            if (diagGuard[idx] > 0)
            {
                var d = new Dictionary<int, int>(4);
                d[diagGuard[idx]] = diagCount[idx] - 1;
                d[rid] = 1;
                multiDiag[idx] = d;
                diagGuard[idx] = -2;
            }
            else
            {
                var d = multiDiag[idx];
                int c; d.TryGetValue(rid, out c);
                d[rid] = c + 1;
            }
        }
    }

    static void RemDiag(int idx, int rid)
    {
        diagColCount[idx % planeSz]--;
        diagCount[idx]--;
        if (diagCount[idx] == 0) { diagGuard[idx] = 0; multiDiag.Remove(idx); }
        else if (diagGuard[idx] == -2)
        {
            var d = multiDiag[idx];
            int c = d[rid] - 1;
            if (c <= 0) d.Remove(rid); else d[rid] = c;
            if (d.Count == 1)
            {
                foreach (var kv in d) diagGuard[idx] = kv.Key;
                multiDiag.Remove(idx);
            }
        }
    }

    static void AddVia(int p, int rid)
    {
        viaCount[p]++;
        if (viaCount[p] == 1) viaOwner[p] = rid;
        else if (viaOwner[p] != rid)
        {
            if (viaOwner[p] > 0)
            {
                var d = new Dictionary<int, int>(4);
                d[viaOwner[p]] = viaCount[p] - 1;
                d[rid] = 1;
                multiVia[p] = d;
                viaOwner[p] = -2;
            }
            else
            {
                var d = multiVia[p];
                int c; d.TryGetValue(rid, out c);
                d[rid] = c + 1;
            }
        }
    }

    static void RemVia(int p, int rid)
    {
        viaCount[p]--;
        if (viaCount[p] == 0) { viaOwner[p] = 0; multiVia.Remove(p); }
        else if (viaOwner[p] == -2)
        {
            var d = multiVia[p];
            int c = d[rid] - 1;
            if (c <= 0) d.Remove(rid); else d[rid] = c;
            if (d.Count == 1)
            {
                foreach (var kv in d) viaOwner[p] = kv.Key;
                multiVia.Remove(p);
            }
        }
    }

    static void RipUpTask(int t)
    {
        var nodes = taskNodes[t];
        if (nodes.Count == 0) return;
        int rid = t + 1;
        for (int i = 0; i < nodes.Count; i++) RemCell(nodes[i], rid);
        var diags = taskDiags[t];
        for (int i = 0; i < diags.Count; i++) RemDiag(diags[i], rid);
        var vias = taskVias[t];
        for (int i = 0; i < vias.Count; i++) RemVia(vias[i], rid);
        nodes.Clear();
        diags.Clear();
        vias.Clear();
    }

    static bool CheckEndpointReach(int ex, int ey, int el, int net, int rid, bool checkDynamic, int goalIdx, int limit)
    {
        int startNode = el * planeSz + ey * nx + ex;
        if (startNode == goalIdx) return true;
        int stamp = ++curBfsStamp;
        bfsStamp[startNode] = stamp;
        int head = 0, tail = 0;
        bfsQ[tail++] = startNode;
        while (head < tail && tail < limit)
        {
            int cur = bfsQ[head++];
            int cl = cur / planeSz;
            int crem = cur - cl * planeSz;
            int cy = crem / nx;
            int cx = crem - cy * nx;
            int lBase = cl * planeSz;
            for (int d = 0; d < 8 && tail < limit; d++)
            {
                int xx = cx + dxArr[d], yy = cy + dyArr[d];
                if (xx < 1 || xx >= nx - 1 || yy < 1 || yy >= ny - 1) continue;
                int dstP = yy * nx + xx;
                int nxt = lBase + dstP;
                if (bfsStamp[nxt] == stamp) continue;
                if (nxt != goalIdx)
                {
                    int so = staticObs[nxt];
                    if (so != 0 && so != net) continue;
                }
                if (checkDynamic)
                {
                    int co = cellOwner[nxt];
                    if (co != 0 && co != rid) continue;
                    int dg = diagGuard[nxt];
                    if (dg != 0 && dg != rid) continue;
                    if ((viaOwner[dstP] != 0 && viaOwner[dstP] != rid)
                        || (viaOwner[dstP - 1] != 0 && viaOwner[dstP - 1] != rid)
                        || (viaOwner[dstP + 1] != 0 && viaOwner[dstP + 1] != rid)
                        || (viaOwner[dstP - nx] != 0 && viaOwner[dstP - nx] != rid)
                        || (viaOwner[dstP + nx] != 0 && viaOwner[dstP + nx] != rid)) continue;
                }
                if (d >= 4)
                {
                    int sp1 = cy * nx + xx, sp2 = yy * nx + cx;
                    if (staticViaCenter[sp1] != 0 || staticViaCenter[sp2] != 0) continue;
                    int s1 = lBase + sp1, s2 = lBase + sp2;
                    if ((s1 != startNode && s1 != goalIdx && staticObs[s1] != 0 && staticObs[s1] != net)
                        || (s2 != startNode && s2 != goalIdx && staticObs[s2] != 0 && staticObs[s2] != net)) continue;
                    if (checkDynamic)
                    {
                        int co1 = cellOwner[s1], co2 = cellOwner[s2];
                        if ((co1 != 0 && co1 != rid) || (co2 != 0 && co2 != rid)) continue;
                        if (viaOwner[sp1] != 0 || viaOwner[sp2] != 0) continue;
                    }
                }
                if (nxt == goalIdx) return true;
                bfsStamp[nxt] = stamp;
                bfsQ[tail++] = nxt;
            }
            if (cx >= 2 && cx + 2 < nx && cy >= 2 && cy + 2 < ny && (viaObs[crem] == 0 || viaObs[crem] == net))
            {
                if (checkDynamic)
                {
                    int cn = colOwner[crem];
                    if (diagColCount[crem] != 0 || (cn != 0 && cn != rid)) continue;
                    int vc = viaOwner[crem];
                    if ((vc != 0 && vc != rid)
                        || viaOwner[crem - nx - 1] != 0 || viaOwner[crem - nx] != 0 || viaOwner[crem - nx + 1] != 0
                        || viaOwner[crem - 1] != 0                                    || viaOwner[crem + 1] != 0
                        || viaOwner[crem + nx - 1] != 0 || viaOwner[crem + nx] != 0 || viaOwner[crem + nx + 1] != 0) continue;
                }
                for (int nlIdx = 0; nlIdx < nl && tail < limit; nlIdx++)
                {
                    if (nlIdx == cl) continue;
                    int nxt = nlIdx * planeSz + crem;
                    if (bfsStamp[nxt] != stamp && (nxt == goalIdx || staticObs[nxt] == 0 || staticObs[nxt] == net))
                    {
                        if (nxt == goalIdx) return true;
                        bfsStamp[nxt] = stamp;
                        bfsQ[tail++] = nxt;
                    }
                }
            }
        }
        return tail >= limit;
    }

    static bool EndpointsCanEscapeStrict(int t)
    {
        int b11 = t * 11;
        int net = tasks[b11];
        int rid = t + 1;
        int sx = tasks[b11 + 1], sy = tasks[b11 + 2], sl = tasks[b11 + 3];
        int tx = tasks[b11 + 4], ty = tasks[b11 + 5], tl = tasks[b11 + 6];
        int sIdx = sl * planeSz + sy * nx + sx;
        int tIdx = tl * planeSz + ty * nx + tx;
        return CheckEndpointReach(tx, ty, tl, net, rid, true, sIdx, 220)
            && CheckEndpointReach(sx, sy, sl, net, rid, true, tIdx, 220);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static int NeighborSpacingCost(int cOwner, int rid, int partnerNet, bool isPwr, int penPwr, int penSig, ref bool coupled)
    {
        if (cOwner == 0 || cOwner == rid) return 0;
        if (cOwner > 0)
        {
            if (partnerNet != 0 && taskNet[cOwner - 1] == partnerNet)
            {
                coupled = true;
                return 0;
            }
            return (isPwr || taskIsPwr[cOwner - 1] != 0) ? penPwr : penSig;
        }
        return isPwr ? penPwr : penSig;
    }

    static bool RouteSingle(int ti, bool allowCongestion, int presPen, int hScalePermil, int maxExp)
    {
        int b11 = ti * 11;
        int net = tasks[b11];
        int rid = ti + 1;
        int sx = tasks[b11 + 1], sy = tasks[b11 + 2], sl = tasks[b11 + 3];
        int tx = tasks[b11 + 4], ty = tasks[b11 + 5], tl = tasks[b11 + 6];
        bool isPwr = (tasks[b11 + 7] != 0);
        int partner = tasks[b11 + 8];
        int sReqDir = tasks[b11 + 9];
        int tReqDir = tasks[b11 + 10];

        int sIdx = sl * planeSz + sy * nx + sx;
        int tIdx = tl * planeSz + ty * nx + tx;

        if (sIdx == tIdx)
        {
            taskNodes[ti].Add(sIdx);
            AddCell(sIdx, rid);
            return true;
        }

        for (int k = 0; k < touchedCnt; k++)
        {
            int u = touched[k];
            gScore[u] = int.MaxValue;
            parentState[u] = -1;
        }
        touchedCnt = 0;
        heap.Clear();

        int stamp = ++runStamp;
        int startState = sIdx * 9 + sReqDir;
        gScore[startState] = 0;
        touched[touchedCnt++] = startState;
        heap.Push(OctileH(sx, sy, tx, ty, hScalePermil) + (sl == tl ? 0 : 240), 0, startState);

        int foundState = -1;
        int expansions = 0;

        while (heap.Count > 0)
        {
            var cur = heap.Pop();
            int st = cur.state;
            if (closedStamp[st] == stamp) continue;
            closedStamp[st] = stamp;

            int idx = st / 9;
            int inDir = st - idx * 9;

            if (idx == tIdx)
            {
                if (tReqDir == 8 || inDir == 8 || turnOk[inDir * 8 + tReqDir])
                {
                    foundState = st;
                    break;
                }
            }

            int g = cur.g;
            if (++expansions > maxExp) break;

            int l = idx / planeSz;
            int rem = idx - l * planeSz;
            int y = rem / nx;
            int x = rem - y * nx;

            byte ldir = layerDir[l];
            int outerPen = (l == 0 || l == nl - 1) ? 32 : 0;
            int layerBase = l * planeSz;
            int turnBase = inDir * 8;

            for (int d = 0; d < 8; d++)
            {
                if (!turnOk[turnBase + d]) continue;

                int dx = dxArr[d];
                int dy = dyArr[d];
                int xx = x + dx;
                int yy = y + dy;
                if (xx < 1 || xx >= nx - 1 || yy < 1 || yy >= ny - 1) continue;

                int dstP = yy * nx + xx;
                int vIdx = layerBase + dstP;
                int nxtState = vIdx * 9 + d;
                if (closedStamp[nxtState] == stamp) continue;

                if (vIdx == tIdx && tReqDir != 8 && !turnOk[d * 8 + tReqDir]) continue;

                if (vIdx != tIdx)
                {
                    int so = staticObs[vIdx];
                    if (so != 0 && so != net) continue;
                }

                int congCost = 0;
                int co = cellOwner[vIdx];
                if (co != 0 && co != rid)
                {
                    if (!allowCongestion) continue;
                    congCost += presPen + histTrack[vIdx];
                }
                int dgDest = diagGuard[vIdx];
                if (dgDest != 0 && dgDest != rid)
                {
                    if (!allowCongestion) continue;
                    congCost += presPen + histTrack[vIdx];
                }

                int spacingAdj = 0;
                bool coupledToTwin = false;

                bool isDiag = (d >= 4);
                if (isDiag)
                {
                    int shP1 = y * nx + xx;
                    int shP2 = yy * nx + x;
                    if (staticViaCenter[shP1] != 0 || staticViaCenter[shP2] != 0) continue;

                    int shIdx1 = layerBase + shP1;
                    int shIdx2 = layerBase + shP2;

                    int so1 = staticObs[shIdx1];
                    if (shIdx1 != sIdx && shIdx1 != tIdx && so1 != 0 && so1 != net) continue;
                    int so2 = staticObs[shIdx2];
                    if (shIdx2 != sIdx && shIdx2 != tIdx && so2 != 0 && so2 != net) continue;

                    int co1 = cellOwner[shIdx1];
                    if (co1 != 0 && co1 != rid) { if (!allowCongestion) continue; congCost += presPen + histTrack[shIdx1]; }
                    int co2 = cellOwner[shIdx2];
                    if (co2 != 0 && co2 != rid) { if (!allowCongestion) continue; congCost += presPen + histTrack[shIdx2]; }

                    int vos1 = viaOwner[shP1];
                    if (vos1 != 0 && vos1 != rid)
                    {
                        if (!allowCongestion) continue;
                        congCost += presPen + histVia[shP1];
                    }
                    int vos2 = viaOwner[shP2];
                    if (vos2 != 0 && vos2 != rid)
                    {
                        if (!allowCongestion) continue;
                        congCost += presPen + histVia[shP2];
                    }

                    spacingAdj += NeighborSpacingCost(diagGuard[shIdx1], rid, partner, isPwr, 95, 28, ref coupledToTwin);
                    spacingAdj += NeighborSpacingCost(diagGuard[shIdx2], rid, partner, isPwr, 95, 28, ref coupledToTwin);
                }

                // Via clearance at destination
                int vo0 = viaOwner[dstP];
                if (vo0 != 0 && vo0 != rid) { if (!allowCongestion) continue; congCost += presPen + histVia[dstP]; }
                int voL = viaOwner[dstP - 1];
                if (voL != 0 && voL != rid) { if (!allowCongestion) continue; congCost += presPen + histVia[dstP - 1]; }
                int voR = viaOwner[dstP + 1];
                if (voR != 0 && voR != rid) { if (!allowCongestion) continue; congCost += presPen + histVia[dstP + 1]; }
                int voU = viaOwner[dstP - nx];
                if (voU != 0 && voU != rid) { if (!allowCongestion) continue; congCost += presPen + histVia[dstP - nx]; }
                int voD = viaOwner[dstP + nx];
                if (voD != 0 && voD != rid) { if (!allowCongestion) continue; congCost += presPen + histVia[dstP + nx]; }

                // Distance-1 (2W pitch = 0.20mm) + Distance-2 (4W pitch = 0.40mm = TRUE 3W SPACE!) bus spacing
                spacingAdj += NeighborSpacingCost(cellOwner[vIdx - 1],  rid, partner, isPwr, 105, 32, ref coupledToTwin);
                spacingAdj += NeighborSpacingCost(cellOwner[vIdx + 1],  rid, partner, isPwr, 105, 32, ref coupledToTwin);
                spacingAdj += NeighborSpacingCost(cellOwner[vIdx - nx], rid, partner, isPwr, 105, 32, ref coupledToTwin);
                spacingAdj += NeighborSpacingCost(cellOwner[vIdx + nx], rid, partner, isPwr, 105, 32, ref coupledToTwin);

                if (xx >= 2)      spacingAdj += NeighborSpacingCost(cellOwner[vIdx - 2],      rid, partner, isPwr, 38, 11, ref coupledToTwin);
                if (xx + 2 < nx)  spacingAdj += NeighborSpacingCost(cellOwner[vIdx + 2],      rid, partner, isPwr, 38, 11, ref coupledToTwin);
                if (yy >= 2)      spacingAdj += NeighborSpacingCost(cellOwner[vIdx - 2 * nx], rid, partner, isPwr, 38, 11, ref coupledToTwin);
                if (yy + 2 < ny)  spacingAdj += NeighborSpacingCost(cellOwner[vIdx + 2 * nx], rid, partner, isPwr, 38, 11, ref coupledToTwin);

                if (coupledToTwin) spacingAdj -= 10;

                int baseMove = isDiag ? 141 : 100;
                int dirPen = 0;
                if (ldir != 0)
                {
                    if (axArr[d] == ldir) dirPen = 0;
                    else if (isDiag) dirPen = 10;
                    else dirPen = 68;
                }

                int freeHist = histTrack[vIdx] >> 3;
                if (freeHist > 55) freeHist = 55;
                int stepCost = baseMove + turnCost[turnBase + d] + dirPen + outerPen + proxCost[vIdx] + spacingAdj + congCost + freeHist;
                if (stepCost < 92) stepCost = 92;

                int ng = g + stepCost;
                if (ng < gScore[nxtState])
                {
                    if (gScore[nxtState] == int.MaxValue) touched[touchedCnt++] = nxtState;
                    gScore[nxtState] = ng;
                    parentState[nxtState] = st;
                    int h = OctileH(xx, yy, tx, ty, hScalePermil) + (l == tl ? 0 : 240);
                    heap.Push(ng + h, ng, nxtState);
                }
            }

            // Via moves at (x, y) -> resets direction state on destination layer to dir=8!
            int voStat = viaObs[rem];
            if (x >= 2 && x + 2 < nx && y >= 2 && y + 2 < ny && (voStat == 0 || voStat == net))
            {
                bool hardOk = true;
                int viaCong = 0;

                int cn = colOwner[rem];
                bool cleanCol = (diagColCount[rem] == 0) && (cn == 0 || cn == rid);
                int voCenter = viaOwner[rem];
                bool cleanVias = (voCenter == 0 || voCenter == rid)
                    && viaOwner[rem - nx - 1] == 0 && viaOwner[rem - nx] == 0 && viaOwner[rem - nx + 1] == 0
                    && viaOwner[rem - 1] == 0                                 && viaOwner[rem + 1] == 0
                    && viaOwner[rem + nx - 1] == 0 && viaOwner[rem + nx] == 0 && viaOwner[rem + nx + 1] == 0;

                if (!cleanCol || !cleanVias)
                {
                    if (!allowCongestion)
                    {
                        hardOk = false;
                    }
                    else
                    {
                        if (!cleanCol)
                        {
                            for (int cl = 0; cl < nl; cl++)
                            {
                                int bOff = cl * planeSz + rem;
                                int dg0 = diagGuard[bOff];
                                if (dg0 == rid) { hardOk = false; break; }
                                int maxH = -1;
                                if (dg0 != 0) maxH = histTrack[bOff];
                                int co0 = cellOwner[bOff];      if (co0 != 0 && co0 != rid && histTrack[bOff] > maxH) maxH = histTrack[bOff];
                                int co1 = cellOwner[bOff - 1];  if (co1 != 0 && co1 != rid && histTrack[bOff - 1] > maxH) maxH = histTrack[bOff - 1];
                                int co2 = cellOwner[bOff + 1];  if (co2 != 0 && co2 != rid && histTrack[bOff + 1] > maxH) maxH = histTrack[bOff + 1];
                                int co3 = cellOwner[bOff - nx]; if (co3 != 0 && co3 != rid && histTrack[bOff - nx] > maxH) maxH = histTrack[bOff - nx];
                                int co4 = cellOwner[bOff + nx]; if (co4 != 0 && co4 != rid && histTrack[bOff + nx] > maxH) maxH = histTrack[bOff + nx];
                                if (maxH >= 0) viaCong += presPen + maxH;
                            }
                        }
                        if (hardOk && !cleanVias)
                        {
                            for (int dyv = -1; dyv <= 1 && hardOk; dyv++)
                            {
                                int rOff = (y + dyv) * nx + x;
                                for (int dxv = -1; dxv <= 1; dxv++)
                                {
                                    int q = rOff + dxv;
                                    int vo = viaOwner[q];
                                    if (vo == 0) continue;
                                    if (dxv == 0 && dyv == 0)
                                    {
                                        if (vo != rid) viaCong += presPen + histVia[q];
                                    }
                                    else
                                    {
                                        if (vo == rid) { hardOk = false; break; }
                                        viaCong += presPen + histVia[q];
                                    }
                                }
                            }
                        }
                    }
                }

                if (hardOk)
                {
                    int hBase = OctileH(x, y, tx, ty, hScalePermil);
                    int freeViaHist = histVia[rem] >> 3;
                    if (freeViaHist > 80) freeViaHist = 80;
                    int baseViaStep = 260 + viaCong + freeViaHist;
                    for (int nlIdx = 0; nlIdx < nl; nlIdx++)
                    {
                        if (nlIdx == l) continue;
                        int vIdx = nlIdx * planeSz + rem;
                        int nxtViaState = vIdx * 9 + 8;
                        if (closedStamp[nxtViaState] == stamp) continue;
                        if (vIdx != tIdx)
                        {
                            int destSo = staticObs[vIdx];
                            if (destSo != 0 && destSo != net) continue;
                        }
                        int destOuterPen = (nlIdx == 0 || nlIdx == nl - 1) ? 42 : 0;
                        int ng = g + baseViaStep + destOuterPen;
                        if (ng < gScore[nxtViaState])
                        {
                            if (gScore[nxtViaState] == int.MaxValue) touched[touchedCnt++] = nxtViaState;
                            gScore[nxtViaState] = ng;
                            parentState[nxtViaState] = st;
                            int h = hBase + (nlIdx == tl ? 0 : 180);
                            heap.Push(ng + h, ng, nxtViaState);
                        }
                    }
                }
            }
        }

        if (foundState < 0) return false;

        var rev = new List<int>();
        var vias = new HashSet<int>();
        var diags = new HashSet<int>();
        int cst = foundState;
        while (cst >= 0)
        {
            int c = cst / 9;
            rev.Add(c);
            int pst = parentState[cst];
            if (pst >= 0)
            {
                int p = pst / 9;
                int cl2 = c / planeSz, pl2 = p / planeSz;
                if (cl2 != pl2) vias.Add(c - cl2 * planeSz);
                else
                {
                    int cr = c - cl2 * planeSz, pr = p - pl2 * planeSz;
                    int cy2 = cr / nx, cx2 = cr - cy2 * nx;
                    int py2 = pr / nx, px2 = pr - py2 * nx;
                    if (cx2 != px2 && cy2 != py2)
                    {
                        diags.Add(cl2 * planeSz + py2 * nx + cx2);
                        diags.Add(cl2 * planeSz + cy2 * nx + px2);
                    }
                }
            }
            cst = pst;
        }
        rev.Reverse();

        taskNodes[ti] = rev;
        taskDiags[ti] = new List<int>(diags);
        taskVias[ti] = new List<int>(vias);
        for (int i = 0; i < rev.Count; i++) AddCell(rev[i], rid);
        foreach (int dg in taskDiags[ti]) AddDiag(dg, rid);
        foreach (int vp in taskVias[ti]) AddVia(vp, rid);
        return true;
    }

    static bool HasConflict(int t)
    {
        int rid = t + 1;
        var nodes = taskNodes[t];
        if (nodes.Count == 0) return true;

        for (int i = 0; i < nodes.Count; i++)
        {
            int idx = nodes[i];
            if (cellOwner[idx] == -2) return true;
            int dg = diagGuard[idx];
            if (dg != 0 && dg != rid) return true;
            int p = idx % planeSz;
            int y = p / nx;
            int x = p - y * nx;
            if (viaOwner[p] != 0 && viaOwner[p] != rid) return true;
            if (x > 0 && viaOwner[p - 1] != 0 && viaOwner[p - 1] != rid) return true;
            if (x + 1 < nx && viaOwner[p + 1] != 0 && viaOwner[p + 1] != rid) return true;
            if (y > 0 && viaOwner[p - nx] != 0 && viaOwner[p - nx] != rid) return true;
            if (y + 1 < ny && viaOwner[p + nx] != 0 && viaOwner[p + nx] != rid) return true;
        }
        var diags = taskDiags[t];
        for (int i = 0; i < diags.Count; i++)
        {
            int dg = diags[i];
            int co = cellOwner[dg];
            if (co != 0 && co != rid) return true;
            if (viaOwner[dg % planeSz] != 0) return true;
        }
        var vias = taskVias[t];
        for (int i = 0; i < vias.Count; i++)
        {
            int vp = vias[i];
            if (diagColCount[vp] != 0) return true;
            int cn = colOwner[vp];
            if (cn != 0 && cn != rid) return true;
            int y = vp / nx;
            int x = vp - y * nx;
            for (int dy = -1; dy <= 1; dy++)
            {
                int rOff = (y + dy) * nx + x;
                for (int dx = -1; dx <= 1; dx++)
                {
                    int vo = viaOwner[rOff + dx];
                    if (vo == 0) continue;
                    if (dx == 0 && dy == 0)
                    {
                        if (vo != rid) return true;
                    }
                    else
                    {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    static int Main(string[] args)
    {
        if (args.Length < 2) return 2;
        InitTurnTables();

        using (var br = new BinaryReader(File.OpenRead(args[0])))
        {
            nx = br.ReadInt32();
            ny = br.ReadInt32();
            nl = br.ReadInt32();
            nTasks = br.ReadInt32();
            planeSz = nx * ny;
            totalSz = nl * planeSz;
            stateSz = totalSz * 9;
            staticObs = new int[totalSz];
            byte[] rawObs = br.ReadBytes(totalSz * 4);
            Buffer.BlockCopy(rawObs, 0, staticObs, 0, rawObs.Length);
            viaObs = new int[planeSz];
            byte[] rawVia = br.ReadBytes(planeSz * 4);
            Buffer.BlockCopy(rawVia, 0, viaObs, 0, rawVia.Length);
            staticViaCenter = br.ReadBytes(planeSz);
            layerDir = br.ReadBytes(nl);
            tasks = new int[nTasks * 11];
            byte[] rawTasks = br.ReadBytes(nTasks * 11 * 4);
            Buffer.BlockCopy(rawTasks, 0, tasks, 0, rawTasks.Length);
        }

        proxCost = new byte[totalSz];
        for (int l = 0; l < nl; l++)
        {
            int bOff = l * planeSz;
            byte[] dist = new byte[planeSz];
            for (int i = 0; i < planeSz; i++)
                dist[i] = (staticObs[bOff + i] != 0) ? (byte)0 : (byte)4;

            for (int pass = 1; pass <= 3; pass++)
            {
                byte prev = (byte)(pass - 1);
                byte cur = (byte)pass;
                for (int y = 1; y < ny - 1; y++)
                {
                    int row = y * nx;
                    for (int x = 1; x < nx - 1; x++)
                    {
                        int p = row + x;
                        if (dist[p] <= prev) continue;
                        if (dist[p - 1] == prev || dist[p + 1] == prev || dist[p - nx] == prev || dist[p + nx] == prev)
                            dist[p] = cur;
                    }
                }
            }
            for (int i = 0; i < planeSz; i++)
            {
                byte d = dist[i];
                proxCost[bOff + i] = (d == 1) ? (byte)10 : (d == 2) ? (byte)4 : (d == 3) ? (byte)1 : (byte)0;
            }
        }

        cellOwner = new int[totalSz];
        cellCount = new int[totalSz];
        diagGuard = new int[totalSz];
        diagCount = new int[totalSz];
        diagColCount = new int[planeSz];
        colOwner = new int[planeSz];
        colCount = new int[planeSz];
        viaOwner = new int[planeSz];
        viaCount = new int[planeSz];
        histTrack = new int[totalSz];
        histVia = new int[planeSz];

        taskNodes = new List<int>[nTasks];
        taskDiags = new List<int>[nTasks];
        taskVias = new List<int>[nTasks];
        taskNet = new int[nTasks];
        taskIsPwr = new byte[nTasks];
        for (int t = 0; t < nTasks; t++)
        {
            taskNodes[t] = new List<int>();
            taskDiags[t] = new List<int>();
            taskVias[t] = new List<int>();
            taskNet[t] = tasks[t * 11];
            taskIsPwr[t] = (byte)(tasks[t * 11 + 7] != 0 ? 1 : 0);
        }

        multiCell = new Dictionary<int, Dictionary<int, int>>();
        multiDiag = new Dictionary<int, Dictionary<int, int>>();
        multiCol = new Dictionary<int, Dictionary<int, int>>();
        multiVia = new Dictionary<int, Dictionary<int, int>>();

        gScore = new int[stateSz];
        parentState = new int[stateSz];
        closedStamp = new int[stateSz];
        for (int i = 0; i < stateSz; i++) { gScore[i] = int.MaxValue; parentState[i] = -1; }
        touched = new int[stateSz];
        touchedCnt = 0;
        heap = new MinHeap();

        bfsQ = new int[700];
        bfsStamp = new int[totalSz];
        curBfsStamp = 0;

        bool[] taskViable = new bool[nTasks];
        int nonViable = 0;
        for (int t = 0; t < nTasks; t++)
        {
            int b11 = t * 11;
            int net = tasks[b11];
            int rid = t + 1;
            int sIdx = tasks[b11 + 3] * planeSz + tasks[b11 + 2] * nx + tasks[b11 + 1];
            int tIdx = tasks[b11 + 6] * planeSz + tasks[b11 + 5] * nx + tasks[b11 + 4];
            taskViable[t] = CheckEndpointReach(tasks[b11 + 4], tasks[b11 + 5], tasks[b11 + 6], net, rid, false, sIdx, 500)
                         && CheckEndpointReach(tasks[b11 + 1], tasks[b11 + 2], tasks[b11 + 3], net, rid, false, tIdx, 500);
            if (!taskViable[t]) nonViable++;
        }
        if (nonViable > 0) Console.WriteLine("[OctiRouter3D] Precheck trapped tasks=" + nonViable);

        var logPath = args[1] + ".log";
        var logWriter = new StreamWriter(logPath) { AutoFlush = true };
        Action<string> logMsg = (string s) => { Console.WriteLine(s); Console.Out.Flush(); logWriter.WriteLine(s); };

        var sw = Stopwatch.StartNew();
        int strictCap = 120000;
        int congCap = 260000;
        int failStrict = 0;
        for (int t = 0; t < nTasks; t++)
        {
            if (!taskViable[t]) { failStrict++; continue; }
            bool ok = false;
            if (EndpointsCanEscapeStrict(t))
                ok = RouteSingle(t, false, 0, 1280, strictCap);
            if (!ok)
            {
                failStrict++;
                if (!RouteSingle(t, true, 260, 1260, congCap))
                    RouteSingle(t, true, 260, 1080, stateSz);
            }
        }
        logMsg(string.Format("[OctiRouter3D] Pass 0: strict={0}/{1} ({2} ms)", nTasks - failStrict, nTasks, sw.ElapsedMilliseconds));

        var rng = new Random(20261124);
        for (int iter = 1; iter <= 72; iter++)
        {
            int presPen = 200 + iter * 140 + iter * iter * 10;
            var badList = new List<int>();

            for (int t = 0; t < nTasks; t++)
            {
                if (!taskViable[t]) continue;
                if (HasConflict(t))
                {
                    badList.Add(t);
                    int rid = t + 1;
                    var nodes = taskNodes[t];
                    for (int i = 0; i < nodes.Count; i++)
                    {
                        int idx = nodes[i];
                        if (cellOwner[idx] == -2 || (diagGuard[idx] != 0 && diagGuard[idx] != rid))
                            histTrack[idx] += 90 + (iter * 4);
                        int p = idx % planeSz;
                        int y = p / nx, x = p - y * nx;
                        if ((viaOwner[p] != 0 && viaOwner[p] != rid)
                            || (x > 0 && viaOwner[p - 1] != 0 && viaOwner[p - 1] != rid)
                            || (x + 1 < nx && viaOwner[p + 1] != 0 && viaOwner[p + 1] != rid)
                            || (y > 0 && viaOwner[p - nx] != 0 && viaOwner[p - nx] != rid)
                            || (y + 1 < ny && viaOwner[p + nx] != 0 && viaOwner[p + nx] != rid))
                        {
                            histTrack[idx] += 70 + (iter * 3);
                        }
                    }
                    var diags = taskDiags[t];
                    for (int i = 0; i < diags.Count; i++)
                    {
                        int dg = diags[i];
                        int co = cellOwner[dg];
                        if ((co != 0 && co != rid) || viaOwner[dg % planeSz] != 0)
                            histTrack[dg] += 90 + (iter * 4);
                    }
                    var vias = taskVias[t];
                    for (int i = 0; i < vias.Count; i++)
                    {
                        int vp = vias[i];
                        if (diagColCount[vp] != 0 || (colOwner[vp] != 0 && colOwner[vp] != rid))
                            histVia[vp] += 120 + (iter * 5);
                        int y = vp / nx, x = vp - y * nx;
                        for (int dy = -1; dy <= 1; dy++)
                            for (int dx = -1; dx <= 1; dx++)
                            {
                                int np = (y + dy) * nx + (x + dx);
                                int vo = viaOwner[np];
                                if (vo != 0 && ((dx != 0 || dy != 0) || vo != rid))
                                    histVia[np] += 120 + (iter * 5);
                            }
                    }
                }
            }

            if (iter <= 10 || iter % 5 == 0 || badList.Count <= 12)
            {
                logMsg(string.Format("[OctiRouter3D] Iter {0}: contesting={1} ({2} ms)", iter, badList.Count, sw.ElapsedMilliseconds));
            }
            if (badList.Count == 0) break;

            for (int i = badList.Count - 1; i > 0; i--)
            {
                int j = rng.Next(i + 1);
                int tmp = badList[i]; badList[i] = badList[j]; badList[j] = tmp;
            }

            bool allowCong = (iter <= 60);
            int hsFast = allowCong ? 1230 : 1060;
            int iterStrictCap = !allowCong ? 800000 : strictCap;
            foreach (int t in badList)
            {
                if (!HasConflict(t)) continue;
                RipUpTask(t);
                bool ok = false;
                if (EndpointsCanEscapeStrict(t))
                    ok = RouteSingle(t, false, presPen, hsFast, iterStrictCap);
                if (!ok && allowCong)
                {
                    if (!RouteSingle(t, true, presPen, 1230, congCap))
                        RouteSingle(t, true, presPen, 1050, stateSz);
                }
            }
        }

        for (int t = 0; t < nTasks; t++)
        {
            if (!taskViable[t]) continue;
            if (taskNodes[t].Count == 0 || HasConflict(t))
            {
                RipUpTask(t);
                if (!RouteSingle(t, false, 50000, 1000, 900000))
                {
                    tasks[t * 11 + 9] = 8;
                    tasks[t * 11 + 10] = 8;
                    RouteSingle(t, false, 50000, 1000, 900000);
                }
            }
        }

        int unrouted = 0;
        using (var bw = new BinaryWriter(File.Create(args[1])))
        {
            bw.Write(nTasks);
            for (int t = 0; t < nTasks; t++)
            {
                var p = taskNodes[t];
                if (p.Count == 0) unrouted++;
                bw.Write(p.Count);
                for (int k = 0; k < p.Count; k++)
                {
                    int u = p[k];
                    int l = u / planeSz;
                    int rem = u - l * planeSz;
                    int y = rem / nx;
                    int x = rem - y * nx;
                    bw.Write(x);
                    bw.Write(y);
                    bw.Write(l);
                }
            }
            bw.Write(unrouted);
        }
        logMsg(string.Format("[OctiRouter3D] Finished in {0} ms. Unrouted={1}", sw.ElapsedMilliseconds, unrouted));
        logWriter.Close();
        return unrouted == 0 ? 0 : 1;
    }
}
