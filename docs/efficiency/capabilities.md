---
date: "2026-07-14 09:30"
title: "Linux Capabilities: Breaking Up Root"
description: "Root is 41 separate privileges on current kernels. Linux capabilities grant one without the rest: the basis of least-privilege services and rootless containers."
---

# Linux Capabilities

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [System Isolation](namespaces_cgroups.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-layers-triple: __System Isolation__ — step 2 of 3

        ---

        ← [Namespaces and cgroups: How Linux Isolates a Process](namespaces_cgroups.md) · **you are here** · [Swap and the OOM Killer](memory_swap_oom.md) →

        [Start the deep dive →](namespaces_cgroups.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article builds on [File Permissions](../essentials/file_permissions.md) and [Users and Groups](../essentials/users_and_groups.md), which cover the classic Unix model: an owner, a group, and the special power of UID 0. Here the subject is how the kernel splits that all-or-nothing power into pieces that can be granted one at a time.

A web server needs one privileged thing: to listen on port 80 or 443, below the 1024 boundary where Linux has traditionally required root. It doesn't need to read other users' files, load kernel modules or change the clock. The traditional answer was still to start it as root, bind the port, and have it switch to an unprivileged user afterward, which works only if the server gets that switch right.

Capabilities make the smaller grant possible. "Root" was never one switch: it's UID 0 passing dozens of separate permission checks in the kernel. **Linux capabilities** split those checks into independent privileges, 41 on current kernels, each covering one class of operation. Instead of "is this process root?", the kernel asks "does this process hold the capability this operation requires?"

The whole article turns on that shift, from one question to a better one:

- **The old question:** are you UID 0? If yes, everything is permitted.
- **The new question:** do you hold `CAP_NET_BIND_SERVICE`? Then you may bind a low port, and nothing else follows from it.

The rest of the article builds on that: which capabilities exist, the sets a process holds them in, attaching them to files, and giving a service the one capability it needs while denying it the other forty.

---

## Where You Might Have Seen This

Windows has the same idea under the name *privileges*: `SeBackupPrivilege`, `SeShutdownPrivilege` and the rest, granted through User Rights Assignment and listed by `whoami /priv`. Linux capabilities are the equivalent, and container tools expose them directly: `podman run --cap-drop` and `--cap-add` (the same flags in Docker) remove or add them. The `s` in the permissions of `/usr/bin/passwd` is the older setuid mechanism that capabilities were designed to replace.

---

## What "Root" Actually Is

When a process running as UID 0 does something privileged (binds a low port, changes a file's owner, loads a kernel module), the kernel doesn't consult a single "is root" flag. Each of those actions has its own check, and each check has a corresponding capability. Full root is a process that holds *all* of them at once.

A few are recognizable from their effects:

| Capability | What it grants |
|------------|----------------|
| `CAP_NET_BIND_SERVICE` | Bind to ports below 1024 |
| `CAP_NET_RAW` | Use raw sockets — what `ping` needs |
| `CAP_CHOWN` | Change the ownership of files |
| `CAP_DAC_OVERRIDE` | Bypass file read/write/execute permission checks |
| `CAP_SETUID` / `CAP_SETGID` | Change process user and group IDs |
| `CAP_KILL` | Send signals to processes you don't own |
| `CAP_SYS_TIME` | Set the system clock |
| `CAP_SYS_ADMIN` | A grab-bag of powerful operations — mount, and much more |

The last one needs a warning. `CAP_SYS_ADMIN` has collected so many unrelated operations over the years that it's often called "the new root": granting it narrows almost nothing. When reducing privilege, treat a need for `CAP_SYS_ADMIN` as a reason to look harder, not as the answer.

Any process's capabilities can be read from `/proc`:

``` bash title="A Process's Capability Bitmasks"
grep Cap /proc/$$/status    # (1)!
# CapInh: 0000000000000000
# CapPrm: 0000000000000000
# CapEff: 0000000000000000
# CapBnd: 000001ffffffffff
# CapAmb: 0000000000000000
```

1. `$$` is your shell's PID, so this reads the shell's capabilities. (`/proc/self/status` would show `grep`'s own, which usually match, but not always.) The five hexadecimal bitmasks are the five capability sets described below; each bit is one capability. An ordinary user's shell holds none: everything is 0 except the bounding set, which still allows all 41.

`capsh`, from the `libcap` package, turns a mask into names:

``` bash title="Decode a Capability Bitmask"
capsh --decode=00000000a80425fb    # (1)!
# 0x00000000a80425fb=cap_chown,cap_dac_override,cap_fowner,cap_fsetid,cap_kill,cap_setgid,cap_setuid,cap_setpcap,cap_net_bind_service,cap_net_raw,cap_sys_chroot,cap_mknod,cap_audit_write,cap_setfcap
```

1. This particular mask is the set Docker gives a container by default: 14 capabilities rather than 41, which is why a container's "root" is weaker than the host's. Podman's default is smaller still.

---

## The Capability Sets

A process holds capabilities in five sets, which interact. The exact rules are in `man 7 capabilities`; what matters day to day is each set's role, because tools and documentation refer to them by name:

- **Permitted** — the capabilities a process is *allowed* to use. The upper bound on its power.
- **Effective** — the capabilities currently *active* and actually checked by the kernel. A process can hold a permitted capability but keep it inactive until needed.
- **Inheritable** — capabilities that can pass across an `execve()` into a new program, in the older inheritance scheme.
- **Ambient** — the modern, saner way to preserve capabilities across `exec` for non-root processes, which inheritable alone couldn't do cleanly.
- **Bounding** — a ceiling on what any program the process starts can gain. Dropping a capability from the bounding set is permanent for that process and all its descendants.

Three of these five constrain each other, each one a ceiling on the next:

<figure markdown>
![Three nested capability sets. Bounding, the fixed ceiling for the process and everything it starts, contains Permitted, what the process is allowed to use, which contains Effective, what is active right now and what the kernel checks. Example capabilities sit at each level: CAP_NET_BIND_SERVICE in Effective; CAP_KILL and CAP_SETUID in Permitted; CAP_SYS_TIME and CAP_NET_RAW only in Bounding. Inheritable and Ambient, which carry capabilities across exec, sit outside the nesting. A capability missing from an outer box can never appear in an inner one.](../images/capabilities/nested_sets.svg){ width="900" }
<figcaption>Bounding caps Permitted, Permitted caps Effective. The kernel checks Effective.</figcaption>
</figure>

Effective can never exceed Permitted. Bounding acts at a specific moment: when a program is started with `execve()`, the new program's permitted set is limited to the bounding set. Dropping a capability from the bounding set doesn't remove it from a process that already holds it; it stops the process, and everything it later starts, from gaining it again. That's why systemd and container runtimes set the bounding set *before* starting the program. Inheritable and Ambient sit outside this nesting: they answer a different question, whether capabilities survive when the process starts a new program.

The bounding set is the one to remember for hardening, because it's a one-way door. A service started with `CAP_SYS_MODULE` dropped from its bounding set can never load a kernel module, and neither can anything it starts, whatever else goes wrong.

---

## File Capabilities: Retiring setuid-root

The classic way to let an unprivileged user run a privileged program is the setuid bit: the program runs as its owner, usually root, whoever starts it ([File Permissions](../essentials/file_permissions.md#special-permission-bits) covers it). It works, but a setuid-root program with a bug hands an attacker *all* of root, not the one power the program needed.

File capabilities are the targeted replacement. You attach specific capabilities to a binary, and the kernel grants only those when it runs: no UID change, no full root.

``` bash title="What a Common Tool Actually Needs"
getcap /usr/bin/ping    # (1)!
```

1. Depending on the distribution, either `/usr/bin/ping cap_net_raw=ep` or no output at all. Both are correct, for the reason below.

`ping` shows privilege reduction in three steps. For decades it was setuid-root: all of root, to send one ICMP packet. Then distributions replaced that with a file capability, exactly `CAP_NET_RAW` and nothing else. The latest step removes even that: on Fedora, for one, `ping` carries no privilege at all, because the kernel can let ordinary users open ICMP echo sockets. The `net.ipv4.ping_group_range` setting controls which groups may, and systemd's defaults open it to everyone (`0 2147483647`). If `getcap` printed nothing, that's why. Each step granted strictly less than the one before.

Granting a capability to a binary is one command:

``` bash title="Grant One Capability to a Binary"
sudo setcap 'cap_net_bind_service=+ep' /usr/local/bin/mywebserver    # (1)!
```

1. Now `mywebserver` can bind port 80 or 443 when run by an ordinary user. `+ep` adds the capability to the file's permitted set and marks it effective, so it's active from the moment the program starts. Remove it with `sudo setcap -r /usr/local/bin/mywebserver`.

The web server from the opening now runs as an unprivileged account with one capability, and a compromise of it gives an attacker the ability to bind low ports, rather than the whole machine.

File capabilities attach to a compiled program, not a script: the kernel ignores them on a script, because the program it actually runs is the interpreter. Don't work around that by putting a capability on `python3` or `bash`, which would give it to every script any user runs with them.

---

## Dropping Capabilities in Practice

Granting one capability is half the job. The other half is taking the rest *away* from processes that would otherwise start with too many. For services, systemd does this, because it sets a service's capability sets before the program starts.

A few directives in a unit file do most of the work:

``` ini title="A Hardened Service Unit (excerpt)"
[Service]
User=webapp                                    # (1)!
AmbientCapabilities=CAP_NET_BIND_SERVICE       # (2)!
CapabilityBoundingSet=CAP_NET_BIND_SERVICE     # (3)!
NoNewPrivileges=yes                            # (4)!
```

1. Run as an unprivileged account, not root.
2. Give the process this one capability even though it isn't root. The ambient set is what carries a capability into a non-root program.
3. The ceiling: this service, and everything it starts, can never hold any other capability.
4. Nothing the service starts can gain privileges, even through a setuid program or one with file capabilities.

Together these describe a service that runs as an ordinary account, can bind a privileged port, and can't do anything else privileged even if its code is exploited: the same function as running it as root, with a small fraction of the exposure. `systemd-analyze security webapp.service` scores a unit's hardening and lists what's still open.

`capsh` lets you experiment: it can drop capabilities and then run a command. Taking away exactly the one capability from the opening problem shows the per-operation check at work:

``` bash title="Drop a Capability and Watch It Bite"
sudo capsh --drop=cap_net_bind_service -- -c 'python3 -m http.server 80'    # (1)!
```

1. `--drop` removes the capability from the bounding set, and `capsh` then starts `bash`, which starts Python. Python runs as root, with every other capability, yet the bind fails with `PermissionError: [Errno 13] Permission denied`, because the one capability that operation checks for is gone. Without `--drop`, it binds and serves. Without `sudo`, the same experiment works inside namespaces: `unshare --user --map-root-user --net capsh --drop=cap_net_bind_service -- -c 'python3 -m http.server 80'` fails the same way, and serves without the `--drop`.

---

## Why This Matters Beyond One Service

Capabilities are the privilege part of process isolation, and much of container security rests on them. A container that "runs as root" is less alarming than it sounds when that root holds a small capability set, as the Docker default above shows, and it can be cut further with `--cap-drop=all` and only the needed capabilities added back. A rootless container goes further: combined with the user namespace from [Namespaces and cgroups](namespaces_cgroups.md), its processes are root over their own isolated resources and hold no capabilities on the host at all.

The question is the same for a systemd service, a web server or a container: what's the smallest set of capabilities this workload needs, and is everything else denied?

---

## Common Pitfalls

!!! warning "Where capabilities trip people up"
    - **`CAP_SYS_ADMIN` is not "a small privilege."** It bundles so many operations that granting it is close to granting root. If a fix calls for it, look harder for a narrower capability first.
    - **Nothing can grant past the bounding set.** A capability dropped from it can't come back for that process or anything it starts, by design. Dropping it doesn't strip a capability the process already holds, though; set the bounding set before the program starts, as systemd does.
    - **File capabilities need a filesystem that keeps and honors them.** They're stored in extended attributes, and the kernel ignores them on a filesystem mounted `nosuid`. `/tmp` is often mounted that way (it is on Fedora): `getcap` still shows the capability, but the program runs without it.
    - **Permitted and effective are different states.** A process can hold a capability in its permitted set but keep it out of effective until the moment it needs it, so holding a capability doesn't mean it's in use.

---

## Quick Reference

| Task | Command |
|------|---------|
| Show a binary's file capabilities | `getcap /path/to/binary` |
| Grant a capability to a binary | `sudo setcap 'cap_net_bind_service=+ep' /path/to/binary` |
| Remove all file capabilities | `sudo setcap -r /path/to/binary` |
| Show a process's capability sets | `grep Cap /proc/<pid>/status` (`$$` for your shell) |
| Score a service's hardening | `systemd-analyze security NAME.service` |
| Decode a capability bitmask | `capsh --decode=<hex>` |
| Test with a capability dropped | `sudo capsh --drop=cap_net_bind_service -- -c '...'` |
| List every capability by name | `capsh --print` or `man 7 capabilities` |
| Restrict a service's ceiling | `CapabilityBoundingSet=` in a systemd unit |

---

## Practice Exercises

??? question "Exercise 1: See what a common tool actually needs"
    Check what privilege `ping` carries on your distribution, then read your own shell's effective capability set. Interpret both results: why might `getcap` print nothing for `ping`, and why is your interactive shell's effective set all zeros?

    ??? tip "Solution"
        ``` bash title="Inspect Real Capabilities"
        getcap /usr/bin/ping                    # (1)!
        sysctl net.ipv4.ping_group_range        # (2)!
        grep Cap /proc/$$/status                # (3)!
        capsh --decode=<CapEff-value>           # (4)!
        ```

        1. Either `cap_net_raw=ep` (one capability, not full root) or nothing at all — both are valid answers on current distributions.
        2. If `getcap` printed nothing, this shows why: a range like `0 2147483647` means every group, so every user, can open unprivileged ICMP echo sockets, and `ping` needs no privilege at all.
        3. Your shell's five capability bitmasks.
        4. Decode the `CapEff` value into names.

        **Explanation:** `ping` needs either a raw socket or an unprivileged ICMP socket, whichever the system offers, so it holds either exactly `CAP_NET_RAW` or nothing. An ordinary user's shell has an effective set of all zeros: no capabilities, because an unprivileged process gets none unless something grants them.

??? question "Exercise 2: Grant and revoke a single capability"
    Copy a harmless program into your home directory, give it the low-port-bind capability, confirm it, then take it away again. Only `setcap` needs `sudo`; the program itself never runs as root.

    ??? tip "Solution"
        ``` bash title="Add Then Remove a Capability"
        cp /usr/bin/sleep ~/sleep-copy                              # (1)!
        sudo setcap 'cap_net_bind_service=+ep' ~/sleep-copy         # (2)!
        getcap ~/sleep-copy                                         # (3)!
        sudo setcap -r ~/sleep-copy                                 # (4)!
        getcap ~/sleep-copy                                         # (5)!
        rm ~/sleep-copy
        ```

        1. A throwaway copy that's safe to modify. Not in `/tmp`: where `/tmp` is mounted `nosuid`, a capability set there is shown but never takes effect.
        2. Attach the capability.
        3. Confirms `/home/jsmith/sleep-copy cap_net_bind_service=ep`.
        4. Remove all file capabilities.
        5. Prints nothing: the capability is gone.

        **Explanation:** One specific, named privilege was added to a program and removed again, without the program ever running as root. That's what file capabilities offer over setuid: a precise, reversible grant instead of all or nothing.

---

## What's Next

[Swap and the OOM Killer](memory_swap_oom.md) is next: what the kernel does when memory runs out, and how it chooses which process to kill.

---

## Further Reading

### Command References

- `man 7 capabilities` — every capability, the operations it governs, and the exact rules for the five sets
- `man 1 setcap` and `man 1 getcap` — attaching and reading file capabilities
- `man 1 capsh` — inspecting, decoding, and experimenting with capability sets

### Deep Dives

- [File Permissions](../essentials/file_permissions.md) — the setuid bit and the classic model capabilities refine
- [Namespaces and cgroups](namespaces_cgroups.md) — the visibility and resource dimensions that complete process isolation

### Official Documentation

- [man7.org: capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html) — the capabilities manual page online
- [systemd.exec — Capabilities](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#Capabilities) — how `CapabilityBoundingSet` and `AmbientCapabilities` shape a service
