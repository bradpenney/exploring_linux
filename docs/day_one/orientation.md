---
date: "2025-11-21 16:34"
title: First 60 Seconds - Linux Server Orientation
description: Your first minute on a Linux server - who you are, which machine this is, how healthy it is, and who else is logged in - using only read-only commands.
---

# First 60 Seconds: Orientation

!!! tip "Part of Day One"
    This is the second article in the [Day One: Getting Started](overview.md) series. If you just got Linux access, start with [Getting Access](getting_access.md) first.

The SSH connection worked, and a prompt is waiting on an unfamiliar Linux server:

``` text title="A Typical Prompt"
[jsmith@prod-web-01 ~]$
```

That's the default prompt on the Red Hat Enterprise Linux (RHEL) family. Debian and Ubuntu show the same three facts in a different order, `jsmith@prod-web-01:~$`: your username, the server's short name, and the directory you're in (`~` means your home directory). The prompt already answers part of the first question; a handful of read-only commands answer the rest.

The first minute on a server is for learning where you are before you touch anything, the way you'd find the exits in a new building before rearranging the furniture.

---

## The Orientation Workflow

Four questions cover what you need to know, and each one has a short group of commands that only read information:

<figure markdown>
![Four questions to answer in your first minutes on a new server, all with read-only commands. 1, who am I: whoami and id show your user and groups. 2, what is this box: hostname and cat /etc/os-release show its name and distribution. 3, how healthy is it: free -h, df -h / and uptime show memory, disk and load. 4, who else is here: w shows other sessions and what they are running.](../images/orientation/four_questions.svg){ width="900" }
<figcaption>Four questions, four groups of read-only commands. Nothing here changes the server.</figcaption>
</figure>

The cards below take the questions one at a time, with what each command's output means.

---

## What You Need to Check

Each card says why the question matters, then shows the commands and how to read their output:

<div class="grid cards" markdown>

-   :material-account: **Your Identity**

    ---

    **Why it matters:** Your privilege level decides what a mistake could damage. Can you run commands as the administrator with `sudo`?

    ``` bash title="✅ Safe: Check Who You Are" linenums="1"
    whoami
    # jsmith

    id
    # uid=1001(jsmith) gid=1001(jsmith) groups=1001(jsmith),10(wheel)
    ```

    **Key insight:** `wheel` is the administrators group on the RHEL family; Debian and Ubuntu call the same group `sudo`. Membership of either means you can run any command as root, the all-powerful administrator account, so treat every `sudo` as a production change.

-   :material-server: **Server Identity**

    ---

    **Why it matters:** The same command is harmless on a test machine and an incident on production. Know which one this is.

    ``` bash title="✅ Safe: What Server Is This?" linenums="1"
    hostname
    # prod-web-01

    grep -E '^(NAME|VERSION)=' /etc/os-release  # (1)!
    # NAME="Red Hat Enterprise Linux"
    # VERSION="9.4 (Plow)"
    ```

    1. `/etc/os-release` describes the installed distribution on every modern Linux. `grep` prints only the lines that match a pattern: `^` means "at the start of the line", and `(NAME|VERSION)` means either word, so you get exactly those two lines and not `PRETTY_NAME=` or `VERSION_ID=`. On Ubuntu the same command prints `NAME="Ubuntu"` and a version such as `"24.04.1 LTS (Noble Numbat)"`.

    **Key insight:** Where a team names servers by role, the hostname tells you a lot: `prod-web-01` is a production web server, `staging-db` a staging database. Where names don't help, ask before you act.

-   :material-memory: **Resource Check**

    ---

    **Why it matters:** A server that is already short of memory, disk or CPU is the wrong place to start anything heavy.

    ``` bash title="✅ Safe: System Health Snapshot" linenums="1"
    free -h      # (1)!
    df -h /      # (2)!
    uptime       # (3)!
    nproc        # (4)!
    ```

    1. Memory. Read the `available` column: how much memory new work could use. Linux fills otherwise idle memory with cached file data, so `free` looks small on a healthy server; `available` counts the cache it can give back.
    2. Disk space on the root filesystem, `/`. The `Use%` column is the one to watch.
    3. How long the server has been up, and its load average over the last 1, 5 and 15 minutes.
    4. The number of CPU cores, which is what the load average is compared against.

    **Key insight:** Load average counts the tasks running or waiting to run (on Linux, including tasks waiting on disk). A load at or below the core count means the server is keeping up; one well above it means work is queuing. Combined with available memory under about a tenth of the total, or a disk over 90% full, it means proceed carefully. The next section's scenarios show real output.

-   :material-account-multiple: **Who Else Is Here?**

    ---

    **Why it matters:** If someone else is working on this server right now, a change you make could collide with theirs.

    ``` bash title="✅ Safe: Check Other Users" linenums="1"
    w   # (1)!
    ```

    1. Lists each logged-in session: the user, when they logged in, how long they've been idle, and the command they're running.

    **Key insight:** An `IDLE` time of a few minutes or less means that person is actively working. Talk to them before changing anything.

