---
date: "2026-04-04 18:47"
title: "Linux Process Management Explained: ps, top & kill"
description: "Linux process management with ps, top and kill: reading process states, finding the process you want, choosing the right signal, and controlling background jobs."
---

# Processes

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a pathway:</span> [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 7 of 17

        ---

        ← [How the OS Scheduler Actually Decides](https://cs.bradpenney.io/efficiency/systems/os_scheduler/) · **you are here** · [Namespaces and cgroups](https://linux.bradpenney.io/efficiency/namespaces_cgroups/) →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

A large share of day-to-day Linux troubleshooting is about processes: something is using all the CPU, an application has stopped responding, a long job needs to be stopped or kept alive after you log out. Each case starts the same way, with what's running, what it's using, and how to control it.

This article follows that order: what a process is, how to see processes with `ps` and `top`, how to find a specific one, how to control it with signals, and how to manage the jobs you start from your own shell. Services that start at boot belong to systemd, a subject of its own; the signals and tools here are what it uses underneath.

---

## Where You Might Have Seen This

Windows administration maps onto most of this directly: Task Manager, `tasklist` and `taskkill`. The difference is in how you stop something. `taskkill` either asks a program to close or, with `/F`, ends it outright. Linux has the same two options, but as two of several *signals*, standard messages that can also pause a process, resume it, or tell a service to reload its configuration.

| Windows | Linux Equivalent |
|---------|-----------------|
| Task Manager (Processes tab) | `top` or `htop` |
| Task Manager (Details tab), `tasklist` | `ps aux` |
| Services (`services.msc`) | systemd and `systemctl`, a separate subject |
| `taskkill /PID 1234` (asks the program to close) | `kill 1234` (SIGTERM) |
| `taskkill /F /PID 1234` (ends it immediately) | `kill -9 1234` (SIGKILL) |

---

## What Is a Process?

When you run a command, Linux creates a **process**: a running instance of the program, with its own memory, its own open files (tracked as numbered *file descriptors*), and its own state. Every process has:

- A **PID** (Process ID): unique numeric identifier
- A **PPID** (Parent Process ID): the process that created it
- An **owner**: the user whose permissions it runs with
- A **state**: running, sleeping, stopped, or zombie

<figure markdown>
![A process tree. systemd, PID 1, is the ancestor of every user-space process. Under it, the SSH daemon sshd, PID 892, starts one session process per login, shown as sshd-session: you@pts/0; that session starts your shell, bash, PID 1234, which starts the command you ran, ls, PID 1235. Also under systemd, the nginx master, PID 445, starts an nginx worker, PID 446, which does the actual serving.](../images/processes/tree.svg){ width="900" }
<figcaption>Every process has exactly one parent, back to systemd.</figcaption>
</figure>

Every user-space process descends from PID 1, which is `systemd` on current distributions. (The kernel's own threads, shown in square brackets in `ps` output, hang off a separate kernel process, `kthreadd`, PID 2.) When a parent exits before its children, they're re-parented to PID 1, or to a process that has registered to adopt orphans, such as a user's own systemd instance.

The session process name depends on the OpenSSH version: `sshd-session` from OpenSSH 9.8 on (current Fedora, RHEL 10, Debian 13, Ubuntu 25.04 and later), `sshd: you@pts/0` before that (RHEL 9, Ubuntu 24.04). There's also a privileged `[priv]` process between it and `sshd`, which the figure leaves out.

That tree is the map. `ps` is how you read it.

---

## Viewing Processes: ps

`ps` (process status) prints a snapshot: one look at what's running at the moment you run it, which you can then read, filter and compare.

### The Essential ps Invocations

`ps` accepts two styles of options, BSD (no dash, as in `ps aux`) and standard (with a dash, as in `ps -ef`); both work, and these are the forms worth knowing:

``` bash title="Common ps Usage"
ps aux                                         # (1)!
ps auxf                                        # (2)!
ps -u nginx                                    # (3)!
ps                                             # (4)!
ps -eo pid,user,%cpu,%mem,etime,args           # (5)!
pgrep -la nginx                                # (6)!
```

1. Every process, with owner, CPU and memory use, state and full command line.
2. The same, drawn as a tree of parents and children (`f` for "forest").
3. Processes owned by one user: `nginx` on the RHEL family, `www-data` on Debian and Ubuntu.
4. Only the processes started from your current terminal.
5. Every process (`-e`) with exactly the columns you choose (`-o`); `etime` is time since the process started. `man ps` lists every column name under STANDARD FORMAT SPECIFIERS.
6. Processes by name: their PIDs and full command lines, with no `grep` needed (`-l` adds the name, `-a` the full command line).

### Reading ps aux Output

The columns of `ps aux` are the ones you'll read most often:

``` bash title="ps aux Output Explained"
ps aux
# USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
# root         1  0.0  0.1 168940 11232 ?        Ss   Mar09   0:05 /sbin/init
# nginx      445  0.0  0.2 108876 18440 ?        Ss   10:00   0:00 nginx: master
# nginx      446  0.1  0.4 109264 33280 ?        S    10:00   2:14 nginx: worker
# jsmith    1234  0.0  0.1  24256  8420 pts/0    Ss   14:23   0:00 -bash
```

| Column | Meaning |
|--------|---------|
| `USER` | Process owner |
| `PID` | Process ID |
| `%CPU` | CPU time used, divided by the time since the process started: an average over its whole life, not its current use |
| `%MEM` | Share of physical memory in use |
| `VSZ` | Virtual memory size in KiB: everything mapped, much of it never used |
| `RSS` | Resident set size in KiB: the part actually in RAM |
| `STAT` | Process state |
| `START` | When process started |
| `TIME` | Total CPU time consumed |
| `COMMAND` | The command and its arguments |

The `%CPU` definition matters in an incident. A test process that ran flat out for three seconds and then went idle showed 74.7 in `ps` a second later, and 0.0 in `top`; a long-idle process that has just started spinning shows the opposite. `top`, next, measures current use.

### Process States

The first letter of the `STAT` column is the process state; any letters after it are extra flags. `Ss`, for example, is a sleeping session leader:

| Code | State | Meaning |
|------|-------|---------|
| `R` | Running | Running, or ready to run and waiting for a CPU |
| `S` | Sleeping | Waiting for something (input, a timer, a network packet); wakes for signals |
| `D` | Uninterruptible sleep | Waiting inside the kernel, usually on disk or network storage; doesn't respond to signals until the wait ends |
| `T` | Stopped | Paused by `Ctrl+Z` or SIGSTOP |
| `Z` | Zombie | Has exited; its parent hasn't yet collected its exit status |
| `s` | Session leader | First process in a session (usually a login shell) |
| `l` | Multithreaded | Has more than one thread |
| `+` | Foreground | In the terminal's foreground process group |
| `<` | High priority | Negative nice value |
| `N` | Low priority | Positive nice value |

**What to watch for:**

- Many processes in `D`: storage that is slow or not responding, often a network mount. On Linux, `D` processes count toward the load average even though they use no CPU.
- `Z` (zombie): already dead and using no CPU or memory, only a process-table entry. Signals can't remove one; it goes when its parent collects it or the parent itself exits. A steadily growing count points to a bug in the parent.
- `T` (stopped): paused, often by a `Ctrl+Z` someone forgot about.

---

## top and htop: Live Monitoring

`ps` is a snapshot. `top` and `htop` are live views that refresh every few seconds, and their CPU figures are current use.

### top — Always Available

`top` is part of the same `procps-ng` package as `ps`, so it's present on almost every system:

``` bash title="Using top"
top             # (1)!
top -u jsmith   # (2)!
top -p 1234     # (3)!
```

1. Launches the live process monitor.
2. Filter to one user's processes.
3. Monitor a specific PID.

Inside `top`, `?` shows the full list of interactive keys. Three are worth knowing before an incident: `P` sorts by CPU, `M` by memory, and `1` splits the CPU line into one line per core, which shows whether one core is saturated while the rest are idle. `q` quits.

**Reading the top header:**

``` bash title="top Header Fields"
top - 14:23:15 up 47 days, 3:12,  2 users,  load average: 0.15, 0.10, 0.08        # (1)!
Tasks: 187 total,   1 running, 185 sleeping,   0 stopped,   1 zombie              # (2)!
%Cpu(s):  5.2 us,  1.3 sy,  0.0 ni, 92.8 id,  0.7 wa,  0.0 hi,  0.0 si,  0.0 st   # (3)!
MiB Mem :  15826.1 total,  8234.5 free,  4127.9 used,  3463.7 buff/cache
MiB Swap:   2048.0 total,  2048.0 free,     0.0 used.  10834.6 avail Mem
```

1. Uptime and load averages (1-, 5-, 15-minute).
2. Process states at a glance.
3. CPU breakdown: user, system, nice, idle, I/O wait, hardware and software interrupts, steal.

`us` (user) is time spent running application code, and `sy` (system) is time spent in the kernel on the applications' behalf: system calls, networking, memory management. `wa` (I/O wait) is idle time during which something was waiting for storage; a value that stays high, with processes in `D`, points at the disks. On a virtual machine, `st` (steal) is time the hypervisor gave to other guests; a consistently high value means the host is oversubscribed and nothing inside the VM will fix it.

### htop — If Available

`htop` shows the same information with color, per-core meters, a tree view (`F5`), scrolling and mouse support, and lets you send a signal to the selected process with `F9`. It usually needs installing:

=== "RHEL / Fedora"

    ``` bash title="Install htop"
    sudo dnf install htop    # (1)!
    ```

    1. Fedora packages it directly; on RHEL and its rebuilds it comes from EPEL (Extra Packages for Enterprise Linux), which has to be enabled first.

=== "Debian / Ubuntu"

    ``` bash title="Install htop"
    sudo apt install htop
    ```

---

## Finding Processes

`top` answers "what's using the most right now?" When you already know *which* process you want and need its PID, searching is quicker than watching:

``` bash title="Finding Specific Processes"
pgrep nginx                # (1)!
# 445
# 446

pgrep -la nginx            # (2)!
# 445 nginx: master process /usr/sbin/nginx -g daemon off;
# 446 nginx: worker process

pgrep -u nginx             # (3)!

ps aux | grep "[n]ginx"    # (4)!

ps u -C nginx              # (5)!

sudo ss -tlnp | grep ':8080 '   # (6)!
sudo lsof -i :8080              # (7)!
```

![Running pgrep to find nginx's PIDs, then pgrep -la to see the full command line for each](../images/terminal/pgrep_nginx.gif)

1. By name: PIDs only. The name is a pattern, so `pgrep nginx` also matches a process called `nginx-exporter`; `-x` requires an exact match.
2. By name, with full command lines.
3. By owner (`www-data` on Debian and Ubuntu).
4. By name using `ps`. The bracket trick (`[n]ginx`) stops `grep` from matching its own process, as [grep](grep.md#process-and-system-filtering) explains.
5. Selects processes whose command name is exactly `nginx` (`-C`) and prints them in the `ps aux` column format (`u`), header row included.
6. The process listening on TCP port 8080: `-t` TCP, `-l` listening sockets, `-n` numeric ports, `-p` the owning process. Without `sudo`, `ss` can't show the process for sockets owned by other users.
7. The same with `lsof`, if it's installed.

!!! tip "Keep the Header Row"
    `ps aux | grep nginx` drops the header line, leaving you to guess which column is `%CPU` and which `%MEM`. Let `ps` do the selecting instead and the header stays: `ps u -C nginx` by name, or `ps u -p "$(pgrep -d, nginx)"` for anything `pgrep` can match (`-d,` joins the PIDs with commas). A trick that circulates widely, `ps aux | { head -1; grep nginx; }`, isn't reliable: `head` reads its input in blocks, not lines, so the lines it reads past the first one never reach `grep`. Fed 99,999 lines, `{ head -1; wc -l; }` counted 98,141.

A PID is only useful for what you do with it next, and the main thing you do is send it a signal.

---

## Signals: Communicating With Processes

A **signal** is a small numbered message the kernel delivers to a process. For most signals the process can choose what to do: run a handler of its own (to clean up, or to reload its configuration), ignore the signal, or accept the default action, which is usually to exit. Two signals, SIGKILL and SIGSTOP, never reach the program at all; the kernel acts on them directly. You can only signal your own processes unless you're root.

``` bash title="Sending Signals"
kill PID              # (1)!
kill -9 PID           # (2)!
kill -1 PID           # (3)!
kill -STOP PID        # (4)!
kill -CONT PID        # (5)!

killall nginx         # (6)!
pkill -u jsmith       # (7)!
pkill -9 -u jsmith    # (8)!
```

1. The default signal, SIGTERM (15): a request to stop, which the program can handle by cleaning up first.
2. SIGKILL (9): the kernel ends the process; the program gets no chance to respond.
3. SIGHUP (1): by convention, "reload your configuration" for daemons. For a program without a handler, the default action is to exit.
4. Pause the process (SIGSTOP).
5. Resume a paused process (SIGCONT).
6. SIGTERM to every process named exactly `nginx`. `killall` comes from the `psmisc` package.
7. SIGTERM to all of jsmith's processes.
8. SIGKILL to all of jsmith's processes, for those still running after the SIGTERM.

### The Essential Signals

A handful of signals cover nearly all day-to-day use. The numbers are the ones on x86 and ARM Linux; a few differ on other architectures, so use the names in scripts, and `kill -l` lists them all:

| Signal | Number | Meaning | Can Be Caught? |
|--------|--------|---------|----------------|
| `SIGHUP` | 1 | Hangup: the terminal went away; daemons use it to reload configuration | Yes |
| `SIGINT` | 2 | Interrupt: what `Ctrl+C` sends | Yes |
| `SIGQUIT` | 3 | Quit and dump core: what `Ctrl+\` sends | Yes |
| `SIGKILL` | 9 | Kill immediately | **No: cannot be caught or ignored** |
| `SIGTERM` | 15 | Terminate gracefully | Yes |
| `SIGCONT` | 18 | Resume a stopped process | Yes, but the process resumes regardless |
| `SIGSTOP` | 19 | Pause execution | **No: cannot be caught or ignored** |
| `SIGTSTP` | 20 | Pause from the terminal: what `Ctrl+Z` sends | Yes |
| `SIGUSR1/2` | 10/12 | User-defined: meaning varies by program | Yes |

### The SIGTERM vs SIGKILL Decision

Most of the time, the choice is between SIGTERM and SIGKILL, and the order matters.

!!! warning "Send SIGTERM First, and Wait"
    `kill -9` always seems to work, which is why it gets used first. Because the program never sees SIGKILL, everything it would have done on the way out is skipped:

    - Data still buffered in memory is never written, so files can be left half-written.
    - Lock files, PID files and temporary files stay behind, and can stop the next start.
    - Requests in progress are cut off instead of finished, and child processes it would have stopped keep running.
    - The last log lines, often the ones that explain the problem, are never written.

    Send SIGTERM (`kill PID`), give the program time to finish, and check again. Reach for `kill -9` only when it's still running after that. systemd follows the same order when it stops a service: SIGTERM, then SIGKILL after a timeout (`DefaultTimeoutStopSec`, 90 seconds upstream and 45 on Fedora).

    SIGKILL can't help with a process in `D` state: the kill takes effect only when the kernel call it's waiting in returns. If that wait never ends (a dead network mount, a failing disk), the process can't be killed; fix the storage, or reboot.

### SIGHUP for Config Reloads

Many daemons treat SIGHUP as "reload your configuration": they re-read their files and apply the changes without dropping connections. The nginx master, for example, starts new workers with the new configuration and lets the old ones finish their requests:

``` bash title="Reload Config Without Restart"
sudo nginx -t                         # (1)!
pgrep -o -x nginx                     # (2)!
# 445
sudo kill -HUP 445                    # (3)!
sudo systemctl reload nginx           # (4)!
```

1. Test the new configuration first. A reload with a broken file is refused, and the old configuration keeps running, but the error only shows up in the log.
2. The master's PID: `-o` picks the oldest process named exactly `nginx`, which is the master.
3. Send SIGHUP to the master.
4. For a service managed by systemd, prefer this: it runs the reload action the unit defines, so systemd's record of the service stays accurate, and it fails visibly if the service has no reload action.

Everything so far has been about processes someone else started: a service, a stuck script, something already running. The other half of process management is the processes *you* start.

---

## Background Jobs and Job Control

A command runs in the foreground by default: the terminal is busy until it finishes. *Job control*, built into the shell, lets you run several commands from one terminal, move them between foreground and background, and pause them. Each command line you start is a *job*, with a small job number (`%1`, `%2`) that's separate from its PID.

``` bash title="Job Control"
long-running-command &     # (1)!
# [1] 1234        ← job number and PID

^Z                         # (2)!
# [1]+  Stopped    long-running-command

bg %1                      # (3)!
fg %1                      # (4)!

jobs                       # (5)!
# [1]-  Running    long-running-command &
# [2]+  Stopped    another-command

kill %1                    # (6)!
```

1. Run a command in the background from the start. The shell prints the job number and PID and gives you the prompt back.
2. Press `Ctrl+Z` while a command runs in the foreground: it sends SIGTSTP, and the job stops (state `T`) until you resume it.
3. Resume job 1, running in the background.
4. Resume job 1 in the foreground.
5. List current jobs. `+` marks the current job, which `fg` and `bg` use when you give no number.
6. Send SIGTERM to job 1. For a stopped job, Bash also sends SIGCONT, because a stopped process doesn't act on SIGTERM until it runs again; [Exercise 3](#practice-exercises) shows this.

### nohup — Survive Logout

When the terminal goes away (an SSH connection drops, a terminal window closes), the shell receives SIGHUP and passes it on to its jobs, whose default action is to exit. `nohup` starts a command with SIGHUP ignored:

``` bash title="Using nohup"
nohup ./long-script.sh &                                  # (1)!
nohup ./long-script.sh > ~/long-script.log 2>&1 &         # (2)!
pgrep -la long-script                                     # (3)!
```

1. Output goes to `nohup.out` in the current directory if you don't redirect it.
2. Better: send output and errors to a log file you choose. (A regular user can't write to `/var/log`.)
3. After logging back in, check it's still running.

`nohup` gives no way back to the program's terminal. A terminal multiplexer such as `tmux` does: the session keeps running on the server after you disconnect, and you reattach to it later, as the scenario below shows. Some systems are also configured to stop every process a user left running at logout (`KillUserProcesses=yes` in systemd's `logind.conf`; the default on Fedora, Debian and Ubuntu is `no`), and neither `nohup` nor `tmux` survives that. Work that must survive anything belongs in a systemd service.

---

## Common Scenarios

=== "Server Is Slow: Find the Culprit"

    The server feels slow. Find out which resource is short, then which process is using it.

    ``` bash title="Resource Investigation"
    uptime                                   # (1)!
    # 15:02:11 up 47 days,  3:12,  2 users,  load average: 8.45, 7.23, 6.12
    nproc                                    # (2)!
    # 4
    top -b -n 1 -o %CPU | head -n 15         # (3)!
    ps aux --sort=-%mem | head -n 10         # (4)!
    ps -eo pid,stat,args | awk '$2 ~ /^D/'   # (5)!
    sudo iotop -o                            # (6)!
    ```

    1. The load average: processes running or waiting to run, plus those in `D`, averaged over 1, 5 and 15 minutes. Rising, as here, means it's getting worse.
    2. The number of CPUs. A load of 8.45 on 4 CPUs means work is queuing.
    3. One batch-mode screen of `top`, sorted by *current* CPU use, which `ps --sort=-%cpu` can't show.
    4. The largest memory users. `RSS` is the column to read.
    5. Processes in uninterruptible sleep. If load is high, CPU use is low, and this list is long, the problem is storage, and `wa` in `top` will agree.
    6. Which processes are doing disk I/O right now (`-o` hides idle ones). It needs root, and installing: `iotop-c` on Fedora (which installs the `iotop` command), `iotop` on Debian and Ubuntu.

=== "Kill a Hung Process"

    An application has stopped responding. If it runs as a systemd service, `sudo systemctl stop` (or `restart`) does all of this for you, in the right order. For a process you started yourself:

    ``` bash title="Kill a Hung Process"
    pgrep -la myapp        # (1)!
    # 1234 myapp --config /etc/myapp/config.yml
    kill 1234              # (2)!
    sleep 10; ps -p 1234   # (3)!
    kill -9 1234           # (4)!
    ps -p 1234             # (5)!
    #     PID TTY          TIME CMD
    ```

    1. Find the PID.
    2. Ask it to stop (SIGTERM).
    3. Give it time, then check. If it's still listed, escalate.
    4. Force it (SIGKILL).
    5. Only the header row means it's gone. If it's still there, check its state: `Z` means it already exited and its parent hasn't collected it, `D` means it's stuck waiting on storage. No signal will remove either.

=== "Check What a Process Is Doing"

    A process is using resources and you don't know what it's doing. The kernel exposes each process's details under `/proc/PID/`; for processes owned by other users, most of it needs `sudo`.

    ``` bash title="Process Investigation"
    sudo lsof -p 1234                          # (1)!
    sudo lsof -a -p 1234 -i                    # (2)!
    sudo ls -l /proc/1234/fd/                  # (3)!
    tr '\0' ' ' < /proc/1234/cmdline; echo     # (4)!
    sudo cat /proc/1234/environ | tr '\0' '\n'  # (5)!
    sudo readlink /proc/1234/cwd               # (6)!
    ```

    1. Every file it has open, including network sockets.
    2. Only its network connections: `-a` makes the two conditions AND instead of the default OR.
    3. The same open files via `/proc`: one symbolic link per file descriptor.
    4. The full command line that started it. The arguments are separated by null bytes, which `tr` turns into spaces.
    5. Its environment variables, as they were when it started. This often includes passwords and API tokens, so don't paste the output into tickets or chat.
    6. Its current working directory.

=== "Long-Running Job: Run and Detach"

    A script will run for hours, and you need to log out while it does.

    ``` bash title="Long-Running Jobs"
    nohup ./backup-script.sh > ~/backup.log 2>&1 &    # (1)!
    echo $!                                           # (2)!
    disown                                            # (3)!

    tmux new-session -s backup                        # (4)!
    # run the script inside tmux, then press Ctrl+B, then D, to detach
    tmux attach -t backup                             # (5)!

    pgrep -la backup-script                           # (6)!
    tail -f ~/backup.log
    ```

    1. Option 1, `nohup`: run with SIGHUP ignored, logging to a file.
    2. `$!` holds the PID of the last background command; note it down.
    3. Remove the job from the shell's job table, so the shell won't signal it or wait for it.
    4. Option 2, `tmux` (install the `tmux` package if needed): start a named session that keeps running after you disconnect.
    5. Later, from a new login: reattach and see the script's output as if you'd never left.
    6. Either way, check whether it's still running.

---

## Quick Reference

### Process Inspection

| Command | What It Shows |
|---------|--------------|
| `ps aux` | All processes, full details |
| `ps auxf` | All processes, tree view |
| `ps -u username` | Processes by user |
| `pgrep name` | PIDs for named processes |
| `pgrep -la name` | PIDs and commands for named processes |
| `top` | Live process monitor |
| `top -p PID` | Monitor a specific PID |

### Signals

| Command | Effect |
|---------|--------|
| `kill PID` | Send SIGTERM (graceful stop) |
| `kill -9 PID` | Send SIGKILL (force kill) |
| `kill -HUP PID` | Send SIGHUP (reload config) |
| `kill -STOP PID` | Pause process |
| `kill -CONT PID` | Resume paused process |
| `killall name` | Send SIGTERM to all matching |
| `pkill -9 name` | Force kill all matching |

### Job Control

| Command | Effect |
|---------|--------|
| `command &` | Run in background |
| `Ctrl+Z` | Pause foreground job |
| `bg %1` | Resume job 1 in background |
| `fg %1` | Bring job 1 to foreground |
| `jobs` | List current jobs |
| `kill %1` | Kill job 1 |
| `nohup cmd &` | Run, survive logout |

---

## Practice Exercises

??? question "Exercise 1: Find Resource Consumers"
    Without using `top`, find:

    1. The process consuming the most CPU
    2. The process consuming the most memory
    3. Their PIDs and who owns them

    ??? tip "Solution"
        ``` bash title="Resource Consumer Investigation"
        ps -eo pid,user,%cpu,%mem,args --sort=-%cpu | head -n 4   # (1)!
        ps -eo pid,user,%cpu,%mem,args --sort=-%mem | head -n 4   # (2)!
        ```

        1. The top three by CPU, after the header row. `--sort` takes the same column names as `-o`, and `-` sorts in descending order.
        2. The top three by memory.

        Remember what `%CPU` means in `ps`: an average since the process started. The top of the first list is the process that has used the most CPU *relative to its age*; for what's busy at this moment, use `top -b -n 1 -o %CPU`.

??? question "Exercise 2: SIGTERM Versus SIGKILL"
    Save this script as `~/trapdemo.sh` and make it executable. It creates a lock file, and removes it if it receives SIGTERM:

    ``` bash title="trapdemo.sh"
    #!/usr/bin/env bash
    trap 'echo "cleaning up"; rm -f ~/demo.lock; exit 0' TERM
    touch ~/demo.lock
    while true; do sleep 1; done
    ```

    Start it in the background and stop it with `kill`. Check whether `~/demo.lock` still exists. Then start it again, stop it with `kill -9`, and check again. What's the difference, and why?

    ??? tip "Solution"
        ``` bash title="Two Ways to Stop It"
        ~/trapdemo.sh &
        kill %1
        # cleaning up
        ls ~/demo.lock
        # ls: cannot access '/home/jsmith/demo.lock': No such file or directory

        ~/trapdemo.sh &
        kill -9 %1
        # [1]+  Killed                  ~/trapdemo.sh
        ls ~/demo.lock
        # /home/jsmith/demo.lock
        ```

        SIGTERM ran the script's handler (`trap ... TERM`), which removed the lock and exited normally. SIGKILL never reached the script: the kernel ended it, the handler never ran, and the lock file was left behind for the next start to trip over. Real services do the same kind of cleanup on SIGTERM, which is what `kill -9` skips. (The handler runs only once the current `sleep 1` finishes, so the cleanup can take up to a second.) Remove the leftover lock with `rm ~/demo.lock`.

??? question "Exercise 3: Background Job Management"
    Run `sleep 300` in the background, verify it's running, then pause it, then kill it.

    ??? tip "Solution"
        ``` bash title="Job Control Practice"
        sleep 300 &                          # (1)!
        # [1] 2345
        jobs                                 # (2)!
        # [1]+  Running                 sleep 300 &
        kill -STOP 2345                      # (3)!
        ps -o pid,stat,args -p 2345          # (4)!
        #     PID STAT COMMAND
        #    2345 T    sleep 300
        kill 2345                            # (5)!
        ps -o pid,stat,args -p 2345          # (6)!
        #    2345 T    sleep 300
        kill -CONT 2345                      # (7)!
        jobs                                 # (8)!
        ```

        1. Start in the background.
        2. Confirm it's running.
        3. Pause it.
        4. `T`: stopped.
        5. Send SIGTERM.
        6. Still there: a stopped process doesn't act on SIGTERM; the signal waits until it runs again. (SIGKILL is the exception, and works on a stopped process at once.)
        7. Resume it, and the waiting SIGTERM takes effect.
        8. Now empty, or showing the job as `Terminated` once. `kill %1` would have done steps 5 and 7 together, because Bash sends SIGCONT along with SIGTERM to a stopped job.

---

## Quick Recap

- **Every process** has a PID, PPID, owner, and state; all descend from PID 1 (systemd)
- **`ps aux`** — snapshot of all processes; **`ps auxf`** — with the parent/child tree; `%CPU` there is a lifetime average
- **`pgrep -la name`** — find PIDs by name; **`ps u -C name`** — the same, with the header row
- **`top`** — live, current use; `P` sorts by CPU, `M` by memory, `1` shows each core
- **Process states:** `R` running, `S` sleeping, `D` uninterruptible (no signal reaches it), `Z` zombie (already dead), `T` stopped
- **SIGTERM (15)** — a request the program can clean up after; **SIGKILL (9)** — ended by the kernel, no cleanup; SIGTERM first, then wait
- **SIGHUP (1)** — "reload configuration" for daemons; prefer `systemctl reload` for services
- **Job control:** `command &` runs in background, `Ctrl+Z` pauses, `fg`/`bg` to move; `tmux` to leave and come back

## What's Next?

[Your First Bash Script](bash_first_script.md) is next: the last part of Essentials, where the commands so far become scripts you can rerun.

---

## Further Reading

### Command References

- `man ps` — all ps options including output formatting
- `man top` — complete top reference and interactive commands
- `man kill` — sending signals by name or number
- `man 7 signal` — every signal, its default action and its number on each architecture
- `man pgrep` — finding and signaling processes by name, user and more
- `man lsof` — listing open files and sockets
- `help jobs`, `help fg`, `help bg` — Bash's job control built-ins

### Deep Dives

- [Brendan Gregg: Linux Performance](https://www.brendangregg.com/linuxperf.html) — maps of the Linux performance tools, by the subsystem each one observes
- [Baeldung: Linux Process States](https://www.baeldung.com/linux/process-states) — each process state, with how processes move between them
- [tmux: Getting Started](https://github.com/tmux/tmux/wiki/Getting-Started) — sessions, windows and detaching, from the tmux project

### Official Documentation

- [Linux Kernel Documentation: /proc](https://www.kernel.org/doc/html/latest/filesystems/proc.html) — the `/proc` filesystem, including every file under `/proc/PID/`
- [man7.org: signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html) — the signal manual page online

