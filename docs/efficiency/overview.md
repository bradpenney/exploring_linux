---
date: "2026-07-30 12:00"
title: "Linux Efficiency: Namespaces, cgroups & Process Isolation"
description: "The kernel mechanisms that isolate and limit a Linux process: namespaces, cgroups, capabilities, and the memory management that decides what is killed when RAM runs out."
---

# Efficiency

Efficiency goes underneath the commands from [Essentials](../essentials/overview.md), into the kernel mechanisms that decide what a process can see, how much it can use, and what it's allowed to do. Containers are built from these same mechanisms, so they explain both how a Podman or Kubernetes container is isolated and how to diagnose one that misbehaves.

The published part of Efficiency is the System group:

<div class="grid cards" markdown>

-   :material-monitor: **[System](namespaces_cgroups.md)**

    ---

    [Namespaces and cgroups](namespaces_cgroups.md), the mechanisms that isolate a process and limit its resources; [Linux capabilities](capabilities.md), which split root's power into 41 separate privileges on current kernels; and [swap and the OOM killer](memory_swap_oom.md), what happens when memory runs out.

</div>

---

## What's Next

Start with [Namespaces and cgroups](namespaces_cgroups.md): the other two articles build on it.