</div>

---

## Common Scenarios

Different situations call for different orientation checks. Pick your scenario:

=== "Just Logged In - First 30 Seconds"

    **Goal:** Get your bearings immediately after connecting.

    Four commands answer who you are, where you are, which server this is, and whether it's busy:

    ``` bash title="✅ Safe: Quick Orientation (30 seconds)" linenums="1"
    whoami              # (1)!
    # jsmith

    pwd                 # (2)!
    # /home/jsmith

    hostname            # (3)!
    # prod-web-01

    uptime              # (4)!
    # 14:23:01 up 47 days, 3:12, 2 users, load average: 0.15, 0.10, 0.08
    ```

    1. Your username.
    2. Where am I in the filesystem?
    3. Server name.
    4. How long it's been up, and how busy it is.

    **What you learned:**

    - You're logged in as `jsmith`
    - You're in your home directory (`/home/jsmith`)
    - This is the `prod-web-01` server
    - It's been running 47 days, and a load of 0.15 is light for any server with at least one core

    !!! tip "Understanding Your Location"
        When you log in, you start in your **home directory**:

        - Regular users: `/home/username`
        - Root user: `/root`
        - Service accounts: Varies (often `/var/lib/servicename`)

        The `~` symbol is shorthand for your home directory. You'll see it in prompts like `[jsmith@server ~]$`.

    **Next step:** if it's the right server and the load is light, carry on exploring with read-only commands.

=== "Before Making Changes"

    **Goal:** Safety check before modifying files, restarting services, or running commands.

    Before you change anything, verify three things: the right server, a load it can handle, and nobody else actively working:

    ``` bash title="✅ Safe: Pre-Change Safety Check" linenums="1"
    hostname            # (1)!
    # prod-web-01       ✓ Correct server

    w                   # (2)!
    # jsmith   pts/0    14:20    0.00s  -bash
    # admin    pts/1    09:45   4:30m   -bash    ← Someone idle (safe)

    uptime              # (3)!
    # load average: 0.15, 0.10, 0.08    ← Light load
    ```

    1. Confirm correct server.
    2. Who else is here?
    3. Is it busy?

    **Decision time:**

    - ✅ **Proceed:** Load is low, other users are idle, correct server
    - ⚠️ **Wait:** load is well above the core count (from `nproc`): find out why first
    - ⚠️ **Coordinate:** another user has a short idle time: ask before changing things

=== "Manager Asked About Resources"

    **Goal:** Report on server capacity and utilization.

    A capacity question ("can this server take another service?") is answered with the same read-only commands, read more carefully:

    ``` bash title="✅ Safe: Resource Report Commands" linenums="1"
    # CPU capacity
    nproc
    # 4                  ← 4 CPU cores available

    # Memory status
    free -h
    #               total        used        free      available
    # Mem:           15Gi       4.2Gi       8.1Gi        10Gi    ← 10Gi available for new work

    # Disk space
    df -h -x tmpfs -x devtmpfs  # (1)!
    # Filesystem      Size  Used Avail Use% Mounted on
    # /dev/sda1       100G   45G   55G  45% /              ← 55G free
    # /dev/sdb1       500G  320G  180G  64% /data          ← 180G free

    # Current load
    uptime
    # load average: 0.15, 0.10, 0.08    ← Very light for 4 cores

    # OS and kernel version
    grep -E '^(NAME|VERSION)=' /etc/os-release
    # NAME="Red Hat Enterprise Linux"
    # VERSION="9.4 (Plow)"

    uname -r
    # 5.14.0-427.13.1.el9_4.x86_64      ← Kernel version (el9_4 = RHEL 9.4)
    ```

    1. `-x` excludes a filesystem type. `tmpfs` and `devtmpfs` live in memory rather than on a disk, so they'd only clutter a disk-capacity report.

    **What to report:**

    - **CPU:** 4 cores, with a load of 0.15, so almost idle
    - **Memory:** 15 GiB total, 10 GiB available for new processes
    - **Disk:** 55 GB free on the root filesystem, 180 GB free on `/data`
    - **OS:** Red Hat Enterprise Linux 9.4, kernel 5.14.0
    - **Assessment:** Server has significant capacity for additional workloads

