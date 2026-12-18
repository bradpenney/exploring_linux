---
date: "2025-08-26 08:59"
title: "Finding Files in Linux: find, locate, and which"
description: "Find files on any Linux system with find, locate, which and grep -r: configs, logs, binaries and large files, by name, size, age, owner, and what they contain."
---

# Finding Files

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [The Command Line](command_line_fundamentals.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-console-line: __The Command Line__ — step 3 of 4

        ---

        ← [Filesystem Hierarchy](filesystem_hierarchy.md) · **you are here** · [Finding Help](finding_help.md) →

        [Start the deep dive →](command_line_fundamentals.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

An unfamiliar server often comes with an immediate task attached: find an application's config file, find what's eating critically low disk space, or track down where a rotated log file's compressed version ended up.

Each of those has a tool that answers it in seconds, and a wrong tool that answers it slowly or not at all. This article starts with choosing the tool, then spends most of its time on `find`, the one that can answer almost any question about files, and ends with acting on what it finds.

---

## Where You Might Have Seen This

The Windows `where` command finds executables the way `which` does, and PowerShell's `Get-ChildItem -Recurse` with `-Filter` does the job of `find`. The search box in File Explorer works from an index, like `locate`. Most Linux servers have no graphical interface, so these command-line tools are the only search there is, and because they're commands, the same search you type during an incident can go straight into a script.

!!! tip "One search worth memorizing"
    After a change breaks something, `sudo find /etc -type f -mtime -1` lists every configuration file modified in the last 24 hours. That's often the quickest route to what changed.

---

## Choosing the Right Tool

The right search tool depends on what you already know about the file:

<figure markdown>
![A decision fan for finding a file, by what you already know. It is a command: which or type -a, which search your PATH. Its name, and you need speed: locate, a pre-built database that can be stale. Its name, and you need precision: find -name, a live walk of the filesystem. Its size, age, owner or type: find with filters. Something it contains: grep -r, which searches inside files.](../images/finding_files/choose_tool.svg){ width="900" }
<figcaption>Start from what you know; the tool follows.</figcaption>
</figure>

---

## The Tools

Each card covers one tool from that decision:

<div class="grid cards" markdown>

-   :material-magnify: **which / type -a — Finding Executables**

    ---

    **Why it matters:** when you type `python3`, the shell runs the first matching file in the directories listed in your `PATH` variable, in order. `which` shows that first match. `type -a`, a Bash builtin, shows every match in order, plus any alias or shell function of the same name, which `which` can't see.

    ``` bash title="Finding Executable Locations"
    which python3
    # /usr/local/bin/python3

    type -a python3          # (1)!
    # python3 is /usr/local/bin/python3
    # python3 is /usr/bin/python3
    ```

    1. Two copies: one installed by hand in `/usr/local/bin`, and the distribution's in `/usr/bin`. `/usr/local/bin` comes first in the default `PATH`, so the hand-installed copy is the one that runs, which is a common reason a script behaves differently on two servers.

    **Key insight:** if `which` finds nothing, the command isn't in any `PATH` directory: it's either not installed or installed somewhere else, and `find` is the next step. On Debian, ordinary users' `PATH` leaves out `/usr/sbin`, so `which nginx` finds nothing there unless run with `sudo`.

-   :material-database-search: **locate — Fast Name Search**

    ---

    **Why it matters:** `locate` searches a database of file names built in advance, instead of walking the filesystem, so a search over the whole disk returns almost instantly. Current Fedora, RHEL, Debian and Ubuntu releases use the `plocate` package, which may need installing first. It only shows files you'd have permission to see anyway.

    ``` bash title="Using locate"
    locate nginx.conf
    # /etc/nginx/nginx.conf
    # /usr/share/doc/nginx/examples/nginx.conf

    locate -i readme   # (1)!
    ```

    1. `-i` makes it case-insensitive.

    **Key insight:** the database is only as fresh as its last update: files created since then are missing, and deleted ones still appear. A systemd timer, `plocate-updatedb.timer`, rebuilds it once a day; on a freshly installed server it may not have run yet. `sudo updatedb` rebuilds it now.

    ``` bash title="Update locate Database"
    sudo updatedb       # (1)!
    locate myapp.conf   # (2)!
    ```

    1. Rebuild the database.
    2. Now it finds files created since the last update.

-   :material-file-search: **find — Flexible Filesystem Search**

    ---

    **Why it matters:** `find` walks the directory tree as it is right now. It's slower than `locate`, but it's always current, and it can search by name, type, size, age, owner, permissions or any combination of them.

    ``` bash title="find Basics"
    find /etc -name "nginx.conf"
    # /etc/nginx/nginx.conf

    find /var/log -name "*.log" -type f   # (1)!

    find / -xdev -name "hosts" 2>/dev/null   # (2)!
    # /etc/hosts
    ```

    1. Regular files (not directories) whose names end in `.log`, anywhere under `/var/log`.
    2. `-xdev` keeps `find` on the root filesystem, skipping other disks and the kernel's virtual directories such as `/proc`. `2>/dev/null` discards the "Permission denied" messages for directories you can't read: `2>` redirects the error stream, and `/dev/null` throws away whatever is written to it. [Pipes and Redirection](pipes_and_redirection.md) covers both.

    **Key insight:** in scripts, use `find`. A script that depends on `locate` breaks whenever the database is out of date.

-   :material-text-search: **grep -r — Search by Content**

    ---

    **Why it matters:** Sometimes you know what's *inside* a file but not the filename. `grep -r` searches file contents recursively.

    ``` bash title="Searching File Contents"
    grep -r "database_host" /etc/myapp/
    # /etc/myapp/config.yml:  database_host: db-prod-01

    sudo grep -rl "Failed password" /var/log/    # (1)!
    # /var/log/secure          (RHEL family; /var/log/auth.log on Debian/Ubuntu)
    ```

    1. `-r` searches recursively. `-l` prints only the names of files that contain a match, without the matching lines.

    **Key insight:** `grep -r` is for content; `find` is for file attributes. See the [grep article](grep.md) for the full story on searching inside files.

</div>

---

## Mastering find

`find`'s syntax looks unusual, but every command has the same shape: `find [where to start] [tests] [action]`. The tests filter the files, and the action says what to do with each match. With no action given, the action is `-print`, which prints the path. The sections below take the tests one kind at a time.

### Filtering by Name

`-name` matches the file name against a shell-style pattern. Quote the pattern, so the shell passes `*.conf` to `find` instead of expanding it against the current directory first:

``` bash title="Name-Based Searches"
find /etc -name "*.conf"            # (1)!
find /etc -name "nginx*"            # (2)!
find /etc -iname "Nginx.conf"       # (3)!
find / -name "authorized_keys" 2>/dev/null   # (4)!
```

1. files ending in `.conf`.
2. files starting with `nginx`.
3. `-iname` is case-insensitive.
4. Every user's list of keys allowed to log in over SSH (run it with `sudo` to see them all).

### Filtering by Type

`-type` restricts the results to one kind of filesystem entry:

``` bash title="Type-Based Searches"
find /var/log -type f       # (1)!
find /etc -type d           # (2)!
find /usr/bin -type l       # (3)!
```

1. files only (not directories).
2. directories only.
3. symbolic links only.

### Filtering by Size

`-size` compares a file's size to a number with a unit, where `+` means "more than" and `-` means "less than":

``` bash title="Size-Based Searches"
sudo find / -xdev -type f -size +100M      # (1)!
sudo find /var -type f -size +10M          # (2)!
find ~ -type f -size -1024c                # (3)!
```

1. Files larger than 100 MiB on the root filesystem. Without `-xdev` this would also match `/proc/kcore`, a virtual file that reports a size of many terabytes and occupies no disk at all.
2. Files under `/var` larger than 10 MiB.
3. Files in your home directory smaller than 1,024 bytes.

The units are `c` (bytes), `k` (kibibytes, 1,024 bytes), `M` (mebibytes) and `G` (gibibytes). One rule catches nearly everyone: `find` rounds each file's size *up* to a whole number of the unit before comparing. A 500-byte file counts as 1 `k`, so `-size -1k` ("less than 1 k") matches only empty files, and `-size -1M` does the same. For an exact "smaller than" test, give the size in bytes, as the third example does.

### Filtering by Age

The age tests compare the time a file was last modified with the present:

``` bash title="Age-Based Searches"
find /var/log -name "*.log" -mtime -7      # (1)!
find /tmp -type f -mtime +30               # (2)!
find /etc -newer /etc/hosts                # (3)!
find /var/log -name "*.log" -mmin -60      # (4)!
```

1. Modified less than 7 days ago.
2. Modified 31 or more days ago (see the rounding rule below).
3. Modified more recently than `/etc/hosts` was.
4. Modified less than 60 minutes ago.

`-mtime` counts in whole days and `-mmin` in minutes; `-N` means "less than N ago" and `+N` "more than N ago". `-mtime` has a rounding rule of its own: it drops the fraction of a day before comparing, so a file modified 30.5 days ago counts as 30 and doesn't match `-mtime +30`. In practice, `+30` means "at least 31 days old".

### Filtering by Owner and Permissions

Ownership and permission tests are the basis of most security audits:

``` bash title="Owner and Permission Searches"
sudo find /home -user jsmith                     # (1)!
sudo find /var/www -group webdev                 # (2)!
sudo find / -xdev -type f -perm -4000            # (3)!
sudo find / -xdev -type f -perm -0002            # (4)!
```

1. Files owned by the user `jsmith`.
2. Files whose group is `webdev`.
3. Files with the set-user-ID bit, which run with their *owner's* privileges whoever starts them (`passwd` and `sudo` are two). A short list of known system tools is normal; anything else deserves a look. [File Permissions](file_permissions.md) explains the bit.
4. Regular files that any user on the system can write to. `-type f` matters here: symbolic links always show as writable by everyone, so without it they'd flood the results.

`-perm -MODE` matches files that have *at least* those permission bits set, whatever else they have.

### Combining Filters

Tests written side by side must all be true (AND). `-o` means OR, and `!` means NOT:

``` bash title="Combining Filters"
sudo find /var/log -type f -size +10M -mtime -7                 # (1)!

find /etc -type f \( -name "*.conf" -o -name "*.crt" \)        # (2)!

find /tmp -type f ! -user root                                  # (3)!
```

1. Files in `/var/log` larger than 10 MiB and modified in the last week.
2. Configuration *or* certificate files in `/etc`. The escaped parentheses group the OR. AND binds more tightly than OR, so without them `-type f -name "*.conf" -o -name "*.crt"` means "regular `.conf` files, or anything named `*.crt`", including directories.
3. Files in `/tmp` that aren't owned by root.

---

## Acting on Results: -exec and xargs

Printing the matches is often only the first step; the next is to run a command on each of them. `find` can do that itself with `-exec`, or hand the list to another command with `xargs`.

### -exec: Run a Command on Each Result

`-exec` runs a command for each match, with `{}` standing in for the file's path:

``` bash title="Using -exec"
find /etc/nginx -name "*.conf" -exec grep -H listen {} \;   # (1)!

find /var/www -type f -exec ls -l {} \;                     # (2)!
```

1. Search each `.conf` file for `listen` lines; `-H` prints the file name before each match. `\;` ends the command (the backslash stops the shell from treating `;` as its own command separator).
2. Show the permissions and owner of each file.

**Efficiency note:** ending with `\;` starts the command once per file. Ending with `+` instead passes as many paths as fit onto each command line, which is far faster on large result sets and handles any file name safely:

``` bash title="-exec with + (More Efficient)"
find /etc/nginx -name "*.conf" -exec grep -H listen {} +   # (1)!
```

1. Runs `grep -H listen file1 file2 file3 ...` as few times as possible.

### Deleting What You Found

`find` has a built-in `-delete` action, and it's the most dangerous thing in this article. Always run the same command with `-print` first, read the list, and only then swap in `-delete`:

``` bash title="⚠️ Caution (Modifies Files): Preview, Then Delete"
find /var/log/myapp -name "*.log.gz" -mtime +30 -print    # (1)!
find /var/log/myapp -name "*.log.gz" -mtime +30 -delete   # (2)!
```

1. ✅ Safe (Read-Only): the list of what would be deleted.
2. The same tests, now deleting. Run it as the application's own user, or with `sudo` only if root owns the files.

!!! danger "`-delete` must come last"
    `find` evaluates its expression left to right, so `-delete` acts on everything that passed the tests *before* it. `find /var/log/myapp -delete -name "*.log.gz"` deletes `/var/log/myapp` itself and everything in it, and only then checks the names. Keep the tests first and `-delete` at the end, and copy the exact command you previewed.

### xargs: Pipe Results to Another Command

`xargs` reads a list from its standard input and runs a command with the items as arguments, which lets any command that produces a list feed `find`'s results to another:

``` bash title="Using xargs Safely"
find ~/reports -type f -name "*.txt" -print0 | xargs -0 grep -l "invoice"   # (1)!
```

1. Every `.txt` file under `~/reports` that contains `invoice`. `-print0` ends each path with a null byte, and `xargs -0` splits on null bytes.

Always pair `-print0` with `xargs -0`. A plain `find | xargs` splits its input on spaces, quotes and backslashes, so a file named `Q3 report.txt` arrives as two arguments, `Q3` and `report.txt`, and the command acts on the wrong files. Null bytes are the one character no file name can contain.

For most jobs, `-exec … {} +` does the same work with no pipe and no splitting problem. `xargs` earns its place when you need its extras, such as `-P` to run several commands in parallel.

---

## Common Real-World Patterns

=== "Find a Config File"

    You know a service is configured somewhere but don't know the exact path.

    ``` bash title="Hunting Config Files"
    # By service name (usually works)
    find /etc -name "*nginx*" -type f

    # By extension, then by content
    find /etc -type f -name "*.conf" | grep -i myapp
    sudo find /etc -type f \( -name "*.yml" -o -name "*.yaml" \) -exec grep -l "myapp" {} +

    # Service unit files often point to the config
    systemctl cat myapp.service | grep -iE 'config|conf|env'
    ```

    **Pattern:** Start with the service name. If that fails, look for the config in the unit file — it usually references the path directly.

=== "Find Large Files Eating Disk"

    The disk is full, and you need to know what's using the space.

    ``` bash title="Finding Large Files"
    sudo find / -xdev -type f -size +100M -exec du -h {} + | sort -hr | head -20   # (1)!

    sudo find /var -xdev -type f -size +10M -mtime -1    # (2)!
    ```

    1. The 20 largest files over 100 MiB on the root filesystem, biggest first. `du -h` prints each file's size in readable units, and `sort -hr` understands those units.
    2. Large files under `/var` modified in the last day: the ones that are growing now.

    **Pattern:** use `sudo du -xsh /var/* | sort -hr | head -10` (from [Filesystem Hierarchy](filesystem_hierarchy.md#quick-reference)) to find which directory is growing, then drill in with `find -size`.

=== "Find Recently Changed Files"

    Something broke recently, and you want to know what changed.

    ``` bash title="Finding Recent Changes"
    sudo find /etc -type f -mtime -1                       # (1)!

    sudo find /etc /var/lib /opt -type f -mmin -60         # (2)!

    sudo find /etc -type f -newer /etc/hosts               # (3)!
    ```

    1. Files in `/etc` changed in the last 24 hours.
    2. Files changed in the last hour across the directories where configuration and state live.
    3. Files changed more recently than a reference file, here `/etc/hosts`.

    **Pattern:** before a planned change, create your own reference point with `touch ~/before-change`. Afterwards, `sudo find / -xdev -type f -newer ~/before-change` lists everything modified since.

=== "Find Files by Owner"

    Auditing user files, or tracking down orphaned files after a user was removed.

    ``` bash title="Finding Files by Owner"
    find /home /var /opt -user jsmith 2>/dev/null   # (1)!

    find / -nouser 2>/dev/null | head -20   # (2)!

    find /home -user root -type f 2>/dev/null   # (3)!
    ```

    1. All files owned by a specific user.
    2. Files with no valid owner (user was deleted).
    3. Files owned by root inside users' home directories, where they're usually left behind by someone running a command with `sudo`.

---

## Quick Reference

### Tool Selection

| Tool | Speed | Accuracy | Best For |
|------|-------|----------|----------|
| `which` | Instant | Always current | Finding executables in `$PATH` |
| `type -a` | Instant | Always current | Finding all versions of an executable |
| `locate` | Very fast | May be stale | Interactive name search |
| `find` | Moderate | Always current | Scripts, precise searches, multiple criteria |

### find Filter Cheatsheet

| Filter | Example | What It Matches |
|--------|---------|-----------------|
| `-name` | `-name "*.conf"` | Files matching the pattern (case-sensitive) |
| `-iname` | `-iname "*.Conf"` | Case-insensitive name match |
| `-type f` | `-type f` | Regular files only |
| `-type d` | `-type d` | Directories only |
| `-type l` | `-type l` | Symbolic links only |
| `-size +N` | `-size +100M` | Larger than N |
| `-size -N` | `-size -1024c` | Smaller than N (sizes round up to the unit, so use bytes) |
| `-mtime -N` | `-mtime -7` | Modified in last N days |
| `-mtime +N` | `-mtime +30` | Modified more than N whole days ago (31+ days) |
| `-mmin -N` | `-mmin -60` | Modified in last N minutes |
| `-user` | `-user jsmith` | Owned by user |
| `-group` | `-group www-data` | Owned by group |
| `-nouser` | `-nouser` | No valid owner (deleted user) |
| `-perm -MODE` | `-perm -4000` | At least these permission bits set |
| `\( … -o … \)` | `\( -name "*.yml" -o -name "*.yaml" \)` | Either test (group ORs in parentheses) |
| `-xdev` | `find / -xdev …` | Stay on one filesystem |
| `-exec … {} +` | `-exec grep -l x {} +` | Run a command on the matches, batched |
| `-delete` | (last, after `-print` preview) | Delete the matches |
| `2>/dev/null` | (end of command) | Suppress permission errors |

---

## Practice Exercises

??? question "Exercise 1: Find a Known File"
    Find the SSH server configuration file on the system. You know it's named `sshd_config` but not the exact path.

    ??? tip "Solution"
        ``` bash title="Finding sshd_config"
        find /etc -name "sshd_config"
        # /etc/ssh/sshd_config
        ```

        Or with `locate` for speed:

        ``` bash title="Using locate"
        locate sshd_config
        # /etc/ssh/sshd_config
        # /usr/share/doc/openssh/examples/sshd_config
        ```

        Note that `locate` may return documentation copies too — `find` is more precise when you know the directory to start from.

??? question "Exercise 2: Disk Space Investigation"
    Find all files larger than 50MB in `/var`. List them with human-readable sizes, sorted largest first.

    ??? tip "Solution"
        ``` bash title="Finding Large Files in /var"
        sudo find /var -xdev -type f -size +50M -exec du -h {} + | sort -hr
        ```

        `-exec du -h {} +` prints each file's size and path, in as few `du` runs as possible. `sort -h` understands sizes such as `120M` and `1.4G`, and `-r` puts the largest first.

        A common alternative, `find … | xargs ls -lh`, has a trap: when `find` matches nothing, `xargs` still runs `ls` once with no arguments, and you get a listing of the current directory instead of an empty result. `-exec … +` never runs the command when there are no matches.

??? question "Exercise 3: Recent Changes Audit"
    Something changed in `/etc` in the last 24 hours and a service is now broken. Find all files modified recently so you know what to investigate.

    ??? tip "Solution"
        ``` bash title="Finding Recent Changes in /etc"
        find /etc -type f -mtime -1
        ```

        If the change happened within the last hour:

        ``` bash title="Very Recent Changes"
        find /etc -type f -mmin -60
        ```

        Once you've found the file, compare it with a backup using `diff`, or with the last version in the configuration repository, if the team keeps one.

??? question "Exercise 4: Orphaned Files"
    A user `olddev` was removed from the system. Find all files they left behind under `/home`, `/var`, and `/opt`.

    ??? tip "Solution"
        ``` bash title="Finding Files by Deleted User"
        sudo find /home /var /opt -nouser            # (1)!

        sudo find /home /var /opt -uid 1042          # (2)!
        ```

        1. Every file whose owner ID no longer belongs to any account.
        2. The files of one particular former account, if you know its user ID (UID).

        Once the account is gone, `-user olddev` fails with `invalid user name or UID argument to -user: 'olddev'`, because there's no longer a name to look up. The files still record the old numeric UID, and `ls -l` shows that number (`1042`) where the name used to be. If a new account is later created with the same UID, it silently inherits all of them, which is why orphaned files are worth finding and reassigning or removing.

---

## Quick Recap

- **`which`** — the first match on your `PATH`; `type -a` shows every match, in the order they'd run
- **`locate`** — fast name search against a database rebuilt daily; may be stale, `sudo updatedb` refreshes it
- **`find`** — a live walk of the directory tree; the right tool for scripts and precise searches
- **`find` tests:** `-name`, `-type`, `-size` (rounds up: use bytes for "smaller than"), `-mtime` (whole days), `-user`, `-perm`, `-nouser`; group ORs in `\( \)`
- **Acting on results:** `-exec command {} +` for batches, `-print0 | xargs -0` when you need `xargs`, and `-print` before `-delete`, every time
- **`-xdev`** keeps a search off other filesystems and `/proc`; `2>/dev/null` hides permission errors

## What's Next?

[Finding Help](finding_help.md) is next: reading man pages efficiently, `--help`, and getting answers about a command you've never seen before.

---

## Further Reading

### Command References

- `man find` — the complete `find` manual; extensive and worth reading
- `man locate` — locate options and database management
- `man xargs` — full xargs documentation, including parallel execution with `-P`
- `man updatedb` — how the `locate` database is built, and which paths it skips

### Deep Dives

- [GNU findutils Manual](https://www.gnu.org/software/findutils/manual/find.html) — the authoritative `find` reference
- [The Art of Command Line: Processing Files and Data](https://github.com/jlevy/the-art-of-command-line#processing-files-and-data) — practical `find`, `xargs` and text-processing patterns

### Official Documentation

- [plocate](https://plocate.sesse.net/) — the `locate` implementation current distributions ship

