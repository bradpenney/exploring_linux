---
date: "2025-11-21 16:34"
title: Safe Exploration of a Linux Server
description: Explore a Linux server without changing anything - which commands only read, how to browse directories and files, follow a live log, and what to avoid.
---

# Safe Exploration

!!! tip "Part of Day One"
    This is the fourth article in the [Day One: Getting Started](overview.md) series. You should have already completed [Getting Access](getting_access.md), [Orientation](orientation.md), and [Understanding Your Permissions](permissions.md).

The quickest way to learn an unfamiliar server is to look around it: where the application lives, what its configuration says, and what its logs have recorded. Looking is safe as long as every command you run only reads, and the worry about breaking something is a good instinct to keep while you learn which commands those are.

This article sorts commands into the ones that only read and the ones that change things, then covers the read-only tools for directories, for files of any size, and for logs that are still being written.

## The Exploration Workflow

Every command in this article sits inside the read-only zone:

<figure markdown>
![Two zones. Inside the read-only zone, which changes nothing: look at directories with ls -la and tree -L 2; read files with cat, less, head and tail; watch a log live with tail -f. Outside it, commands that change things and wait for later: rm, mv, cp, chmod and chown, systemctl restart, the vim and nano editors, the > and >> redirects, and sudo anything.](../images/safe_exploration/read_only_zone.svg){ width="900" }
<figcaption>Everything on the left is safe to run anywhere. Everything on the right waits until you know the system.</figcaption>
</figure>

---

## The Golden Rule: Read, Don't Write

The two tabs below list the same split as the figure: commands that only read, and commands that change something:

=== ":material-check-circle: Safe Commands (Read-Only)"

    These commands **only read data**, so you can use them freely:

    | Command | What It Does | Safety Level |
    |---------|-------------|--------------|
    | `ls` | List files and directories | ✅ Completely safe |
    | `tree` | Show directory structure | ✅ Completely safe |
    | `cat`, `less` | View file contents | ✅ Completely safe |
    | `head`, `tail` | View beginning/end of files | ✅ Completely safe |
    | `pwd`, `cd` | Check/change location | ✅ Completely safe |
    | `whoami`, `id` | Check your identity | ✅ Completely safe |

=== ":material-alert: Dangerous Commands (Modify Data)"

    These commands **change things**, so leave them out of exploration:

    | Command | What It Does | Why It's Dangerous |
    |---------|-------------|-------------------|
    | `rm` | Delete files | ⚠️ Cannot be undone |
    | `mv` | Move/rename files | ⚠️ Can overwrite files |
    | `cp` | Copy files | ⚠️ Silently overwrites a file already at the destination |
    | `chmod`, `chown` | Change permissions | ⚠️ Can break access control |
    | `systemctl restart/stop` | Modify services | 🚨 Can disrupt service |
    | `vim`, `nano` | Open editor | ⚠️ Might accidentally save changes (use `less` to read instead) |
    | `>` or `>>` | Redirect output to file | ⚠️ Can overwrite or create files |
    | `sudo` anything | Run as root | 🚨 Maximum impact if wrong |

---

## Exploring Directories

Directories come first, because knowing what's in one tells you which files are worth opening.

### Look Before You Leap

Before going into a directory, list what's there:

``` bash title="✅ Safe: List Directory Contents" linenums="1"
ls -la /var/log/
```

The `-la` flags give you the full picture:

- `-l`: long format (permissions, owner, size, date)
- `-a`: also show hidden files (names starting with `.`)

### What Those Columns Mean

[Understanding Your Permissions](permissions.md) decoded the permission string; here's the whole `ls -la` line, column by column:

``` text title="Reading an ls -la Line"
drwxr-xr-x 2 root root 4096 Jan 15 10:30 nginx
│          │ │    │    │    │            └─── Filename
│          │ │    │    │    └────────────────── Last modified (when changed)
│          │ │    │    └─────────────────────── Size in bytes
│          │ │    └──────────────────────────── Group
│          │ └─────────────────────────────────── Owner
│          └──────────────────────────────────────  Link count
└─────────────────────────────────────────────────  Permissions (d=dir, -=file, see previous article for rwx details)
```

**For exploration, focus on:** filename, size, and last modified date. These tell you what's here, how big it is, and how recent it is.

### Explore Directory Trees

`tree` shows a directory's structure without opening any files:

``` bash title="✅ Safe: Show Directory Tree" linenums="1"
tree /var/www/ -L 2  # (1)!
```

