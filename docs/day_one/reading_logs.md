---
date: "2025-11-21 16:34"
title: "Reading Linux Logs: journalctl, tail and grep"
description: "Debug a Linux server from its logs: read the systemd journal with journalctl, then follow and search log files with tail and grep, on RHEL and Debian alike."
---

# Reading Logs Like a Pro

!!! tip "Part of Day One"
    This is the fifth article in the [Day One: Getting Started](overview.md) series. You should have already completed [Getting Access](getting_access.md), [Orientation](orientation.md), [Understanding Your Permissions](permissions.md), and [Safe Exploration](safe_exploration.md).

Something broke. The app is throwing errors, users are complaining, and the first request from the team is "can you check the logs?" On an unfamiliar server, that means files full of timestamps and terse messages, with no obvious place to begin.

Almost every production investigation starts here, because the logs are the system's own record of what it was doing when things went wrong. This article covers where that record lives, how to read the two kinds of log (the systemd journal and plain log files), and how to narrow thousands of lines down to the few that explain the failure.

## The Investigation Workflow

Investigating with logs is a narrowing loop: start with the service's own logs, filter, and look again until a pattern shows.

<figure markdown>
![Investigating with logs. Something is broken: start with the service's own logs, journalctl -u nginx, then errors only, journalctl -p err. If a pattern shows, narrow to the moment it broke with journalctl --since and --until, and find the root cause. If not, check the flat-file logs with tail /var/log/app/, search inside them with grep -i error, and look again.](../images/reading_logs/investigation.svg){ width="900" }
<figcaption>Start with the service, narrow to errors, then to the moment it broke.</figcaption>
</figure>

---

## Where Are the Logs?

On current Linux distributions, logs come from two places, and knowing which to check first saves time.

**The systemd journal.** systemd is the program that starts and supervises services on almost every modern distribution, and its logging component, `systemd-journald`, collects what every service prints, the kernel's messages, and systemd's own record of services starting, stopping and crashing. `journalctl` is how you read it. For anything involving a service, start here.

**Plain log files** in `/var/log/` are written by applications that manage their own logging. Web servers such as nginx and Apache keep their detailed request and error logs this way, as does a lot of application code, so for those the journal shows only startup messages and the files hold the rest.

The system's own log files differ by distribution family:

=== "RHEL / Fedora"

    RHEL, Rocky Linux and AlmaLinux install `rsyslog`, a service that copies journal messages into text files: general messages go to `/var/log/messages` and authentication events to `/var/log/secure`. Both are readable only by root. If they're missing on your server, it logs to the journal alone.

=== "Debian / Ubuntu"

    Ubuntu installs `rsyslog`, which writes general messages to `/var/log/syslog` and authentication events to `/var/log/auth.log`, readable by root and the `adm` group. Debian 12 and later no longer install `rsyslog` by default, so on a newer Debian server those files may not exist; the same messages are in the journal.

Either way, the journal has everything, which is why this article starts with it. The SSH service is a good example of the family differences: it's called `sshd` on the RHEL family and `ssh` on Debian and Ubuntu.

| You're investigating... | Start with |
|------------------------|------------|
| A system service (nginx, SSH, your app) | `journalctl -u servicename` |
| Authentication failures | `journalctl -u sshd` (RHEL family) or `journalctl -u ssh` (Debian/Ubuntu) |
| Kernel / hardware events | `journalctl -k` |
| App log files (nginx access logs, custom logs) | `tail`, `grep` on `/var/log/appname/` |
| Not sure where to start | `journalctl -p err --since "1 hour ago"` |

**Application-specific log files** often live in:

- `/var/log/appname/`
- `/opt/appname/logs/`
- `/home/appuser/logs/`
- Wherever the app was configured to write them

Ask your team: "Where do the application logs live?" Every app is different.

---

## journalctl — System and Service Logs

`journalctl` reads the journal for every service systemd manages, so there's no log file path to find for each one. Reading other services' entries does need the right group, though:

!!! tip "Access Requirements"
    Without extra permissions, `journalctl` shows only your own user's entries, and system services' entries are simply missing. Members of the `systemd-journal` group can read the whole journal, and many distributions extend that to the administrators' group (`wheel` or `adm`). If your output looks suspiciously empty, check `id`, then either use `sudo journalctl` or ask to be added to `systemd-journal`, which grants read access to the journal and nothing else.

### Logs for a Specific Service

`-u` (for "unit", systemd's name for a service) narrows the journal to one service, with no hunting for the right log file:

``` bash title="✅ Safe: Nginx Logs Only" linenums="1"
journalctl -u nginx
```

``` bash title="✅ Safe: Your Application's Logs Only" linenums="1"
journalctl -u myapp
```

The SSH service is one of the places the two families differ:

=== "RHEL / Fedora"

    ``` bash title="✅ Safe: SSH Logs Only" linenums="1"
    journalctl -u sshd
    ```

=== "Debian / Ubuntu"

    ``` bash title="✅ Safe: SSH Logs Only" linenums="1"
    journalctl -u ssh
    ```

A wrong unit name isn't an error: `journalctl` just prints `-- No entries --`. If a service seems to have logged nothing, check its exact name with `systemctl list-units --type=service`.

### View All Recent Logs

With no filter, `journalctl` shows everything; `-n` limits it to the most recent entries:

``` bash title="✅ Safe: Recent System Logs" linenums="1"
journalctl -n 50
```

That's the last 50 entries, from every service.

### Follow Logs in Real-Time

`-f` (follow) keeps the output open and prints new entries as they arrive:

``` bash title="✅ Safe: Follow All Logs" linenums="1"
journalctl -f
```

It works like `tail -f`, but across the whole journal at once. Add `-u servicename` to follow one service, and press `Ctrl+C` to stop.

### Show Only Errors and Warnings

Every journal entry has a priority, and `-p` shows entries at a given priority and everything more severe:

``` bash title="✅ Safe: Errors and Above" linenums="1"
journalctl -p err
```

The priorities, from most to least severe, are `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info` and `debug`. `-p err` shows the first four; use `-p warning` to include warnings as well.

### Logs Since a Specific Time

`--since` and `--until` take a time, a date and time, or plain words:

``` bash title="✅ Safe: Logs from the Last Hour" linenums="1"
journalctl --since "1 hour ago"
```

``` bash title="✅ Safe: Logs from Today" linenums="1"
journalctl --since today
```

``` bash title="✅ Safe: Logs from Specific Time Range" linenums="1"
journalctl --since "2024-01-15 14:00" --until "2024-01-15 15:00"
```

How far back you can go depends on where the journal is stored. Many servers keep it on disk, so it survives a reboot; some keep it only in memory, so each reboot starts it fresh. `journalctl --list-boots` shows which: a single line means only the current boot is available. The same applies to `journalctl -k`, which shows kernel messages from the current boot unless you ask for an earlier one with `-b -1`.

### Combine Service, Time, and Priority

The filters combine, which is usually the right first command for a service problem:

``` bash title="✅ Safe: Recent Errors from Your Application" linenums="1"
journalctl -u myapp --since "1 hour ago" -p err
```

One command narrows by service, time and severity at once.

---

## Reading Common Log Formats

Before reaching for `tail` or `grep`, it helps to know what you're looking at. Log formats vary by application; these are the three you'll meet most:

=== ":material-text-box-outline: Syslog Format"

    General system events follow this format, both in the `rsyslog` files and in `journalctl`'s default output:

    ``` text title="A Syslog-Format Line"
    Jan 15 14:23:45 prod-web-01 nginx[1234]: 2024/01/15 14:23:45 [error] ...
    ```

    | Part | Meaning |
    |------|---------|
    | `Jan 15 14:23:45` | Timestamp |
    | `prod-web-01` | Hostname (useful when logs from several servers are collected in one place) |
    | `nginx[1234]` | Service name and process ID |
    | Everything after `:` | The actual message |

=== ":material-web: Nginx Access Log"

    Every HTTP request to your server leaves a line here:

    ``` text title="An Access Log Line"
    192.168.1.50 - - [15/Jan/2024:14:23:45 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0..."
    ```

    | Part | Meaning |
    |------|---------|
    | `192.168.1.50` | Client IP address |
    | `[15/Jan/2024:14:23:45 +0000]` | Timestamp |
    | `"GET /api/users HTTP/1.1"` | HTTP method, path, and protocol |
    | `200` | HTTP status code |
    | `1234` | Response size in bytes |

    **What to look for:**

    - `4xx` codes: client errors (404 not found, 401 unauthorized)
    - `5xx` codes: server errors (500 internal error, 502 bad gateway)

    ``` bash title="✅ Safe: Find All 500 Errors" linenums="1"
    grep '" 500 ' /var/log/nginx/access.log
    ```

=== ":material-alert-circle: Nginx Error Log"

    When something goes wrong on the server side, it ends up here:

    ``` text title="An Error Log Line"
    2024/01/15 14:23:45 [error] 1234#0: *5678 connect() failed (111: Connection refused) while connecting to upstream
    ```

    Unlike access logs, error logs describe the problem: the `[error]` level and the message say directly what went wrong. Here, nginx couldn't reach its *upstream*, the application it forwards requests to, which usually means that application is down or listening somewhere else. Look for words like `failed`, `refused`, `timeout` and `upstream`.

---

## Flat File Log Commands

Applications that write their own files, such as nginx's access and error logs, are read with the same small set of tools. Each tab covers one job:

=== ":material-arrow-down: View Recent Entries"

    **When to use:** something just broke and you want to see the last few dozen log lines.

    The most recent entries are at the bottom of a log file, so start there:

    ``` bash title="✅ Safe: Last 20 Lines" linenums="1"
    tail -n 20 /var/log/nginx/error.log
    ```

    ``` bash title="✅ Safe: Last 100 Lines (for more history)" linenums="1"
    tail -n 100 /var/log/nginx/error.log
    ```

    **Key insight:** the number after `-n` controls how many lines you see. Start with 20 to 50 for a quick look; go up to 500 if the problem started a while ago.

=== ":material-play: Watch Live"

    **When to use:** you want to reproduce the problem and watch errors appear in real time.

    `tail -f` keeps the file open and prints new entries as they're written:

    ``` bash title="✅ Safe: Follow Log in Real-Time" linenums="1"
    tail -f /var/log/nginx/access.log
    ```

    Trigger the problem (refresh the page, make an API call) and watch the entries appear. Press `Ctrl+C` to stop.

    **Follow multiple logs at once:**

    ``` bash title="✅ Safe: Watch Access and Error Logs Together" linenums="1"
    tail -f /var/log/nginx/access.log /var/log/nginx/error.log
    ```

    **Key insight:** following two logs at once lets you match requests to errors as they happen, and see which request triggered which error.

=== ":material-file-search: Browse Large Files"

    **When to use:** the log file is large and you need to scroll around, search, or read it like a document.

    ``` bash title="✅ Safe: Open a Log in less" linenums="1"
    less /var/log/nginx/error.log
    ```

    **Navigation inside `less`:**

    | Key | Action |
    |-----|--------|
    | `Space` | Page down |
    | `b` | Page up |
    | `G` | **Jump to end (most recent entries)** |
    | `g` | Jump to beginning |
    | `/pattern` | Search forward |
    | `n` | Next search match |
    | `N` | Previous search match |
    | `q` | Quit |

    **Key insight:** press `G` as soon as a large log opens, to jump to the most recent entries; you almost never want to start at the beginning.

=== ":material-arrow-up: Check the Start"

    **When to use:** you want to see the oldest entries in the file, or check the log's format before searching it.

    ``` bash title="✅ Safe: First 20 Lines" linenums="1"
    head -n 20 /var/log/nginx/error.log
    ```

    **Key insight:** `head` is most useful for confirming the timestamp format a log uses before you `grep` for a time window, since formats vary between applications.

---

## Searching Logs with grep

`grep` prints the lines of a file that match a pattern. These are the flags you'll use most when searching logs:

| Flag | What It Does |
|------|--------------|
| `-i` | Case-insensitive (`error`, `Error`, `ERROR` all match) |
| `-C N` | Show N lines of **C**ontext before AND after each match |
| `-B N` | Show N lines **B**efore each match |
| `-A N` | Show N lines **A**fter each match |
| `-c` | **C**ount matching lines instead of printing them |
| `-m N` | Stop after the first **N** matches |
| `-r` | Search **r**ecursively through a directory |
| `--line-buffered` | Print each match immediately, even when the output goes into another pipe |

### Find All Errors

**When to use:** you want to see every line in a log file that mentions an error.

``` bash title="✅ Safe: Find Error Lines" linenums="1"
grep -i "error" /var/log/nginx/error.log
```

**Key insight:** use `-i` unless you're deliberately matching one capitalization; logs are inconsistent (`error`, `Error` and `ERROR` all appear).

### Find Errors with Context

**When to use:** you found an error but need to understand what led up to it. Errors rarely happen in isolation.

``` bash title="✅ Safe: Show Context Around Errors" linenums="1"
grep -i -C 3 "error" /var/log/nginx/error.log  # (1)!
```

1. `-C 3` shows 3 lines of **C**ontext before AND after each match.

Use `-B` and `-A` separately when you need more on one side than the other:

``` bash title="✅ Safe: More History, Less After" linenums="1"
grep -i -B 5 -A 1 "error" /var/log/nginx/error.log
```

**Key insight:** the lines *before* an error are often more informative than the error line itself, because they show what the system was doing when it failed.

### Recent Errors Only

**When to use:** the log file covers weeks and you only care about recent activity. Searching a multi-gigabyte log is slow, and buries current errors in old ones.

``` bash title="✅ Safe: Search Only Recent Log Entries" linenums="1"
tail -n 500 /var/log/nginx/error.log | grep -i "error"
```

**Key insight:** `tail` cuts the data down before `grep` even runs. Adjust the number to match how far back you need: `-n 100` for a quick check, `-n 2000` on a busy server where the problem started an hour ago.

### Find by Timestamp

**When to use:** you know roughly when something happened and want to narrow the search to that window.

First, check the timestamp format in your log. It varies between applications, and this is where [checking the format](#reading-common-log-formats) with `head` pays off:

``` bash title="✅ Safe: Check Timestamp Format First" linenums="1"
head -n 3 /var/log/nginx/error.log
# 2024/01/15 09:02:11 [notice] 1201#1201: signal process started
```

Then search for entries in that window:

``` bash title="✅ Safe: Find Entries from a Specific Time" linenums="1"
grep "2024/01/15 14:" /var/log/nginx/error.log
```

**Key insight:** be as specific as the format allows. `grep "14:"` is far too broad; `"2024/01/15 14:3"` narrows to a 10-minute window. For anything in the journal, `--since` and `--until` (above) are easier.

### Search Multiple Files

**When to use:** you're not sure which log file contains the error, or you want to sweep a whole log directory at once.

``` bash title="✅ Safe: Search All Logs in a Directory" linenums="1"
grep -r -i "connection refused" /var/log/nginx/
```

For something the kernel reports, such as the system running out of memory, search the kernel's messages in the journal instead:

``` bash title="✅ Safe: Search Kernel Messages" linenums="1"
journalctl -k | grep -i "out of memory"
```

**Key insight:** `-r` prefixes every match with its filename, which shows you *which* log file is actually capturing the errors you're hunting.

### Count Occurrences

**When to use:** you want to gauge the scale of a problem before reading the details.

``` bash title="✅ Safe: Count Error Occurrences" linenums="1"
grep -c "connection refused" /var/log/nginx/error.log
# 47
```

**Key insight:** start with `-c` to judge how big the problem is. Three matches might be noise; 47 is worth a closer look, and whether they're recent is the next question. Once you know the scale, drop the `-c` to read the actual lines.

---

## Log Analysis Patterns

The commands above combine into a few standard investigations. Pick the one that matches your situation:

=== ":material-clock-alert: Something Broke at 2:30pm"

    **Goal:** find out what was happening on the server around a specific time.

    ``` bash title="✅ Safe: Investigate a Time Window" linenums="1"
    journalctl --since "14:25" --until "14:35"
    ```

    Or search a log file directly, once you know its format:

    ``` bash title="✅ Safe: Search a Log File for a Time Window" linenums="1"
    grep "2024/01/15 14:[23]" /var/log/nginx/error.log | less
    ```

    `14:[23]` matches 14:20 to 14:39. **Key insight:** check the log's format first (with `head`) so you know what timestamp pattern to search for.

=== ":material-repeat: The App Keeps Crashing"

    **Goal:** find which error is happening most often, so you know where to start.

    If your app is a systemd service:

    ``` bash title="✅ Safe: Find Most Common Errors (systemd service)" linenums="1"
    journalctl -u myapp --since today -p err -o cat | sort | uniq -c | sort -rn | head -10  # (1)!
    ```

    1. `-o cat` prints only each entry's message, with no timestamp or process ID. Without it, every line is unique (no two have the same timestamp), and every count comes out as 1.

    If your app writes log files:

    ``` bash title="✅ Safe: Find Most Common Errors (nginx error log)" linenums="1"
    grep "\[error\]" /var/log/nginx/error.log | cut -d ' ' -f 6- | sort | uniq -c | sort -rn | head -10  # (1)!
    ```

    1. `cut -d ' ' -f 6-` keeps everything from the sixth space-separated field onward, which drops the date, time, level, and the two ID numbers at the start of each nginx error line. Other applications need a different field number: count the fields in one line first.

    **What this does:** `sort` puts identical lines next to each other, `uniq -c` counts each run of identical lines, and `sort -rn` puts the most frequent first. Start investigating from the top.

=== ":material-calendar-search: When Did This Start?"

    **Goal:** find the first occurrence of an error, to start a timeline.

    ``` bash title="✅ Safe: Find First Occurrence" linenums="1"
    grep -m 1 "connection refused" /var/log/nginx/error.log  # (1)!
    ```

    1. `-m 1` stops after the first **m**atch, so even on a log with hundreds of occurrences it returns at once with the earliest one in this file.

    Logs are usually *rotated*: renamed to `error.log.1`, then compressed to `error.log.2.gz` and so on, so they don't grow forever. If the first match is near the top of the current file, the problem may have started earlier, in a rotated file; `zgrep` searches the compressed ones. Once you have a timestamp, compare it with deployments, configuration changes, or traffic spikes.

=== ":material-eye: Is It Still Happening?"

    **Goal:** watch live to see whether errors are still occurring right now.

    If your app is a systemd service, follow the journal directly:

    ``` bash title="✅ Safe: Watch Service Logs Live" linenums="1"
    journalctl -u myapp -f
    ```

    For log files, filter the live stream with `grep`:

    ``` bash title="✅ Safe: Watch for 500 Errors in Real-Time" linenums="1"
    tail -f /var/log/nginx/access.log | grep '" 500 '
    ```

    If you add another command after `grep` (to save the matches with `tee`, for example), add `--line-buffered` to `grep`. When its output goes into another pipe rather than to your screen, `grep` collects matches in a buffer, and they can take minutes to appear.

    Trigger the problem and watch. If no new lines appear at all, you may be watching the wrong log.

---

## Accessing Protected Logs

Some logs belong to root or a restricted group, and reading them directly returns "Permission denied". If your account has `sudo`, it reads them as root:

=== "RHEL / Fedora"

    ``` bash title="✅ Safe (Read-Only, with sudo): View Protected Logs" linenums="1"
    sudo tail -n 100 /var/log/secure
    sudo journalctl -u sshd
    ```

=== "Debian / Ubuntu"

    ``` bash title="✅ Safe (Read-Only, with sudo): View Protected Logs" linenums="1"
    sudo tail -n 100 /var/log/auth.log
    sudo journalctl -u ssh
    ```

Without `sudo`, group membership is the usual route. The `systemd-journal` group reads the whole journal on every distribution. On Debian and Ubuntu, the `adm` group also reads most files in `/var/log`; on the RHEL family, those files stay root-only. Check your groups with `id`, and ask your team for the narrowest one that covers what you need. [Understanding Your Permissions](permissions.md) explains how groups and file access fit together.

---

## Quick Reference

The commands you'll use most, then where each kind of log lives.

### Most Used Commands

Most investigations need only these six:

``` bash title="✅ Safe: Log Reading Cheat Sheet" linenums="1"
journalctl -u myapp -n 100   # (1)!

journalctl -u myapp -f   # (2)!

journalctl -p err --since "1 hour ago"   # (3)!

tail -n 100 /var/log/nginx/error.log   # (4)!
tail -f /var/log/nginx/access.log    # (5)!

grep -i "error" /var/log/nginx/error.log   # (6)!
```

1. A service's recent journal entries: the place to start.
2. Follow a service's journal live.
3. Recent errors from any service.
4. An application's own log file: recent entries.
5. Follow a log file live.
6. Search a log file.

### Log Locations Cheat Sheet

Where to look, by what you're looking for:

| What You're Looking For | Where to Look |
|------------------------|---------------|
| General system events | `journalctl` |
| Authentication/logins | `journalctl -u sshd` and `/var/log/secure` (RHEL family); `journalctl -u ssh` and `/var/log/auth.log` (Debian/Ubuntu) |
| Web server | `journalctl -u nginx` for starts and stops; `/var/log/nginx/` for requests and errors |
| Kernel messages | `journalctl -k` |
| Application | Ask your team! |

---

## Practice Problems

All three problems use read-only commands, so they're safe on a production server.

??? question "Problem 1: Find Recent Authentication Failures"
    You've been told that someone may be trying to guess SSH passwords (a brute-force attack). Find recent failed login attempts.

    **Hint:** `sshd` logs to the journal on every distribution. The unit is `sshd` on the RHEL family and `ssh` on Debian and Ubuntu; the matching log files are `/var/log/secure` and `/var/log/auth.log`.

    ??? tip "Answer"
        Start with the journal:

        ``` bash title="✅ Safe: Find Recent SSH Failures (journalctl)" linenums="1"
        journalctl -u sshd --since "1 hour ago" | grep "Failed"   # (1)!
        ```

        1. On Debian and Ubuntu, use `-u ssh`.

        Or the log file, where `rsyslog` writes one:

        ``` bash title="✅ Safe: Find Recent SSH Failures (log file)" linenums="1"
        sudo tail -n 200 /var/log/secure | grep "Failed"   # (1)!
        ```

        1. On Debian and Ubuntu, the file is `/var/log/auth.log`. Both need `sudo` or the right group.

        You'll see lines like:

        ``` text title="A Failed Login"
        Jan 15 14:23:11 prod-web-01 sshd[1234]: Failed password for invalid user admin from 192.168.1.100 port 54321 ssh2
        ```

        Many failures from one IP address are the sign of a brute-force attempt. Report it to your security team rather than acting on it yourself.

??? question "Problem 2: Find the Most Frequent Errors Today"
    The app has been logging errors all day. Use `journalctl` to get today's errors for the `myapp` service, then find which error message appears most often.

    **Hint:** combine `journalctl`, `sort`, `uniq -c` and `sort -rn`, and think about what makes two log lines different.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Most Common Errors Today" linenums="1"
        journalctl -u myapp --since today -p err -o cat | sort | uniq -c | sort -rn | head -10
        ```

        `-o cat` drops the timestamp and process ID, so identical messages really are identical lines. `sort` groups them, `uniq -c` counts each group, and `sort -rn` orders by count, highest first. The most common error appears first: start there.

??? question "Problem 3: Investigate a Time Window"
    Your team lead says the app started throwing errors around 2:30pm. Use `journalctl` to show all system logs from 2:25pm to 2:40pm today.

    **Hint:** use `--since` and `--until` with time strings.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Investigate Time Window" linenums="1"
        journalctl --since "14:25" --until "14:40"
        ```

        **Alternative:** search a log file directly, here nginx's error log:

        ``` bash title="✅ Safe: Search a Time Window in a Log File" linenums="1"
        grep -E "2024/01/15 14:(2[5-9]|3[0-9]|40)" /var/log/nginx/error.log | less
        ```

        `-E` allows `|` to mean "or", so the pattern matches 14:25 to 14:40.

---

## Quick Recap

**Start with the basics:**

1. `journalctl -u servicename -f`: follow a service's logs in real time
2. `journalctl -p err --since "1 hour ago"`: find recent errors across all services
3. `tail -f` and `grep` on an application's own log files

**Add context:**

- `-B` and `-A` with `grep` for surrounding lines
- `--since` and `--until` with `journalctl` for time windows
- `-u`, `-p` and a time window together to narrow `journalctl` in one command

**Watch for the family differences:**

- SSH is `sshd` on the RHEL family and `ssh` on Debian and Ubuntu
- The system log files are `messages` and `secure`, or `syslog` and `auth.log`, and may not exist at all; the journal always does

**Think like a detective:**

- When did it start?
- How often is it happening?
- What's the pattern?

## What's Next?

Logs show what a server did; [Finding Documentation](finding_docs.md) covers how it's meant to work, from `man` pages, README files, Git history, and what the system reports about itself.

---

## Further Reading

### Command References

- `man journalctl` — the full reference, including the `-o` output formats (`-o cat`, `-o json`) and every filter
- `man tail` — every option; `-F` follows a log by name, so it picks up the new file after rotation, where `-f` keeps reading the old, renamed one
- `man grep` — every option; `-C` for context lines, `-E` for extended patterns
- `man systemd-journald` — how the journal is stored, and who may read it

### Deep Dives

- [Brendan Gregg - Linux Performance](https://www.brendangregg.com/linuxperf.html) — when logs point to a performance problem, the next place to look

### Official Documentation

- [systemd journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html) — the reference from the systemd project
- [Red Hat: Viewing and Managing Log Files](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_basic_system_settings/assembly_viewing-and-managing-log-files_configuring-basic-system-settings) — RHEL's guide to `rsyslog` and the journal

### Related Articles

- [Orientation](orientation.md) — `hostname` and system identification, for when you're not sure which server's logs you're reading
- [Safe Exploration](safe_exploration.md) — finding where application logs are stored on an unfamiliar server
