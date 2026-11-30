// SlabBoard V22 — High-Speed 6-Layer 3D PCB Router with True Single-Net PathFinder Rip-Up & Reroute
using System;
using System.Collections.Generic;
using System.IO;

class FastRouter3D
{
    struct HeapItem
    {
        public int f;
        public int g;
        public int idx;
    }

    class MinHeap
    {
        private HeapItem[] a = new HeapItem[131072];
        public int Count = 0;

        public void Clear() { Count = 0; }

        public void Push(int f, int g, int idx)
        {
            if (Count == a.Length) Array.Resize(ref a, a.Length * 2);
            int i = Count++;
            a[i].f = f; a[i].g = g; a[i].idx = idx;
            while (i > 0)
            {
                int p = (i - 1) >> 1;
                if (a[p].f < f || (a[p].f == f && a[p].g <= g)) break;
                var tmp = a[p]; a[p] = a[i]; a[i] = tmp;
                i = p;
            }
        }

        public HeapItem Pop()
        {
            var top = a[0];
            int n = --Count;
            if (n > 0)
            {
                var last = a[n];
                int i = 0;
                while (true)
                {
                    int l = (i << 1) + 1;
                    if (l >= n) break;
                    int r = l + 1;
                    int best = (r < n && (a[r].f < a[l].f || (a[r].f == a[l].f && a[r].g < a[l].g))) ? r : l;
                    if (last.f < a[best].f || (last.f == a[best].f && last.g <= a[best].g)) break;
                    a[i] = a[best];
                    i = best;
                }
                a[i] = last;
            }
            return top;
        }
    }

