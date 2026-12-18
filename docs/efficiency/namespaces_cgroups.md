---
date: "2026-07-14 09:00"
title: "Namespaces and cgroups: How Linux Isolates a Process"
description: "What the kernel uses to decide what a process can see and how much it can consume — namespaces for visibility, cgroups for limits, the primitives behind every container."
---

# Namespaces and cgroups

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [System Isolation](namespaces_cgroups.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-layers-triple: __System Isolation__ — step 1 of 3

        ---

        ← *(first step)* · **you are here** · [Linux Capabilities: Breaking Up Root](capabilities.md) →

        [Start the deep dive →](namespaces_cgroups.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 8 of 17

        ---

        ← [Linux Processes](https://linux.bradpenney.io/essentials/processes/) · **you are here** · [Where Your Memory Actually Goes: Swap and the OOM Killer](https://linux.bradpenney.io/efficiency/memory_swap_oom/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article goes one layer beneath [Processes](../essentials/processes.md), which covers listing and controlling running programs. Here the subject is what the kernel uses to decide what each of those programs can *see* and *use*: the two mechanisms that, together with capabilities, make up a container.

Put two processes on the same machine. The first runs `ps aux` and sees every other process on the box, every mounted filesystem, every network interface. The second runs the same command and sees four processes, one filesystem, and a network interface it doesn't recognize. Same kernel, same hardware, no virtual machine anywhere.

The difference is two kernel features that most container users rely on without naming them: **namespaces** and **cgroups**, usually met secondhand through Podman, Docker or systemd. Meeting them only through those tools is where the idea that "a container is a lightweight VM" comes from, and it's wrong for a specific reason: there's no second kernel, only these two features applied to ordinary processes.

Isolation on Linux is two independent questions, answered by two different mechanisms:

- **What can this process see?** Namespaces.
- **How much can this process consume?** cgroups.

A process can sit in its own namespace with no resource limits, or be capped by a cgroup while sharing the host's full view of the system; the two are independent. Each gets its own walkthrough below, followed by what happens when you combine them.

---

## Where You Might Have Seen This

A memory limit on a container (`podman run --memory 512m`, Docker's `-m 512m`, or a Kubernetes Pod's `resources.limits.memory`) is a cgroup setting, and a container's private hostname and process list are namespaces. Windows has close relatives: Job Objects cap a group of processes' memory and CPU much as cgroups do, and Windows Server containers isolate processes in the same spirit. This article is the Linux machinery underneath those tools, without the wrapper.

---

## Namespaces: Controlling What a Process Can See

A namespace wraps one global system resource, such as the process list or the network stack, so that the processes inside it see their own private copy. They still run on the same kernel; they're shown a narrower view of it.

Linux has eight namespace types, each covering one category of "what you can see":

| Namespace | What it isolates | The illusion it creates |
|-----------|------------------|-------------------------|
| **mount** (`mnt`) | The set of mounted filesystems | Its own root filesystem and mount table |
| **PID** | Process IDs | Its own PID 1 and process tree |
| **network** (`net`) | Interfaces, routes, firewall rules, ports | Its own network stack |
| **UTS** | Hostname and domain name | Its own hostname |
| **IPC** | Shared memory, semaphores, message queues | Its own IPC objects |
| **user** | User and group ID mappings | Root inside, unprivileged outside |
| **cgroup** | The cgroup hierarchy root | Its own view of the resource tree |
| **time** | The boot and monotonic clocks | Its own uptime offset |

Every process is in a namespace of each type. On a normal system they're all in the *same* namespaces, the host's, which is why everything can see everything. Create a new namespace and move a process into it, and that process's view narrows to whatever that namespace contains.

### Seeing the namespaces a process is in

Each process exposes its namespace membership under `/proc`:

``` bash title="A Process's Namespace Membership"
ls -l /proc/self/ns/    # (1)!
```

1. Output: one symbolic link per namespace type, each pointing at an identifier like `net:[4026531840]` (an inode number). Two processes with the *same* number share that namespace; different numbers mean they're isolated from each other on that axis. `self` is whichever process reads the path, here `ls`, which shares the namespaces of the shell that started it.

![Running ls -l /proc/self/ns/ to list this process's namespace membership, one symlink per namespace type](../images/terminal/proc_ns.gif)

The `lsns` command reads the same information for the whole system and groups it:

``` bash title="List Every Network Namespace"
lsns --type net    # (1)!
```

1. Lists each network namespace, its identifier, how many processes are in it, and the command that created it. Without `sudo`, `lsns` shows only namespaces your own processes are in. On a plain server there's one; on a host running containers, usually one per container (a Kubernetes Pod's containers share one).

### Creating one yourself

No container tooling is needed to make a namespace; `unshare` does it directly. This creates a new PID and mount namespace, then starts a shell inside them:

``` bash title="Enter a New PID + Mount Namespace"
sudo unshare --pid --fork --mount-proc bash    # (1)!
```

1. `--pid` creates a new PID namespace, `--fork` runs the shell as a child inside it (the new namespace's first process becomes its PID 1), and `--mount-proc` mounts a fresh `/proc` in a new mount namespace, so `ps` reads the new view rather than the host's.

Without `sudo`, add a user namespace: `unshare --user --map-root-user --pid --fork --mount-proc bash` does the same as an ordinary user, who appears as root inside. Ubuntu 24.04 and later restrict unprivileged user namespaces through AppArmor, so there the `sudo` form may be the one that works.

Inside that shell, run `ps aux`:

``` bash title="Inside the New Namespace"
ps aux    # (1)!
```

1. You'll see two processes: `bash` as **PID 1** and the `ps` command itself. The hundreds of processes running on the host are still there; this shell can't see them, because a PID namespace shows only the processes created inside it.

The kernel is scheduling the same processes on the same CPUs; it's showing this shell a filtered process table. Exit the shell and the namespace is torn down, because the last process in it is gone.

### The user namespace earns a special mention

Most namespaces hide things. The **user namespace** *remaps* identity instead: a process can be UID 0, root, inside its user namespace while mapping to an ordinary unprivileged UID on the host. Running `id` after `unshare --user --map-root-user` prints `uid=0(root)`; the files that "root" creates are owned on the host by the user who ran `unshare`.

That remapping is the foundation of rootless containers, which is how Podman runs when started by an ordinary user. A process that is root inside its namespace can act as root over its own isolated resources, but holds no privilege on the host, so a compromise of it gets an attacker much less. What "acting as root" is made of is the subject of [Linux capabilities](capabilities.md), the next article.

---

## cgroups: Controlling What a Process Can Consume

Namespaces control what a process can see, and say nothing about how much it can take. A process alone in every namespace can still use all the CPU and memory on the machine, starving everything else. Limiting that is the job of the second mechanism.

**Control groups**, or cgroups, organize processes into a hierarchy and enforce resource limits on each group. Where a namespace hides resources, a cgroup meters them.

Modern systems use **cgroup v2**, a single unified hierarchy mounted at `/sys/fs/cgroup`. It's a real filesystem: directories are groups, and the files inside them are the knobs and gauges.

``` bash title="Available cgroup Controllers"
cat /sys/fs/cgroup/cgroup.controllers    # (1)!
```

1. Output: the available controllers, typically `cpu io memory pids` and a few more. Each controller governs one class of resource.

The controllers you'll reach for most:

- **memory** — cap the group's memory with `memory.max`. When the group reaches it, the kernel reclaims memory from the group, including by swapping it out, and if that isn't enough, the OOM (out-of-memory) killer kills a process inside the group. Swap has its own limit, `memory.swap.max`.
- **cpu** — set a ceiling with `cpu.max` (a quota-per-period pair) or a relative share with `cpu.weight`.
- **pids** — cap the number of processes with `pids.max`, which stops a fork bomb from taking down the host.
- **io** — throttle disk bandwidth and operations per group with `io.max`, or share it by weight with `io.weight`.

### systemd is already doing this

On current distributions, **systemd manages the cgroup hierarchy**, so `/sys/fs/cgroup` is rarely edited by hand. Every service systemd starts gets its own cgroup, and so does every user session, which is why setting a service's limits and setting its cgroup's limits are the same job.

``` bash title="Inspect systemd's cgroup Tree"
systemctl status sshd    # (1)!
systemd-cgls             # (2)!
systemd-cgtop            # (3)!
```

1. Look for the `CGroup:` line; it names the cgroup this service's processes live in. The SSH service is `sshd` on the RHEL family and `ssh` on Debian and Ubuntu.
2. Prints the full cgroup tree as a hierarchy, so you can see how systemd has grouped every service and user session.
3. Live resource usage per cgroup, like `top` but grouped by service rather than by process.

Setting a limit on a service takes one command, and systemd writes the cgroup file for you:

``` bash title="Cap a Service's Memory"
sudo systemctl set-property --runtime nginx.service MemoryMax=512M    # (1)!
```

1. Caps `nginx` and everything it starts at 512&nbsp;MiB: systemd writes `536870912` into the service's `memory.max`. `--runtime` makes the change last until the next reboot; without it, `set-property` also saves it permanently as a drop-in file under `/etc/systemd/system.control/`. For a lasting limit, putting `MemoryMax=` in the unit's own drop-in (`systemctl edit nginx`) keeps it with the rest of the service's configuration.

### Watching a limit bite

The limit can be tested without special tooling. `systemd-run --scope` runs a command in a new, temporary cgroup with whatever limits you give it, here around a shell that grows an array forever:

``` bash title="Enforce a Memory Cap on a One-Off Command"
systemd-run --user --scope -p MemoryMax=50M -p MemorySwapMax=0 \
  bash -c 'a=(); while true; do a+=($(seq 1 100000)); done'    # (1)!
```

1. `--user` runs it in your own part of the hierarchy, so no `sudo` is needed. On a test machine with swap, the shell was killed by the OOM killer after 0.3 seconds, and nothing outside its cgroup was touched. Without `MemorySwapMax=0`, the same command ran until it was stopped, 25 seconds later, having pushed 2.3&nbsp;GB into swap: `MemoryMax` limits RAM, not swap. Container runtimes usually set both limits together for this reason.

`journalctl --user -n 5` shows the result: `The kernel OOM killer killed some processes in this unit`.

---

## Putting Them Together

Now the two questions have two answers, and they compose cleanly:

<figure markdown>
![Three separate controls on one process. Namespaces decide what it can see: its own PID tree, filesystem, network and hostname. cgroups decide how much it can use: capped CPU, memory, process count and I/O. Capabilities decide what it may do: least privilege instead of all-or-nothing root. Containers are these three, configured together.](../images/namespaces_cgroups/three_lenses.svg){ width="900" }
<figcaption>Three independent kernel features; a container is all three applied to one process tree.</figcaption>
</figure>

Take an ordinary process. Give it its own namespaces, so it sees a private filesystem, process tree and network. Put it in a cgroup, so it can't starve its neighbors. Strip it down to only the privileges it needs. That, feature by feature, is a **container**. The kernel has no "container" object; the word is shorthand for processes set up with this combination. Real runtimes add two more layers, a seccomp filter that limits which system calls the process may make and an SELinux or AppArmor policy, but the core is what you just did by hand. Podman and Docker automate it in one command. [What Is a Container, Really?](https://containers.bradpenney.io/day_one/what_is_a_container/) on Exploring Containers picks up from here, from the tooling side.

Seen this way, a few common beliefs fall away. A container isn't a lightweight VM: there's no second kernel and no emulated hardware, only a filtered view and a resource limit. A program that works on the host but not in its container is usually seeing something different through a namespace: other files, another network. And a container that "ate all the RAM" had no cgroup memory limit.

---

## Common Pitfalls

!!! warning "Where isolation surprises people"
    - **A PID namespace needs a PID 1.** If the process you run as PID 1 doesn't reap its children, zombie processes pile up inside the namespace. This is why container images often need a lightweight init.
    - **cgroup v1 and v2 are different.** Older material describes v1's several separate hierarchies; current distributions (RHEL 9, Debian 11 and Ubuntu 21.10 onward) use v2's single unified hierarchy. Check with `stat -fc %T /sys/fs/cgroup`: `cgroup2fs` means v2.
    - **Namespaces don't imply limits.** A process can be fully namespace-isolated and still use the whole machine. Visibility and consumption are separate; limits need cgroups.
    - **A memory limit without a swap limit leaks into swap.** As the test above showed, `MemoryMax` alone lets a group swap instead of being stopped; set `MemorySwapMax` too when the limit must hold.
    - **Editing `/sys/fs/cgroup` by hand fights systemd.** systemd owns the hierarchy. Use `systemctl set-property` or a unit drop-in, so the change is recorded and isn't reverted.
    - **A stopped container still exists on disk.** `podman stop` (or `docker stop`) ends its processes, and with them its namespaces, which exist only while something uses them. The container's writable layer and settings remain, so `start` resumes it; `rm` deletes them. Data in a volume survives even that.

---

## Quick Reference

| Task | Command |
|------|---------|
| List a process's namespaces | `ls -l /proc/<pid>/ns/` |
| List all namespaces of a type | `lsns --type net` |
| Enter a new PID + mount namespace | `sudo unshare --pid --fork --mount-proc bash` |
| Show available cgroup controllers | `cat /sys/fs/cgroup/cgroup.controllers` |
| View the cgroup tree | `systemd-cgls` |
| Live per-cgroup resource usage | `systemd-cgtop` |
| Cap a service's memory (until reboot) | `systemctl set-property --runtime NAME.service MemoryMax=512M` |
| Run a one-off command in a capped scope | `systemd-run --user --scope -p MemoryMax=50M -p MemorySwapMax=0 CMD` |
| Check cgroup version | `stat -fc %T /sys/fs/cgroup` |

---

## Practice Exercises

??? question "Exercise 1: Watch a PID namespace lie to you"
    Enter a new PID namespace, note the PID your shell reports, then find that same shell's real PID from the host. What accounts for the two different numbers?

    ??? tip "Solution"
        ``` bash title="Compare the Two Views"
        sudo unshare --pid --fork --mount-proc bash    # (1)!
        echo $$                                         # (2)!
        # (from another terminal, on the host)
        ps -ef --forest | grep -A 1 '[u]nshare'         # (3)!
        ```

        1. Start a shell in a fresh PID namespace.
        2. Inside it, the shell's PID is **1**, and `ps aux` shows almost nothing.
        3. On the host, the `unshare` process and, on the next line, its child: the same shell, with an ordinary PID among hundreds of others.

        **Explanation:** It's one process, shown through two namespaces. A PID namespace only displays processes created within it, so inside it your shell is the first (and nearly only) process; the host sees the full table it's really part of.

??? question "Exercise 2: Prove a cgroup limit is enforced"
    Run a memory-hungry command inside a scope capped at 50&nbsp;MB while watching per-cgroup usage in another terminal. Confirm that only that scope is affected when it hits the ceiling.

    ??? tip "Solution"
        ``` bash title="Cap and Observe"
        systemd-cgtop                                                   # (1)!
        systemd-run --user --scope -p MemoryMax=50M -p MemorySwapMax=0 \
          bash -c 'a=(); while true; do a+=($(seq 1 100000)); done'    # (2)!
        journalctl --user -n 5                                          # (3)!
        ```

        1. Start this in a second terminal first, sorted by memory (`m`).
        2. The memory-eater, in a 50&nbsp;MiB scope with no swap allowed.
        3. Afterward: the OOM kill, recorded against the scope.

        **Explanation:** The scope's memory rises to about 50&nbsp;MiB and the kernel kills the shell, while every other cgroup is untouched. Try it once without `-p MemorySwapMax=0` (and stop it with `Ctrl+C`): the scope's swap use climbs instead, and nothing is killed.

---

## What's Next

[Linux Capabilities: Breaking Up Root](capabilities.md) is next: the third control, what a process is *allowed to do*, with root's power split into separate privileges.

---

## Further Reading

### Command References

- `man 7 namespaces` — every namespace type, and the system calls that create and join them
- `man 1 unshare` and `man 1 lsns` — creating and inspecting namespaces
- `man 5 systemd.resource-control` — every cgroup property systemd exposes (`MemoryMax`, `CPUQuota`, `TasksMax`, and more)

### Deep Dives

- [Processes](../essentials/processes.md) — the PID, parent/child tree, and signals these namespaces isolate
- [Linux Capabilities: Breaking Up Root](capabilities.md) — the privilege dimension of process isolation

### Official Documentation

- [The Linux Kernel: cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) — the kernel's reference for the unified hierarchy and every controller
- [man7.org: namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html) — the namespaces manual page online