=== "Something Seems Wrong"

    **Goal:** Diagnose why the server feels slow or unresponsive.

    When a server is sluggish, the same commands show which resource is short:

    ``` bash title="Health Diagnostics" linenums="1"
    # Check system load
    uptime
    # load average: 8.45, 7.23, 6.12    ← High: about twice the 4 cores, and climbing

    # Check memory pressure
    free -h
    #               total        used        free      available
    # Mem:           15Gi        14Gi       512Mi       800Mi    ← Low available memory!

    # Check disk space
    df -h /
    # /dev/sda1       100G   98G   2.0G  98% /          ← Disk almost full!

    # See what's running
    top
    # Press 'q' to exit when done
    ```

    **Red flags:**

    - ⚠️ **Load well above the core count:** more work than the server can run at once; something is consuming CPU or waiting on disk
    - ⚠️ **Available memory under about a tenth of the total:** the server is short of memory
    - 🚨 **Disk over 90% full:** applications start failing when it reaches 100%, often without a clear error

    **What to do:**

    - Don't make changes yet; a fix attempted on a struggling server can make it worse
    - If load is the issue, `top` (already in the commands above) lists the busiest processes first, so the cause is usually near the top. `htop` is a friendlier alternative if it's installed
    - Document what you found (screenshot or copy the output)
    - Escalate to your team: "Server XYZ has [high load / low memory / full disk], top process is [name]"
    - Let experienced team members decide whether to intervene

---

## Quick Reference Checklist

The same checks as a table, for the next server you log into:

| Question | Command | What You Learn |
|----------|---------|----------------|
| Who am I? | `whoami` | Your username |
| What can I do? | `id` | Your groups and permissions |
| Where am I? | `pwd` | Current directory |
| What server is this? | `hostname` | Server name |
| What OS? | `cat /etc/os-release` | Distribution and version |
| How long running? | `uptime` | Uptime and load |
| How much memory? | `free -h` | RAM usage |
| How much disk? | `df -h` | Disk usage |
| Who else is here? | `w` | Other logged-in users |

---

## What NOT to Do Yet

Orientation tells you what server you're on, what resources it has, and who else is around. It doesn't yet tell you how the system is meant to work, so for now avoid:

- Start editing config files
- Restart any services
- Delete anything
- Run scripts you don't understand

Everything up to this point has been read-only, and the next two articles keep it that way: first what you're permitted to do, then how to look further without changing anything.

!!! tip "Make It a Habit"
    Run these orientation commands every time you log into a server. They take under a minute and prevent the most common Day One mistake: running the right command on the wrong machine.

---

## Practice Problems

??? question "Problem 1: Server Reconnaissance"
    Log into a server and gather the following information:

    - Username and groups
    - Hostname
    - OS distribution and version
    - Available memory
    - Disk space usage

    **Goal:** Complete this in under 60 seconds.

    ??? tip "Answer"
        ``` bash title="Quick Orientation Commands" linenums="1"
        whoami
        id
        hostname
        cat /etc/os-release | grep -E "^NAME=|^VERSION="
        free -h
        df -h
        ```

        These are the commands from the cards above. Once they're familiar, a short script that runs them saves typing on each new server.

??? question "Problem 2: Interpret Load Average"
    A server shows: `load average: 8.45, 7.23, 6.12`

    It has 4 CPU cores. Is this server:

    - Relaxed
    - Normal load
    - Getting busy
    - Critical?

    **Hint:** Compare the load to the number of cores.

    ??? tip "Answer"
        **Critical, and getting worse.**

        A load of 4.0 on 4 cores means every core is busy with nothing waiting. At 8.45, about as many tasks again are queued behind them. The three numbers are the 1-, 5- and 15-minute averages, and 8.45 > 7.23 > 6.12 means the load is still rising. Investigate with `top` or `htop` and tell the team.

---

## Quick Recap

Your first 60 seconds should answer:

1. **Who am I?** → `whoami`, `id`
2. **Where am I?** → `pwd`, `hostname`
3. **What is this?** → `cat /etc/os-release`, `uname -a`
4. **What resources?** → `free -h`, `df -h`, `nproc`
5. **How's it doing?** → `uptime`, `top`
6. **Who else is here?** → `w`

## What's Next?

Next, [Understanding Your Permissions](permissions.md) explains what your account is allowed to do on this server, and how to use `sudo` safely when you need it.

---

## Further Reading

### Command References

- `man whoami` - User identity commands
- `man uptime` - System uptime and load
- `man free` - Memory usage reporting
- `man df` - Disk space reporting
- `man w` - Show who is logged in and what they're doing
- `man uname` - Print system information

### Deep Dives

- [Linux Load Averages: Solving the Mystery](https://www.brendangregg.com/blog/2017-08-08/linux-load-averages.html) - Why Linux counts tasks waiting on disk in the load average
- [Brendan Gregg's Linux Performance](https://www.brendangregg.com/linuxperf.html) - Performance analysis tools and methodology

### Official Documentation

- [Red Hat Enterprise Linux Documentation](https://access.redhat.com/documentation/en-us/red_hat_enterprise_linux/) - RHEL system administration guides
- [Ubuntu Server Documentation](https://ubuntu.com/server/docs) - Ubuntu-specific server guides
- [Debian Administrator's Handbook](https://debian-handbook.info/) - Comprehensive Debian/Ubuntu reference
- [The Linux Documentation Project](https://tldp.org/) - Guides, HOWTOs, and FAQs
- [Linux Kernel Documentation](https://www.kernel.org/doc/html/latest/) - Official kernel documentation