1. `-L 2` limits the output to 2 levels deep. Without a depth limit, `tree` lists every subdirectory, which on a large application directory can mean thousands of lines.

``` text title="Example Output"
/var/www/
├── html
│   ├── index.html
│   └── assets
└── app
    ├── config
    └── logs
```

??? tip "tree Not Installed?"
    Minimal servers often don't have `tree`. `find` lists the directories to the same depth:

    ``` bash title="✅ Safe: Tree Alternative" linenums="1"
    find /var/www -maxdepth 2 -type d
    ```

---

## Reading Files Safely

Which reading tool to use depends on the file's size, and on whether you want all of it or just one end.

### Quick Peek at Small Files

`cat` prints a whole file to the terminal, which is exactly right for a file of a few lines:

``` bash title="✅ Safe: View Entire File" linenums="1"
cat /etc/hostname
# prod-web-01
```

On a large file, `cat` scrolls thousands of lines past faster than you can read them. Check the size with `ls -l` first.

### Browse Large Files

For anything more than a screenful, use `less`, which shows one page at a time. `/etc/services`, the list of well-known network port numbers, is a good file to practice on: every account can read it, on every distribution, and it runs to thousands of lines:

``` bash title="✅ Safe: Browse with less" linenums="1"
less /etc/services
```

**Navigation in `less`:**

| Key | Action |
|-----|--------|
| `Space` | Page down |
| `b` | Page up |
| `g` | Go to beginning |
| `G` | Go to end |
| `/pattern` | Search forward |
| `n` | Next search match |
| `q` | Quit |

### View Just the Beginning or End

Often you don't need the entire file: the start shows its format, and the end shows its most recent activity.

=== ":material-arrow-up-bold: Beginning (`head`)"

    **When to use this:**

    - Check file format or headers (CSV files, config files)
    - See the shebang line in scripts (`#!/bin/bash`)
    - Preview what a file contains without opening it all
    - Check documentation structure (README files, man pages)

    ``` bash title="✅ Safe: First 20 Lines" linenums="1"
    head -n 20 /var/log/nginx/access.log
    ```

    ``` bash title="✅ Safe: First 10 Lines (default)" linenums="1"
    head /etc/hosts
    ```

=== ":material-arrow-down-bold: End (`tail`)"

    **When to use this:**

    - **Most common:** view recent log entries (logs add new lines at the end)
    - See the latest errors or activity
    - Check if a process recently wrote to a file
    - Find the current state vs historical data

    ``` bash title="✅ Safe: Last 20 Lines" linenums="1"
    tail -n 20 /var/log/nginx/access.log
    ```

    ``` bash title="✅ Safe: Last 10 Lines (default)" linenums="1"
    tail /var/log/nginx/error.log
    ```

    Application logs like these are often readable by more accounts than the system logs. If one gives "Permission denied", [Understanding Your Permissions](permissions.md) explains why, and who to ask.

=== ":material-arrow-expand-vertical: Headers + Recent"

    !!! tip "Advanced Pattern - Don't Worry About Memorizing This"
        This is a handy trick once you're comfortable with `head` and `tail`. For Day One, the basic commands are enough.

    **When to use this:**

    - See column headers plus the most recent entries (filesystem usage, process lists)
    - Check table structure and latest data without scrolling through everything
    - Common pattern: "Show me what the columns mean and the last few entries"

    ``` bash title="✅ Safe: Filesystem Headers + Last 3 Mounts" linenums="1"
    df -h | { read -r header; echo "$header"; tail -n 3; }  # (1)!
    # Filesystem      Size  Used Avail Use% Mounted on
    # /dev/sda5       100G   45G   50G  48% /data
    # /dev/sdb1       500G  320G  180G  64% /backups
    # tmpfs           7.8G     0  7.8G   0% /run/user/1000
    ```

    1. `{ ...; }` groups commands so they share one input. `read -r header` takes exactly one line (the column headings) and `echo` prints it; `tail -n 3` then gets everything after it and prints the last three lines.

    **What you see:** the header row explaining the columns, then just the last 3 filesystem mounts, skipping everything in between.

    The same pattern works on any command that prints a table with a header row:

    ``` bash title="✅ Safe: Process List Headers + Last 5 Processes" linenums="1"
    ps aux | { read -r header; echo "$header"; tail -n 5; }
    ```

    You'll sometimes see this written with `head -n 1` in place of `read`. That version only works by luck: `head` reads a large block from the pipe to find the first line, and the lines it doesn't print are gone, so `tail` often gets nothing. `read` takes one line and leaves the rest.

