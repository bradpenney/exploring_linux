---
date: "2026-07-26 10:15"
title: "Swap and the OOM Killer: What Happens When Memory Runs Out"
description: "How Linux handles running out of memory: page cache, swap and vm.swappiness, how the OOM killer picks its victim, systemd-oomd, and finding a kill in the logs."
---

# Swap and the OOM Killer

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [System Isolation](namespaces_cgroups.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-layers-triple: __System Isolation__ — step 3 of 3

        ---

        ← [Linux Capabilities: Breaking Up Root](capabilities.md) · **you are here** · *(last step)* →

        [Start the deep dive →](namespaces_cgroups.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 9 of 17

        ---

        ← [Namespaces and cgroups](https://linux.bradpenney.io/efficiency/namespaces_cgroups/) · **you are here** · [What Is a Container, Really?](https://containers.bradpenney.io/day_one/what_is_a_container/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article builds on [Namespaces and cgroups](namespaces_cgroups.md): a cgroup's memory limit is enforced by the same reclaim-then-kill sequence described here for the whole machine.

A service that disappears with no stack trace, no exception and no core dump, its log ending mid-line, has usually been killed by the kernel for lack of memory. The kernel logs every such kill, so checking takes one command:

```bash title="Check for an OOM Kill"
sudo dmesg -T | grep -i "killed process"
```

```text title="What You'll See"
[Fri Jul 24 03:12:07 2026] Out of memory: Killed process 18422 (java) total-vm:4812336kB, anon-rss:3980112kB, file-rss:2048kB, shmem-rss:0kB, UID:1001 pgtables:8124kB oom_score_adj:0
```

![Running sudo dmesg -T piped into grep to find the kernel's OOM-kill log line](../images/terminal/oom_kill.gif)

`dmesg` reads the kernel's log buffer, which most distributions restrict to root (the `kernel.dmesg_restrict` setting), hence `sudo`. The line records a deliberate decision: the system ran out of memory, and the kernel chose this process to kill so that the allocations of everything else could succeed. The process gets `SIGKILL`, so it has no chance to log anything first.

<figure markdown>
![When a process needs more RAM, the kernel escalates, cheapest first. 1, drop clean page cache, which can be re-read from disk later, nearly free. If that is not enough, 2, swap out anonymous pages, slower, with the eagerness set by vm.swappiness. If that is still not enough, 3, the OOM killer kills the process with the highest oom_score. The kill is a decision, not a crash.](../images/memory_swap_oom/escalation.svg){ width="900" }
<figcaption>Cache first, swap second, a kill last.</figcaption>
</figure>

## Where You Might Have Seen This

- **Windows' pagefile:** the same idea as Linux swap, disk space that holds memory pages when RAM runs short, with the same trade of capacity for speed.
- **A server that slows down well before `free -h` shows nothing available:** the kernel starts reclaiming memory and swapping *before* RAM is full.
- **A container that restarts with no application error in its logs:** [`kubectl describe pod` showing `OOMKilled`](https://k8s.bradpenney.io/essentials/pod_failure_states/) is this mechanism, applied to the container's cgroup.
- **A Java service started with `-Xmx` set well below the host's RAM:** a cap on the heap, chosen so the process stays clear of the limits this article describes.

## Swap: RAM's Overflow, Not Its Replacement

A process's memory is virtual: the kernel maps its addresses to physical RAM through page tables, as [The Stack, the Heap, and Virtual Memory](https://cs.bradpenney.io/essentials/stack_heap_virtual_memory/) explains. **Swap** lets some of those pages live somewhere other than RAM: a swap partition or swap file on disk, or, on Fedora by default, `zram`, a compressed area of RAM itself. When a process touches a page that's been swapped out, the kernel pauses it, reads the page back (evicting something else if needed), and resumes it. The process doesn't notice, except that it ran slower.

That slowdown is the trade. Disk, even fast NVMe (Non-Volatile Memory Express) storage, is orders of magnitude slower than RAM for random access. Swap gives the system more room than its RAM, at a latency cost whenever swapped pages are needed again.

```bash title="Check Current Swap Usage"
free -h
```

```text title="Output"
               total        used        free      shared  buff/cache   available
Mem:            15Gi       9.2Gi       1.1Gi       412Mi       5.3Gi        5.9Gi
Swap:          2.0Gi       340Mi       1.7Gi
```

Two columns carry most of the information. **`available`** is the kernel's estimate of how much memory a new program could get without swapping, counting cache it could drop; `free` counts only RAM holding nothing at all. **`buff/cache`** is mostly the page cache: file contents the kernel keeps in RAM because they may be read again, and drops when a process needs the memory. A server with 1.1Gi free and 5.3Gi in `buff/cache` isn't short of memory; the `available` column, 5.9Gi, says so.

### `vm.swappiness`: How Eager the Kernel Is

When the kernel needs to free RAM, it can drop page cache or swap out *anonymous* memory, the memory a process allocates for its own data, which has no file behind it. `vm.swappiness` sets the balance between the two: 0 to 200 on kernels since 5.8 (0 to 100 before), default 60. Lower values favor dropping cache and keeping process memory in RAM; higher values swap process memory out sooner to keep the cache.

```bash title="Check and Set swappiness"
cat /proc/sys/vm/swappiness      # (1)!
sudo sysctl vm.swappiness=10     # (2)!
```

1. Current value: 60 by default on most distributions.
2. Changes it until the next reboot. To keep it, put `vm.swappiness = 10` in a file under `/etc/sysctl.d/`, such as `/etc/sysctl.d/90-swappiness.conf`.

Latency-sensitive services often run with `swappiness` near 1, accepting a smaller page cache so their own memory is almost never swapped out in the middle of a request.

## The OOM Killer: When There's Nowhere Left to Put It

Swap runs out too. When RAM and swap are both exhausted, or there's no swap, the kernel has an allocation it can't satisfy. Its answer is the **OOM (out-of-memory) killer**: choose a process, kill it, and take back its memory, rather than let the whole system stall. The same happens inside a cgroup that reaches its `memory.max`, with the choice limited to that cgroup's processes.

The choice isn't random. Each process has an **`oom_score`**, computed when it's read, mostly from how much memory the process uses (its resident memory, swap and page tables) as a share of the total. A process using 4 GB is a far likelier target than one using 40 MB. The score can be read directly:

```bash title="Check a Process's OOM Score"
cat /proc/<pid>/oom_score
```

It can also be shifted, without changing how much memory the process uses, through `oom_score_adj`, from -1000 to 1000. `choom` (from `util-linux`) reads and sets it:

```bash title="Adjust OOM Killer Priority"
sudo choom -p <pid> -n -1000      # (1)!
choom -p <other_pid> -n 1000      # (2)!
```

1. `-1000` exempts the process: the OOM killer never chooses it. Lowering the value needs privilege, hence `sudo`.
2. `1000` makes the process the first choice. Raising your own processes' value needs no privilege.

For a service, set it in the unit instead (`OOMScoreAdjust=-500` in a drop-in, via `sudo systemctl edit NAME`), so it applies every time the service starts. Kubernetes uses the same value to order kills by a Pod's QoS (Quality of Service) class: `BestEffort` Pods get 1000, `Guaranteed` Pods -997, and `Burstable` Pods something in between.

### systemd-oomd: Acting Before the Kernel

Fedora, and Ubuntu's desktop edition since 22.04, also run **`systemd-oomd`**, which acts earlier than the kernel. It watches memory *pressure*, how much time processes spend waiting for memory, and when a cgroup stays under pressure too long it kills the whole cgroup, such as a desktop application's scope or a service. Its kills don't appear in `dmesg`: they're in the journal, under `journalctl -u systemd-oomd`. `oomctl` shows what it's watching and its limits.

## Why This Matters for Platform Work

The mechanics above lead to four working rules:

- **A process that vanished with no application error is an OOM kill until shown otherwise.** Check the kernel log and `systemd-oomd`'s journal first; the application's own logs won't mention it.
- **Alert on available memory, not free memory.** `free` shrinks as the page cache grows, which is healthy. `MemAvailable` in `/proc/meminfo`, the source of the `available` column, is the number that falls when memory is actually short.
- **Running without swap removes a buffer, not only a slowdown.** Without swap, a spike goes straight from fine to an OOM kill. Kubernetes nodes have traditionally run that way, for predictable latency; it's a trade worth making knowingly.
- **`oom_score_adj` decides the order of kills.** On a Kubernetes node short of memory, `BestEffort` Pods die first and `Guaranteed` Pods last because of the values above. [Resource Requests and Limits](https://k8s.bradpenney.io/essentials/resource_requests_limits/) covers how a Pod lands in each class.

## Common Scenarios

Three situations come up often enough to have a standard response:

=== "Diagnosing a Mystery Restart"

    A process keeps restarting with no application error. Check for an OOM kill before assuming an application bug:

    ```bash title="OOM Kill Investigation"
    sudo dmesg -T | grep -i "killed process"          # (1)!
    journalctl -k -b -1 | grep -i "out of memory"     # (2)!
    journalctl -u systemd-oomd --since today          # (3)!
    ```

    1. The kernel's log since this boot.
    2. The kernel's messages from the *previous* boot, kept by the journal when it's persistent (when `/var/log/journal` exists). Use this when the machine has rebooted since. Reading the system journal needs membership of `wheel` or `adm`, or `sudo`.
    3. Kills by `systemd-oomd`, which never appear in the kernel log.

=== "Protecting a Critical Process"

    A monitoring agent should be among the last things killed, so you can still see what's happening. Set it in the service's unit, so it holds across restarts:

    ```bash title="Protect a Critical Service"
    sudo systemctl edit node_exporter    # (1)!
    # [Service]
    # OOMScoreAdjust=-900
    sudo systemctl restart node_exporter
    ```

    1. Opens an editor for a drop-in file; add the two lines shown. The Prometheus node exporter is used here; its unit is `node_exporter` on Fedora and `prometheus-node-exporter` on Debian and Ubuntu. `-900` makes the agent a very unlikely victim without exempting it completely, so a runaway agent can still be stopped. `sshd` already protects itself: its listening process sets its own value to -1000.

=== "Sizing Swap on a New Server"

    Red Hat's guidance for RHEL is a reasonable starting point: twice the RAM below 2 GB, equal to the RAM from 2 to 8 GB, and at least 4 GB beyond that (more if the machine hibernates). That's enough to absorb a brief spike without hiding a memory leak for hours. Fedora instead creates a `zram` device by default, sized to the RAM up to 8 GB, so `swapon --show` there lists `/dev/zram0` rather than a disk. Latency-critical hosts often go smaller, or to none, choosing predictable performance over the buffer.

## Practice Exercises

??? question "Exercise 1: Reading an OOM Kill Message"

    In the `dmesg` output from the top of this article, what does `anon-rss:3980112kB` tell you, and why does it matter more than `total-vm`?

    ??? tip "Solution"
        `anon-rss` (anonymous resident set size) is the process's own data currently in physical RAM, about 3.8 GB here. `total-vm` (4.6 GB) is its whole virtual address space, which includes memory reserved but never touched and shared libraries, and overstates real use. The OOM killer scores by what is actually resident (plus swap and page tables), which is why `total-vm` is a misleading number to alert on or reason from.

??? question "Exercise 2: swappiness Trade-off"

    A teammate sets `vm.swappiness=0` on every server "to make things faster," reasoning that swapping is always slow. What's the risk?

    ??? tip "Solution"
        `swappiness=0` doesn't turn swapping off. It makes the kernel reclaim page cache first, until cache reclaim can't free enough, and then it swaps or OOM-kills anyway. The risk is losing the cache under pressure: a server that depends on a large, warm page cache for fast file reads sees it thrown away first, slowing input/output-heavy work in order to protect process memory that may not have needed protecting. The right value depends on the workload. To stop swapping entirely, turn swap off (`swapoff`) instead.

## Quick Recap

- Swap extends virtual memory onto disk, at a real latency cost. It's a shock absorber, not a substitute for RAM.
- The `available` column of `free -h`, not `free`, measures how much memory a program could still get.
- `vm.swappiness` balances dropping page cache against swapping process memory; 0 doesn't disable swap.
- The OOM killer acts when RAM and swap are both exhausted, or a cgroup reaches its limit, choosing the process with the highest `oom_score`, which mostly reflects memory use.
- `oom_score_adj` (or `OOMScoreAdjust=` in a unit) protects or sacrifices processes ahead of time; Kubernetes sets it by QoS class.
- `systemd-oomd` kills whole cgroups earlier, on sustained memory pressure, and logs to the journal, not the kernel log.
- A process that vanished with no error: check `sudo dmesg -T` and the `systemd-oomd` journal before anything else.

## What's Next

[What Is a Container, Really?](https://containers.bradpenney.io/day_one/what_is_a_container/), on Exploring Containers, shows namespaces, cgroups and capabilities combined into the containers Podman and Docker run.

---

## Further Reading

### Command References

- `man free`: the tool for reading current memory and swap state.
- `man dmesg` / `man journalctl`: where OOM kill events are logged.
- `man 5 proc`: documents `/proc/<pid>/oom_score` and `oom_score_adj`.
- `man choom`: reading and setting `oom_score_adj`.
- `man systemd-oomd` / `man oomd.conf`: the user-space OOM killer and its limits.

### Deep Dives

- **[Namespaces and cgroups](namespaces_cgroups.md):** how a *container's* memory limit gets enforced by this same kernel mechanism, scoped to one cgroup instead of the whole system.
- **[The Stack, the Heap, and Virtual Memory](https://cs.bradpenney.io/essentials/stack_heap_virtual_memory/):** the virtual-to-physical memory mapping that swap extends onto disk.

### Official Documentation

- [Linux kernel documentation: `vm.swappiness`](https://docs.kernel.org/admin-guide/sysctl/vm.html#swappiness): the kernel's description of `swappiness` and the other memory settings.