    static int Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.Error.WriteLine("Usage: FastRouter3D <in.bin> <out.bin>");
            return 2;
        }

        int nx, ny, nl, nTasks;
        int[] staticObs;
        int[] viaObs;
        byte[] layerDir;
        int[] tasks;

        using (var br = new BinaryReader(File.OpenRead(args[0])))
        {
            nx = br.ReadInt32();
            ny = br.ReadInt32();
            nl = br.ReadInt32();
            nTasks = br.ReadInt32();
            int plane = nx * ny;
            int total = nl * plane;
            staticObs = new int[total];
            byte[] rawObs = br.ReadBytes(total * 4);
            Buffer.BlockCopy(rawObs, 0, staticObs, 0, rawObs.Length);
            viaObs = new int[plane];
            byte[] rawVia = br.ReadBytes(plane * 4);
            Buffer.BlockCopy(rawVia, 0, viaObs, 0, rawVia.Length);
            layerDir = br.ReadBytes(nl);
            tasks = new int[nTasks * 7];
            byte[] rawTasks = br.ReadBytes(nTasks * 7 * 4);
            Buffer.BlockCopy(rawTasks, 0, tasks, 0, rawTasks.Length);
        }

        int planeSz = nx * ny;
        int totalSz = nl * planeSz;

        int[] cellOwner = new int[totalSz];   // >0 single net, -2 conflict, 0 empty
        int[] cellCount = new int[totalSz];
        int[] viaOwner = new int[planeSz];
        int[] viaCount = new int[planeSz];
        int[] histTrack = new int[totalSz];
        int[] histVia = new int[planeSz];

        List<int>[] taskPaths = new List<int>[nTasks];
        List<int>[] taskVias = new List<int>[nTasks];
        int[] taskNet = new int[nTasks];
        for (int t = 0; t < nTasks; t++)
        {
            taskPaths[t] = new List<int>();
            taskVias[t] = new List<int>();
            taskNet[t] = tasks[t * 7];
        }

        Dictionary<int, Dictionary<int, int>> multiCell = new Dictionary<int, Dictionary<int, int>>();
        Dictionary<int, Dictionary<int, int>> multiVia = new Dictionary<int, Dictionary<int, int>>();

        Action<int, int> addCell = (int idx, int net) =>
        {
            cellCount[idx]++;
            if (cellCount[idx] == 1) cellOwner[idx] = net;
            else if (cellOwner[idx] != net)
            {
                if (cellOwner[idx] > 0)
                {
                    var d = new Dictionary<int, int>();
                    d[cellOwner[idx]] = cellCount[idx] - 1;
                    d[net] = 1;
                    multiCell[idx] = d;
                    cellOwner[idx] = -2;
                }
                else
                {
                    var d = multiCell[idx];
                    int c; d.TryGetValue(net, out c);
                    d[net] = c + 1;
                }
            }
        };

        Action<int, int> remCell = (int idx, int net) =>
        {
            cellCount[idx]--;
            if (cellCount[idx] == 0) { cellOwner[idx] = 0; multiCell.Remove(idx); }
            else if (cellOwner[idx] == -2)
            {
                var d = multiCell[idx];
                int c = d[net] - 1;
                if (c <= 0) d.Remove(net); else d[net] = c;
                if (d.Count == 1)
                {
                    foreach (var kv in d) cellOwner[idx] = kv.Key;
                    multiCell.Remove(idx);
                }
            }
        };

        Action<int, int> addVia = (int p, int net) =>
        {
            viaCount[p]++;
            if (viaCount[p] == 1) viaOwner[p] = net;
            else if (viaOwner[p] != net)
            {
                if (viaOwner[p] > 0)
                {
                    var d = new Dictionary<int, int>();
                    d[viaOwner[p]] = viaCount[p] - 1;
                    d[net] = 1;
                    multiVia[p] = d;
                    viaOwner[p] = -2;
                }
                else
                {
                    var d = multiVia[p];
                    int c; d.TryGetValue(net, out c);
                    d[net] = c + 1;
                }
            }
        };

        Action<int, int> remVia = (int p, int net) =>
        {
            viaCount[p]--;
            if (viaCount[p] == 0) { viaOwner[p] = 0; multiVia.Remove(p); }
            else if (viaOwner[p] == -2)
            {
                var d = multiVia[p];
                int c = d[net] - 1;
                if (c <= 0) d.Remove(net); else d[net] = c;
                if (d.Count == 1)
                {
                    foreach (var kv in d) viaOwner[p] = kv.Key;
                    multiVia.Remove(p);
                }
            }
        };

        Action<int> ripUpTask = (int t) =>
        {
            if (taskPaths[t].Count == 0) return;
            int net = taskNet[t];
            foreach (int idx in taskPaths[t]) remCell(idx, net);
            foreach (int vp in taskVias[t]) remVia(vp, net);
            taskPaths[t].Clear();
            taskVias[t].Clear();
        };

        int[] gScore = new int[totalSz];
        int[] parent = new int[totalSz];
        for (int i = 0; i < totalSz; i++) { gScore[i] = int.MaxValue; parent[i] = -1; }
        List<int> touched = new List<int>(131072);
        MinHeap heap = new MinHeap();

        int[] dxArr = { -1, 1, 0, 0 };
        int[] dyArr = { 0, 0, -1, 1 };
        byte[] axArr = { 1, 1, 2, 2 };

        Func<int, bool, int, int, int, bool> routeSingle = (int ti, bool allowCongestion, int presPen, int hWeight, int maxExp) =>
        {
            int net = tasks[ti * 7];
            int sx = tasks[ti * 7 + 1], sy = tasks[ti * 7 + 2], sl = tasks[ti * 7 + 3];
            int tx = tasks[ti * 7 + 4], ty = tasks[ti * 7 + 5], tl = tasks[ti * 7 + 6];

            int sIdx = sl * planeSz + sy * nx + sx;
            int tIdx = tl * planeSz + ty * nx + tx;
            if (sIdx == tIdx)
            {
                taskPaths[ti].Add(sIdx);
                addCell(sIdx, net);
                return true;
            }

            for (int k = 0; k < touched.Count; k++)
            {
                int u = touched[k];
                gScore[u] = int.MaxValue;
                parent[u] = -1;
            }
            touched.Clear();
            heap.Clear();

            gScore[sIdx] = 0;
            touched.Add(sIdx);
            int h0 = (Math.Abs(sx - tx) + Math.Abs(sy - ty)) * hWeight;
            heap.Push(h0, 0, sIdx);

            int found = -1;
            int expansions = 0;

            while (heap.Count > 0)
            {
                var cur = heap.Pop();
                int idx = cur.idx;
                if (idx == tIdx) { found = idx; break; }
                int g = cur.g;
                if (g > gScore[idx]) continue;
                if (++expansions > maxExp) break;

                int l = idx / planeSz;
                int rem = idx % planeSz;
                int y = rem / nx;
                int x = rem % nx;

                byte ldir = layerDir[l];
                int outerPen = (l == 0 || l == nl - 1) ? 18 : 0;

                // 4 orthogonal moves
                for (int d = 0; d < 4; d++)
                {
                    int xx = x + dxArr[d];
                    int yy = y + dyArr[d];
                    if (xx < 1 || xx >= nx - 1 || yy < 1 || yy >= ny - 1) continue;
                    int vIdx = l * planeSz + yy * nx + xx;

                    if (vIdx != tIdx)
                    {
                        int so = staticObs[vIdx];
                        if (so != 0 && so != net) continue;
                    }

                    int congCost = 0;
                    int co = cellOwner[vIdx];
                    if (co != 0 && co != net)
                    {
                        if (!allowCongestion) continue;
                        congCost += presPen + histTrack[vIdx];
                    }

                    int p = yy * nx + xx;
                    int vo0 = viaOwner[p];
                    if (vo0 != 0 && vo0 != net) { if (!allowCongestion) continue; congCost += presPen + histVia[p]; }
                    int voL = viaOwner[p - 1];
                    if (voL != 0 && voL != net) { if (!allowCongestion) continue; congCost += presPen + histVia[p - 1]; }
                    int voR = viaOwner[p + 1];
                    if (voR != 0 && voR != net) { if (!allowCongestion) continue; congCost += presPen + histVia[p + 1]; }
                    int voU = viaOwner[p - nx];
                    if (voU != 0 && voU != net) { if (!allowCongestion) continue; congCost += presPen + histVia[p - nx]; }
                    int voD = viaOwner[p + nx];
                    if (voD != 0 && voD != net) { if (!allowCongestion) continue; congCost += presPen + histVia[p + nx]; }

                    int stepCost = ((ldir == 0 || ldir == axArr[d]) ? 10 : 18) + outerPen + congCost + (histTrack[vIdx] >> 1);
                    int ng = g + stepCost;
                    if (ng < gScore[vIdx])
                    {
                        if (gScore[vIdx] == int.MaxValue) touched.Add(vIdx);
                        gScore[vIdx] = ng;
                        parent[vIdx] = idx;
                        int h = (Math.Abs(xx - tx) + Math.Abs(yy - ty)) * hWeight + (l == tl ? 0 : 30);
                        heap.Push(ng + h, ng, vIdx);
                    }
                }

                // Via moves at (x, y) — drills cleanly through power/GND zones where viaObs allows, exits only onto open destination layers!
                int voStat = viaObs[rem];
                if (x >= 2 && x + 2 < nx && y >= 2 && y + 2 < ny && (voStat == 0 || voStat == net))
                {
                    bool hardOk = true;
                    int viaCong = 0;
                    for (int cl = 0; cl < nl && hardOk; cl++)
                    {
                        int bOff = cl * planeSz + rem;
                        int co0 = cellOwner[bOff]; if (co0 != 0 && co0 != net) { if (!allowCongestion) { hardOk = false; break; } viaCong += presPen + histTrack[bOff]; }
                        int co1 = cellOwner[bOff - 1]; if (co1 != 0 && co1 != net) { if (!allowCongestion) { hardOk = false; break; } viaCong += presPen + histTrack[bOff - 1]; }
                        int co2 = cellOwner[bOff + 1]; if (co2 != 0 && co2 != net) { if (!allowCongestion) { hardOk = false; break; } viaCong += presPen + histTrack[bOff + 1]; }
                        int co3 = cellOwner[bOff - nx]; if (co3 != 0 && co3 != net) { if (!allowCongestion) { hardOk = false; break; } viaCong += presPen + histTrack[bOff - nx]; }
                        int co4 = cellOwner[bOff + nx]; if (co4 != 0 && co4 != net) { if (!allowCongestion) { hardOk = false; break; } viaCong += presPen + histTrack[bOff + nx]; }
                    }
                    if (hardOk)
                    {
                        for (int dy = -1; dy <= 1 && hardOk; dy++)
                        {
                            int rOff = (y + dy) * nx + x;
                            for (int dx = -1; dx <= 1; dx++)
                            {
                                int vo = viaOwner[rOff + dx];
                                if (vo == 0) continue;
                                if (Math.Abs(dx) + Math.Abs(dy) == 1)
                                {
                                    if (!allowCongestion) { hardOk = false; break; }
                                    viaCong += presPen + histVia[rOff + dx];
                                }
                                else if (vo != net)
                                {
                                    if (!allowCongestion) { hardOk = false; break; }
                                    viaCong += presPen + histVia[rOff + dx];
                                }
                            }
                        }
                    }

                    if (hardOk)
                    {
                        for (int nlIdx = 0; nlIdx < nl; nlIdx++)
                        {
                            if (nlIdx == l) continue;
                            int vIdx = nlIdx * planeSz + rem;
                            if (vIdx != tIdx)
                            {
                                int destSo = staticObs[vIdx];
                                if (destSo != 0 && destSo != net) continue;
                            }
                            int ng = g + 36 + viaCong + (histVia[rem] >> 1);
                            if (ng < gScore[vIdx])
                            {
                                if (gScore[vIdx] == int.MaxValue) touched.Add(vIdx);
                                gScore[vIdx] = ng;
                                parent[vIdx] = idx;
                                int h = (Math.Abs(x - tx) + Math.Abs(y - ty)) * hWeight + (nlIdx == tl ? 0 : 30);
                                heap.Push(ng + h, ng, vIdx);
                            }
                        }
                    }
                }
            }

            if (found < 0) return false;

            var rev = new List<int>();
            var vias = new HashSet<int>();
            int c = found;
            while (c >= 0)
            {
                rev.Add(c);
                int p = parent[c];
                if (p >= 0 && (p / planeSz) != (c / planeSz))
                    vias.Add(c % planeSz);
                c = p;
            }
            rev.Reverse();
            taskPaths[ti] = rev;
            taskVias[ti] = new List<int>(vias);
            for (int k = 0; k < rev.Count; k++) addCell(rev[k], net);
            foreach (int vp in taskVias[ti]) addVia(vp, net);
            return true;
        };

        Func<int, bool> hasConflict = (int t) =>
        {
            int net = taskNet[t];
            if (taskPaths[t].Count == 0) return true;
            foreach (int idx in taskPaths[t])
            {
                if (cellOwner[idx] == -2) return true;
                int p = idx % planeSz;
                int x = p % nx, y = p / nx;
                if (viaOwner[p] != 0 && viaOwner[p] != net) return true;
                if (x > 0 && viaOwner[p - 1] != 0 && viaOwner[p - 1] != net) return true;
                if (x + 1 < nx && viaOwner[p + 1] != 0 && viaOwner[p + 1] != net) return true;
                if (y > 0 && viaOwner[p - nx] != 0 && viaOwner[p - nx] != net) return true;
                if (y + 1 < ny && viaOwner[p + nx] != 0 && viaOwner[p + nx] != net) return true;
            }
            foreach (int vp in taskVias[t])
            {
                int x = vp % nx, y = vp / nx;
                for (int dy = -1; dy <= 1; dy++)
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int np = (y + dy) * nx + (x + dx);
                        int vo = viaOwner[np];
                        if (vo == 0) continue;
                        if (Math.Abs(dx) + Math.Abs(dy) == 1 || vo != net) return true;
                    }
            }
            return false;
        };

        // Pass 0: Route strictly without congestion first; fallback to congestion so all tasks enter negotiation!
        int failStrict = 0;
        for (int t = 0; t < nTasks; t++)
        {
            if (!routeSingle(t, false, 0, 13, totalSz))
            {
                failStrict++;
                routeSingle(t, true, 30, 13, totalSz);
            }
        }
        Console.WriteLine("[Router3D] Pass 0: strict=" + (nTasks - failStrict) + "/" + nTasks);

        // True Single-Task Negotiated Congestion (McMurchie & Ebeling PathFinder)
        var rng = new Random(20261124);
        for (int iter = 1; iter <= 90; iter++)
        {
            int presPen = 20 + iter * 18;
            var badList = new List<int>();

            for (int t = 0; t < nTasks; t++)
            {
                if (hasConflict(t))
                {
                    badList.Add(t);
                    int net = taskNet[t];
                    foreach (int idx in taskPaths[t])
                    {
                        if (cellOwner[idx] == -2) histTrack[idx] += 10 + (iter >> 2);
                        int p = idx % planeSz;
                        if (viaOwner[p] != 0 && viaOwner[p] != net) histVia[p] += 14 + (iter >> 2);
                    }
                    foreach (int vp in taskVias[t])
                    {
                        int x = vp % nx, y = vp / nx;
                        for (int dy = -1; dy <= 1; dy++)
                            for (int dx = -1; dx <= 1; dx++)
                            {
                                int np = (y + dy) * nx + (x + dx);
                                int vo = viaOwner[np];
                                if (vo != 0 && (Math.Abs(dx) + Math.Abs(dy) == 1 || vo != net)) histVia[np] += 14 + (iter >> 2);
                            }
                    }
                }
            }

            Console.WriteLine("[Router3D] Iter " + iter + ": contesting=" + badList.Count);
            if (badList.Count == 0) break;

            // Shuffle order so no task permanently starves another!
            for (int i = badList.Count - 1; i > 0; i--)
            {
                int j = rng.Next(i + 1);
                int tmp = badList[i]; badList[i] = badList[j]; badList[j] = tmp;
            }

            // Rip up and reroute ONE task at a time while all other nets stay in place!
            bool allowCong = (iter <= 78);
            int hw = allowCong ? 12 : 10;
            foreach (int t in badList)
            {
                if (!hasConflict(t)) continue;
                ripUpTask(t);
                if (!routeSingle(t, false, presPen, hw, totalSz) && allowCong)
                {
                    routeSingle(t, true, presPen, hw, totalSz);
                }
            }
        }

        // Final Safety Sweep: guarantee 0 overlapping paths in output!
        for (int t = 0; t < nTasks; t++)
        {
            if (taskPaths[t].Count > 0 && hasConflict(t))
            {
                ripUpTask(t);
                routeSingle(t, false, 5000, 10, totalSz);
            }
        }

        int unrouted = 0;
        using (var bw = new BinaryWriter(File.Create(args[1])))
        {
            bw.Write(nTasks);
            for (int t = 0; t < nTasks; t++)
            {
                var p = taskPaths[t];
                if (p.Count == 0) unrouted++;
                bw.Write(p.Count);
                for (int k = 0; k < p.Count; k++)
                {
                    int u = p[k];
                    int l = u / planeSz;
                    int rem = u % planeSz;
                    int y = rem / nx;
                    int x = rem % nx;
                    bw.Write(x);
                    bw.Write(y);
                    bw.Write(l);
                }
            }
            bw.Write(unrouted);
        }
        Console.WriteLine("[Router3D] Finished. Unrouted=" + unrouted);
        return unrouted == 0 ? 0 : 1;
    }
}