### Follow a File in Real-Time

Watching a log as it's written lets you see a request arrive, or an error appear, the moment it happens:

**Using `tail -f` (most common):**

``` bash title="✅ Safe: Watch Log Updates Live" linenums="1"
tail -f /var/log/nginx/access.log
```

New lines appear as they're written. Press `Ctrl+C` to stop.

**Using `less` + `F` key:**

If you're already viewing a file in `less`, press `F` to enter follow mode (same as `tail -f`). Press `Ctrl+C` to stop following and return to normal `less` navigation.

``` bash title="✅ Safe: View File, Then Follow" linenums="1"
less /var/log/nginx/access.log
# Press F to start following
# Press Ctrl+C to stop following
# Press q to quit less
```

**When to use which:**

- Use `tail -f` when you know you want to follow from the start
- Use `less` + `F` when you're browsing a file and decide you want to follow it

---

## Safe Exploration Checklist

Before running any command, check it against these questions:

| Question | If Yes... |
|----------|-----------|
| Does this command have `rm`, `mv`, or `>` in it? | Stop. Review carefully. |
| Does this require `sudo`? | Double-check you need it. |
| Am I opening an editor (`vim`, `nano`)? | Be careful not to save accidentally. |
| Does this command modify a service? | Don't run it during exploration. |
| Am I only reading or viewing data? | Go ahead. |

---

## Common Day One Exploration Tasks

Three questions come up on almost every first visit, and each tab answers one:

=== ":material-folder-open: What's in This Directory?"

    `ls -la` answers it in one command:

    ``` bash title="✅ Safe: List Everything with Details" linenums="1"
    ls -la
    ```

    **Look for:**

    - Files and directories (first column: `-` = file, `d` = directory)
    - File sizes (helpful to know before opening)
    - Last modified dates (when was this last touched?)

=== ":material-file-document-multiple: Where Are the Logs?"

    The system's own logs live in `/var/log/`, but their names depend on the distribution family:

    ``` bash title="✅ Safe: Explore the Log Directory" linenums="1"
    ls -la /var/log/
    ```

    === "RHEL / Fedora"

        - `messages`: general system messages
        - `secure`: logins, `sudo` use, and other authentication events
        - `dnf.log`: package installs and updates
        - `audit/`: the security audit log

        `messages` and `secure` are readable only by root (`-rw-------`), so `less /var/log/messages` gives a regular account "Permission denied".

    === "Debian / Ubuntu"

        - `syslog`: general system messages
        - `auth.log`: logins, `sudo` use, and other authentication events
        - `kern.log`: kernel messages
        - `dpkg.log` and `apt/`: package installs and updates

        These are readable by root and the `adm` group. Debian 12 and later no longer install `rsyslog`, the service that writes them, by default, so on a newer Debian server they may not exist at all.

    Applications usually add their own directories alongside these (`nginx/`, `httpd/` or `apache2/`, and so on). Whatever the family, if the system log files are missing or unreadable, the same messages are in the systemd journal, which [Reading Logs](reading_logs.md) covers.

=== ":material-file-eye: What's in This File?"

    Pick the tool by the file's size:

    **Quick peek at a small file:**

    ``` bash title="✅ Safe: View a Small File" linenums="1"
    cat /etc/hostname
    ```

    **Browse a larger file:**

    ``` bash title="✅ Safe: Browse with less" linenums="1"
    less /etc/services
    ```

    **See just the end (for logs):**

    ``` bash title="✅ Safe: Last 20 Lines" linenums="1"
    tail -n 20 /var/log/nginx/access.log
    ```

---

## Practice Problems

All three problems are read-only, and safe on any server:

??? question "Problem 1: Explore a Directory"
    Navigate to `/var/log` and explore its structure without opening any files.

    1. List all files and directories with details
    2. Notice the file sizes and dates
    3. Try using `tree` if available

    **Hint:** Use `ls -la` and optionally `tree`.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Explore /var/log" linenums="1"
        ls -la /var/log   # (1)!

        tree /var/log -L 2   # (2)!
        ```

        1. List everything with details.
        2. Show directory tree (if `tree` is installed).

        **What to notice:**

        - Directory vs file (first column: `d` = directory, `-` = file)
        - File sizes (some logs can be very large)
        - Last modified dates (when was this last touched?)
        - Ownership (most are owned by root or by a service's own account)
        - Which files have no `r` for "others": those are the ones your account can't read

??? question "Problem 2: Read a Log File"
    Find out whether your account can read the main system log.

    1. Find the system log file for your distribution family in `/var/log`
    2. Try to view its last 20 lines
    3. If that works, follow it in real time for a few seconds; if it doesn't, find out why

    **Hint:** Use `tail` with `-n 20` and `-f`, and `ls -l` if you're refused.

    ??? tip "Answer"
        ``` bash title="✅ Safe: View Recent System Logs" linenums="1"
        tail -n 20 /var/log/messages   # (1)!
        tail -f /var/log/messages      # (2)!
        ls -l /var/log/messages        # (3)!
        ```

        1. The last 20 lines. On Debian and Ubuntu the file is `/var/log/syslog`.
        2. Follow in real time (press `Ctrl+C` to stop).
        3. If you got "Permission denied", this shows why: `-rw-------` and owner `root` on the RHEL family, or `-rw-r-----` with group `adm` on Debian and Ubuntu.

        **What to notice:**

        - A refusal here is normal for a developer account; the system log is protected because it records security events
        - When it's readable: the timestamp on each line, the name of the service that wrote it, and the mix of informational messages, warnings and errors
        - Either way, [Reading Logs](reading_logs.md) shows `journalctl`, which reads the same messages from the systemd journal

??? question "Problem 3: Explore Your Home Directory"
    Get familiar with where your personal files live.

    1. List all files in your home directory (including hidden files)
    2. Look at the structure with `tree` if available
    3. Use `less` to browse your `.bashrc` or `.profile` file

    **Hint:** Use `cd ~` to go home, then `ls -la` to list everything.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Explore Your Home" linenums="1"
        cd ~   # (1)!

        ls -la   # (2)!

        tree -L 1   # (3)!

        less .bashrc   # (4)!
        ```

        1. Go to your home directory.
        2. List everything including hidden files.
        3. View directory tree.
        4. Browse your bash config (read-only, safe).

        **What to notice:**

        - Hidden files start with `.` (like `.bashrc`, `.profile`)
        - Your home directory is your personal workspace
        - Config files here customize your terminal experience

---

## Day One Exploration Cheat Sheet

The commands from this article, by task:

| Task | Safe Commands | What to Look For | Avoid |
|------|---------------|------------------|-------|
| **Explore a directory** | `ls -la`<br/>`tree -L 2` | File sizes, dates, permissions | `rm`, `mv` - Don't delete or move |
| **Find logs** | `ls -la /var/log/` | `messages` and `secure` (RHEL family), `syslog` and `auth.log` (Debian/Ubuntu), application directories | Don't modify or delete logs |
| **Read a file** | `cat filename`<br/>`less filename`<br/>`head -n 20 filename`<br/>`tail -n 20 filename` | File contents, structure, recent entries | `vim`, `nano` - Don't edit accidentally |
| **Follow logs live** | `tail -f logfile`<br/>`less` then press `F` | Real-time updates, errors as they happen | `>`, `>>` - Don't redirect to files |
| **When unsure** | Use `command --help` | Command documentation | Never run with `sudo` unless certain |

**Golden rule:** If you're just looking, you're safe. If you're changing, stop and think.

---

## Quick Recap

**The golden rule:** Read-only commands can't break things. Stay in that lane during Day One.

- **Navigate:** `ls -la` to list, `tree -L 2` for structure
- **Read files:** `cat` for small files, `less` for large ones, `head`/`tail` for beginning or end
- **Watch live:** `tail -f` to follow a log as it's written
- **Before you open:** run `ls -l filename` first; the size tells you whether `cat` will do or you need `less`
- **Permission denied on a log:** normal for system logs on a developer account; the journal is the next place to look

See the [cheat sheet above](#day-one-exploration-cheat-sheet) for a full command reference.

## What's Next?

[Reading Logs](reading_logs.md) comes next: finding the log that explains a failure, reading the systemd journal with `journalctl`, and filtering it down to the lines that matter.

---

## Further Reading

### Command References

- `man ls` - List directory contents with all options
- `man less` - View file contents interactively
- `man cat` - Display file contents
- `man head` - Output the first part of files
- `man tail` - Output the last part of files
- `man tree` - Display directory trees

### Deep Dives

- [Explain Shell](https://explainshell.com/) - Visual breakdown of shell commands
- [TLDR Pages](https://tldr.sh/) - Simplified command examples
- [OverTheWire: Bandit](https://overthewire.org/wargames/bandit/) - Security wargame for learning Linux commands safely in a controlled environment

### Official Documentation

- [GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/) - Official docs for `ls`, `cat`, `head`, `tail`, etc.

