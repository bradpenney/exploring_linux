---
date: "2026-02-03 21:52"
title: "Pipes and Redirection in Linux: Building Command Pipelines"
description: "Connect Linux commands with pipes, send output and errors to files with redirection, and use the three standard streams, here documents and the core pipeline tools."
---

# Pipes and Redirection

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Text & Pipelines](pipes_and_redirection.md){: .pathway-pill } [Debugging With Nothing But a Terminal](https://bradpenney.io/pathways/nothing-but-a-terminal){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-pipe: __Text & Pipelines__ — step 1 of 2

        ---

        ← *(first step)* · **you are here** · [grep](grep.md) →

        [Start the deep dive →](pipes_and_redirection.md)

    -   :material-console: __Debugging With Nothing But a Terminal__ — step 3 of 20

        ---

        ← [Terminal Diagnostics](https://tools.bradpenney.io/essentials/terminal_diagnostics/) · **you are here** · [`grep`](https://linux.bradpenney.io/essentials/grep/) →

        [Start the pathway →](https://bradpenney.io/pathways/nothing-but-a-terminal)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article assumes you're comfortable with basic commands and [command chaining](command_line_fundamentals.md#command-chaining) (`&&`, `||`). Pipes are a different kind of connection: chaining decides *whether* the next command runs, while a pipe feeds one command's *output* into the next one's *input*.

The most useful Linux one-liners are rarely one clever command. They're several simple ones connected: `grep ' 500 ' access.log | awk '{print $1}' | sort | uniq -c | sort -nr | head -10` lists the ten addresses causing the most server errors, and each stage does one small job.

That's the Unix design at work: small programs that each read text and write text, joined by the shell. This article starts with the three streams every process has, then covers redirecting them to and from files, connecting commands with pipes, and the handful of tools that do most of the work inside a pipeline.

---

## Where You Might Have Seen This

PowerShell pipelines (`Get-Process | Where-Object CPU -gt 10 | Sort-Object CPU -Descending`) have the same shape, with one big difference: PowerShell passes objects with named properties, and Linux passes plain text. Any Linux tool can read any other's output, but you pick fields out of the text yourself, by column position or pattern, instead of asking for a property by name.

The redirection operators `>`, `>>` and `2>` work much the same in Windows `cmd.exe` and PowerShell as in Bash, so most of the syntax below will already look familiar.

---

## Standard Streams: The Foundation

Every Linux process starts with three numbered streams, called *file descriptors*, already open:

<figure markdown>
![A command with its three standard streams. stdin, file descriptor 0, reads from the keyboard or a pipe and can be redirected with < input.txt. stdout, 1, goes to the screen or a pipe and can be redirected with > out.txt. stderr, 2, goes to the screen even when stdout is piped, and can be redirected with 2> err.log. All three at once: command < input.txt > out.txt 2> err.log.](../images/pipes_and_redirection/three_streams.svg){ width="900" }
<figcaption>Three numbered streams; redirection re-points any of them.</figcaption>
</figure>

| Stream | Number | Default | What Goes Here |
|--------|--------|---------|----------------|
| **stdin** | 0 | Keyboard | Input to commands |
| **stdout** | 1 | Terminal | Normal output |
| **stderr** | 2 | Terminal | Error messages |

In a terminal, standard output (stdout) and standard error (stderr) both appear on screen, mixed together. They're still separate streams, though, and redirection and pipes can send each one somewhere different. Keeping errors on their own stream is what lets a pipeline process the results while the errors still reach you.

---

## Redirection: To and From Files

Redirection changes where a stream goes: from the terminal to a file, or from a file to a command's input. The shell sets it up before the command starts, so the command itself never knows. Each card covers one operator:

<div class="grid cards" markdown>

-   :material-arrow-right: **Output Redirection (>)**

    ---

    **Why it matters:** it captures a command's output in a file, to keep, compare later, or send to someone.

    ``` bash title="Redirect stdout to a File"
    ls -lh /var/log/ > filelist.txt   # (1)!
    df -h > disk-report.txt
    ```

    1. Create or overwrite the file.

    !!! warning "`>` overwrites without warning"
        `>` empties an existing file before the command even starts, with no confirmation. If `report.txt` existed, its contents are gone.

        Bash can refuse to overwrite existing files in interactive sessions:

        ``` bash title="Prevent Overwrite with noclobber"
        set -o noclobber    # (1)!
        ls > existing.txt   # (2)!
        ls >| existing.txt  # (3)!
        ```

        1. Turn it on; add the line to `~/.bashrc` to keep it.
        2. Now fails with "cannot overwrite existing file".
        3. `>|` overwrites anyway, deliberately.

-   :material-arrow-right-box: **Append Redirection (>>)**

    ---

    **Why it matters:** it adds to the end of a file instead of replacing it, for logs and anything that accumulates.

    ``` bash title="Append to a File"
    echo "Deployment started at $(date)" >> deploy.log
    df -h >> disk-history.txt   # (1)!

    { echo "=== $(date) ==="; uptime; free -h; df -h; } >> report.txt   # (2)!
    ```

    1. Build a history over time.
    2. Group several commands with `{ …; }` and append all their output with a single redirect. The spaces inside the braces and the final `;` are required.

-   :material-arrow-left: **Input Redirection (<)**

    ---

    **Why it matters:** it feeds a file to a command's standard input. Most tools also accept a file name, but a few read only from standard input, and `<` is how you give them a file.

    ``` bash title="Redirect File to stdin"
    tr 'a-z' 'A-Z' < names.txt     # (1)!
    wc -l < access.log             # (2)!
    wc -l access.log               # (3)!
    ```

    1. `tr` translates characters and takes no file arguments: it reads only standard input.
    2. Prints just the count, because `wc` never sees a file name.
    3. Prints the count followed by the file name, which is harder to use in a script.

-   :material-alert: **stderr Redirection (2>)**

    ---

    **Why it matters:** `>` redirects only standard output, so errors still print to the terminal. `2>` redirects stream 2, the errors.

    ``` bash title="Redirect stderr"
    find / -name "hosts" 2>/dev/null      # (1)!
    find / -name "hosts" 2>errors.txt     # (2)!
    command > output.txt 2> errors.txt    # (3)!
    command > all.txt 2>&1                # (4)!
    command &> all.txt                    # (5)!
    ```

    1. Discard errors, keep results. `/dev/null` accepts anything written to it and throws it away.
    2. Save errors to a file.
    3. Results and errors to separate files.
    4. Both to one file. `2>&1` points stream 2 at wherever stream 1 points *at that moment*, so order matters: `> all.txt 2>&1` sends both to the file, but `2>&1 > all.txt` points errors at the terminal first and only then moves standard output to the file.
    5. Bash's shorthand for the same thing.

</div>

### Combining Redirections

Real scripts rarely use just one redirect operator; output, errors and a live view on screen usually need handling in the same command:

``` bash title="Multiple Redirections in Practice"
find /var/log -name "*.log" | tee found-logs.txt     # (1)!
./long-running-script.sh > results.txt 2> errors.log  # (2)!
./deployment.sh > deploy.log 2>&1                     # (3)!
./deployment.sh 2>&1 | tee deploy.log                 # (4)!
```

1. Save the output to a file **and** show it on screen: `tee` copies its input to the file and to its own output.
2. Run a long job and keep results and errors apart. Discarding a long job's errors with `2>/dev/null` throws away the one thing you'll want if it fails.
3. Both streams into one file, in the order they happened.
4. The same, while also watching it live.

### Here Documents and Here Strings

Scripts sometimes need to write a whole file, such as a small configuration file or a systemd unit, without shipping a separate template. A chain of `echo "..." >> file` lines works but is painful to write and edit. A **here document** puts the file's text inline in the script:

``` bash title="Here Documents"
cat << 'EOF' > ~/myapp.conf
[server]
listen = 127.0.0.1:8080
workers = 4
EOF

sudo tee /etc/nginx/conf.d/myapp.conf > /dev/null << 'EOF'
server {
    listen 80;
    server_name myapp.example.com;
    root /var/www/myapp;
}
EOF
```

Everything between `<< 'EOF'` and the matching `EOF`, alone on its line, becomes the command's standard input. The first example writes a file you own with `cat`. The second writes a root-owned file through `sudo tee`, because `sudo cat << 'EOF' > file` fails: the shell sets up the `>` redirect as *you*, before `sudo` ever runs. `> /dev/null` stops `tee` from echoing the whole file back to the screen.

Quoting the marker (`'EOF'`) matters. Without the quotes, the shell expands `$variables`, `$(commands)` and backslashes inside the text before writing it, which silently changes any file that contains a `$`, such as nginx configuration (`$host`, `$remote_addr`). Use the unquoted form only when you *want* variables filled in.

For a single line, a **here string** (`<<<`) passes a string to a command's standard input:

``` bash title="Here String (<<<)"
grep -c "error" <<< "$output"               # (1)!
printf '%s' "$TOKEN" | base64               # (2)!
```

1. Search a variable's contents without writing it to a file.
2. Not `base64 <<< "$TOKEN"`: a here string always adds a newline at the end, so that form encodes the token *plus* a newline, a classic cause of credentials that look right and don't work. `printf '%s'` writes the value exactly.

---

## Pipes: Command to Command

A **pipe** (`|`) connects the standard output of the command on its left to the standard input of the command on its right. Both commands run at the same time, and data flows through as it's produced, with no temporary file in between:

``` bash title="Your First Pipeline"
ls -lh /var/log/ | less   # (1)!
```

1. `ls` produces the directory listing, the pipe (`|`) sends it to `less`, and `less` lets you scroll through it.

### Building Pipelines

Pipelines can have as many stages as you need. The example below works on a copy of an nginx access log in the current directory; the live one, `/var/log/nginx/access.log`, usually needs `sudo` to read. Each line adds one stage:

``` bash title="Growing a Pipeline"
head -3 access.log                                                          # (1)!
grep ' 500 ' access.log                                                     # (2)!
grep ' 500 ' access.log | awk '{print $1}'                                  # (3)!
grep ' 500 ' access.log | awk '{print $1}' | sort                           # (4)!
grep ' 500 ' access.log | awk '{print $1}' | sort | uniq -c                 # (5)!
grep ' 500 ' access.log | awk '{print $1}' | sort | uniq -c | sort -nr      # (6)!
grep ' 500 ' access.log | awk '{print $1}' | sort | uniq -c | sort -nr | head -10   # (7)!
```

1. Look at a few lines first, to see the format.
2. Keep only lines containing ` 500 `, the status code for a server error. `grep` reads the file itself; `cat access.log | grep` would add a process for nothing.
3. Keep just the first field, the client's IP address.
4. Sort them, so identical addresses sit next to each other.
5. Collapse each run of identical lines into one, with a count.
6. Sort by that count, largest first (`-n` numeric, `-r` reversed).
7. Keep the top 10.

![Filtering an access log for 500 errors, then extracting, sorting, and counting the offending IP addresses](../images/terminal/pipeline_500s.gif)

That's how investigation pipelines get built: one stage at a time, checking the output before adding the next.

One refinement: `grep ' 500 '` matches ` 500 ` *anywhere* on the line, including a response that happened to be 500 bytes long. In nginx's default log format the status code is the ninth space-separated field, so `awk '$9 == 500 {print $1}' access.log` does the filtering and the extraction in one exact step.

### The Essential Pipeline Tools

These commands are built to work in pipelines. Several look interchangeable at first, so the table matches each job to its tool before the tabs cover each one:

| You need to... | Reach for |
|:----------------|:----------|
| Keep only lines matching a pattern | `grep` |
| Discard lines matching a pattern | `grep -v` |
| Put lines in order | `sort` |
| Collapse duplicates, or count them | <code>sort &#124; uniq -c</code> |
| Pull out a column, simple fixed delimiter, no logic | `cut` |
| Pull out or transform a column with any real logic | `awk` |
| Find-and-replace text in a stream | `sed` |
| Count lines, words, or bytes | `wc` |
| Save to a file *and* keep piping | `tee` |
| See only the first or last N lines | `head` / `tail` |

=== ":material-filter: grep — Filter Lines"

    Keep only the lines that match a pattern. [grep](grep.md) covers it in depth.

    ``` bash title="grep in Pipelines"
    journalctl -b | grep "Failed"          # (1)!
    grep -v "nologin" /etc/passwd          # (2)!
    ```

    1. Lines containing `Failed` in the journal since the last boot.
    2. `-v` inverts the match: accounts that *can* log in. `grep` reads a file directly, so there's no need for `cat` in front of it.

    `ps aux | grep nginx` is a common way to find processes, but it also lists the `grep` command itself, because its own command line contains "nginx". `pgrep -a nginx` asks the right question directly.

=== ":material-sort: sort — Sort Lines"

    Sort lines alphabetically or numerically.

    ``` bash title="sort in Pipelines"
    sort names.txt                    # (1)!
    du -sh /var/* | sort -hr          # (2)!
    sort -n numbers.txt               # (3)!
    sort -u file.txt                  # (4)!
    ```

    1. Alphabetical.
    2. Human-readable sizes, largest first.
    3. Numeric sort.
    4. Sort and remove duplicates.

=== ":material-counter: uniq — Remove Duplicates / Count"

    Collapse runs of *adjacent* identical lines, or count them. Because it only compares neighbors, it almost always follows `sort`.

    ``` bash title="uniq in Pipelines"
    sort file.txt | uniq               # (1)!
    sort file.txt | uniq -c            # (2)!
    sort file.txt | uniq -d            # (3)!
    ```

    1. Each distinct line once.
    2. Each distinct line with its count.
    3. Only lines that appear more than once.

    `uniq` compares whole lines, so lines that differ only by a timestamp all count as different. Cut the varying part away first (with `awk` or `cut`) before counting.

=== ":material-calculator: wc — Count"

    Count lines, words, or characters.

    ``` bash title="wc in Pipelines"
    ls /etc | wc -l                      # (1)!
    grep -c ' 404 ' access.log           # (2)!
    wc -c < file.txt                     # (3)!
    ```

    1. How many entries in `/etc`?
    2. How many lines contain a 404? `grep -c` counts its own matches, so it needs no `wc`.
    3. How many bytes?

The four tools above filter, sort, deduplicate and count. Five more reshape, rewrite or copy a stream instead of narrowing it:

=== ":material-table: awk — Extract Fields"

    Pick out columns from text and, if needed, filter, calculate or reformat as it goes. By default `awk` splits each line on runs of spaces and tabs, which suits command output aligned in columns. Choose it over `cut` as soon as you need more than selecting columns.

    ``` bash title="awk in Pipelines"
    ps aux | awk '{print $1, $2}'                # (1)!
    df -h | awk '$5+0 > 80 {print $6, $5}'       # (2)!
    awk -F: '{print $1, $3}' /etc/passwd         # (3)!
    ```

    1. The user and process ID columns.
    2. Filesystems more than 80% full: `$5+0` turns `83%` into the number 83.
    3. Username and UID; `-F:` splits on colons instead of spaces.

=== ":material-find-replace: sed — Find and Replace"

    Rewrite text as it streams past: substitute, delete, or print particular lines.

    ``` bash title="sed in Pipelines"
    sed 's/8080/9090/' app.conf           # (1)!
    journalctl -b | sed -n '10,20p'       # (2)!
    sed '/^#/d' app.conf                  # (3)!
    ```

    1. Print `app.conf` with the first `8080` on each line replaced by `9090` (add `g` at the end, `s/8080/9090/g`, to replace every one). The file itself is untouched: `sed` writes to standard output.
    2. Print only lines 10 through 20: `-n` turns off the default printing, and `p` prints the addressed lines.
    3. Print the file without its comment lines.

    `sed -i` edits the file in place instead, with no undo. Preview the command without `-i` first, and use `-i.bak` to keep a copy of the original.

=== ":material-scissors-cutting: cut — Extract Columns"

    Pick out fields by a single delimiter character, or characters by position. Simpler than `awk` when the delimiter is consistent and you only need selection. Unlike `awk`, it treats every delimiter as a separate field boundary, so it suits files like `/etc/passwd` and not output padded with runs of spaces.

    ``` bash title="cut in Pipelines"
    cut -d: -f1 /etc/passwd           # (1)!
    cut -d: -f1,3 /etc/passwd         # (2)!
    ls -l | cut -c1-10                # (3)!
    ```

    1. The first field: usernames.
    2. Username and UID.
    3. The first 10 characters of each line: the permission string.

=== ":material-magnify: tee — Split Output"

    Write the stream to a file *and* pass it on down the pipeline, to save an intermediate result.

    ``` bash title="tee in Pipelines"
    find /var/log -name "*.log" | tee found-logs.txt | wc -l   # (1)!
    command | tee output.txt | grep "ERROR"                    # (2)!
    ```

    1. Saves the file list and prints the count.
    2. Saves everything to `output.txt` and passes it on, where `grep` keeps only the errors.

=== ":material-arrow-up-down: head / tail — Limit Output"

    Keep only the first or last N lines; common at the end of a pipeline.

    ``` bash title="head and tail in Pipelines"
    ps aux --sort=-%cpu | head -6        # (1)!
    ls -lt /var/log/ | head -10          # (2)!
    tail -n 100 access.log               # (3)!
    ```

    1. The header line plus the 5 processes using the most CPU.
    2. The header plus the 9 most recently modified entries.
    3. The last 100 lines.

!!! tip "awk and sed are languages of their own"
    The `awk` and `sed` examples above are one-liners. Both are complete languages: `awk` has variables, functions and control flow, organized as pattern-and-action rules, and `sed` has its own addressing, branching and a second buffer for multi-line edits. Each has a book of its own, *sed & awk* (Dougherty and Robbins) and *The AWK Programming Language* (Aho, Kernighan and Weinberger), and both are worth learning properly once a one-liner stops being enough.

### stderr in Pipelines

**Pipes carry only standard output.** Standard error bypasses the pipe and still goes to the terminal:

``` bash title="Stderr Bypasses Pipes"
find / -name "*.conf" | wc -l   # (1)!
```

1. Errors print to the screen; only successful results go to `wc`.

To send errors through the pipe too, or to discard them, redirect stream 2 before the pipe:

``` bash title="Including stderr in Pipelines"
find / -name "*.conf" 2>&1 | wc -l          # (1)!
find / -name "*.conf" 2>/dev/null | wc -l   # (2)!
```

1. Count everything, error lines included. Bash also accepts `|&` as shorthand for `2>&1 |`.
2. Discard the errors and count only the results.

---

## Real-World Pipeline Patterns

Each tool above does one small thing. Chained together during an incident, they answer specific questions quickly; these tabs cover four common ones:

=== "Log Analysis"

    Which clients cause the most "not found" responses, and how errors spread over the day:

    ``` bash title="Log Analysis Pipeline"
    sudo awk '$9 == 404 {print $1}' /var/log/nginx/access.log \
      | sort | uniq -c \
      | sort -nr \
      | head -10                              # (1)!

    journalctl -p err --since "24 hours ago" -o short-iso \
      | cut -c1-13 \
      | sort | uniq -c                        # (2)!
    ```

    1. The 10 addresses with the most 404 responses.
    2. Error-level journal entries per hour over the last day. `-p err` selects by priority instead of searching for the word "error", `-o short-iso` starts each line with a timestamp like `2026-12-18T15`, and `cut -c1-13` keeps only the date and hour, so `uniq -c` counts per hour instead of per second.

=== "Process Investigation"

    Find what's using resources:

    ``` bash title="Process Investigation Pipeline"
    ps aux --sort=-%mem | head -6         # (1)!

    ps -u nginx -o pid,rss,etime,args     # (2)!

    sudo ss -tlnp | grep ':8080 '         # (3)!

    ss -s | grep "TCP:"                   # (4)!
    ```

    1. The header plus the 5 processes using the most memory.
    2. Every process running as `nginx` (`www-data` on Debian and Ubuntu), with its memory in KiB, its running time and its full command line.
    3. What's listening on port 8080. `-p` shows the owning process, which needs `sudo` for other users' processes.
    4. A one-line count of TCP connections by state.

=== "Disk Space Investigation"

    Find what's using the disk:

    ``` bash title="Disk Analysis Pipeline"
    sudo du -xsh /var/* | sort -hr | head -10                                  # (1)!

    sudo find / -xdev -type f -size +100M -exec du -h {} + | sort -hr | head   # (2)!

    sudo find /var/log -type f -mtime -1 -exec du -h {} + | sort -hr           # (3)!
    ```

    1. The largest directories in `/var`.
    2. The largest files on the root filesystem.
    3. Log files written to in the last day, largest first.

    [Finding Files](finding_files.md#filtering-by-size) explains `-xdev`, the size rounding rule, and why `-exec du -h {} +` beats piping into `xargs ls`.

=== "Config File Work"

    Read configuration files without the comments:

    ``` bash title="Config Processing Pipeline"
    grep -Ev '^\s*(#|$)' /etc/ssh/sshd_config            # (1)!

    grep -Ev '^\s*(#|$)' /etc/ssh/sshd_config \
      | awk '{print $1}' \
      | sort -u                                          # (2)!

    sudo sshd -T | grep -i permitrootlogin               # (3)!
    ```

    1. Only the active lines: `-v` drops lines that are comments (`#`, possibly indented) or blank.
    2. The distinct setting names in use.
    3. What the running configuration *actually* says. Current `sshd_config` files pull in extra files from `/etc/ssh/sshd_config.d/`, so reading one file can miss the setting that wins; `sshd -T` prints the final, combined configuration.

---

## Quick Reference

### Redirection Operators

| Operator | What It Does | Example |
|----------|-------------|---------|
| `>` | Redirect stdout to file (overwrite) | `ls > files.txt` |
| `>>` | Redirect stdout to file (append) | `echo "line" >> log.txt` |
| `<` | Redirect file to stdin | `sort < names.txt` |
| `2>` | Redirect stderr to file | `find / 2>/dev/null` |
| `2>&1` | Redirect stderr to wherever stdout points | `command > all.txt 2>&1` |
| `<< 'EOF'` | Here document (quoted: no expansion) | `cat << 'EOF' > file` |
| `<<<` | Here string (adds a newline) | `grep -c x <<< "$var"` |
| `&>` | Redirect both stdout and stderr | `command &> all.txt` |
| <code>&#124;</code> | Pipe stdout to next command | <code>ls &#124; grep ".conf"</code> |
| <code>&#124; tee</code> | Write to file and pass through | <code>cmd &#124; tee file.txt &#124; wc -l</code> |

### Pipeline Toolkit

| Command | What It Does in Pipelines |
|---------|--------------------------|
| `grep pattern` | Keep only lines matching pattern |
| `grep -v pattern` | Remove lines matching pattern |
| `sort` | Sort lines alphabetically |
| `sort -n` | Sort numerically |
| `sort -hr` | Sort human-readable sizes, largest first |
| `uniq` | Collapse adjacent duplicates (sort first) |
| `uniq -c` | Count occurrences |
| `wc -l` | Count lines |
| `head -N` | Keep first N lines |
| `tail -N` | Keep last N lines |
| `awk '{print $N}'` | Extract Nth field |
| `sed 's/x/y/'` | Find and replace text |
| `cut -d: -f1` | Extract field by delimiter |
| `tee file.txt` | Write to file and pass through |

---

## Practice Exercises

??? question "Exercise 1: Build a Log Analysis Pipeline"
    Using the SSH server's journal (`journalctl -u sshd` on the RHEL family, `-u ssh` on Debian and Ubuntu), build a pipeline that:

    1. Shows only lines containing "Failed password"
    2. Extracts the source IP address (the IP after "from" in the line)
    3. Counts how many failed attempts per IP
    4. Sorts by count, highest first
    5. Shows the top 5 offenders

    ??? tip "Solution"
        ``` bash title="Log Analysis Pipeline"
        sudo journalctl -u sshd -o cat \
          | grep "Failed password" \
          | awk '{print $(NF-3)}' \
          | sort \
          | uniq -c \
          | sort -nr \
          | head -5
        ```

        `-o cat` prints only the messages, without timestamps. A failed attempt reads `Failed password for root from 198.51.100.4 port 22 ssh2` (or `for invalid user admin from …`), so counting back from the end of the line, the address is always fourth from last: `$NF` is the last field, and `$(NF-3)` is three before it. Counting from the end works where counting from the start can't, because the number of words before "from" varies.

??? question "Exercise 2: Redirect and Tee"
    Run a disk space analysis (`sudo du -sh /var/*`) that:

    1. Saves the complete output to `~/disk-report.txt`
    2. At the same time, shows only the entries of 1 GB or more on the terminal

    ??? tip "Solution"
        ``` bash title="tee with Filtering"
        sudo du -sh /var/* | tee ~/disk-report.txt | grep -E '^[0-9.]+G'
        ```

        `tee` saves everything to the file and passes the same lines on to `grep`, which keeps those whose size ends in `G`. The pattern needs the `.` in `[0-9.]`, because `du -h` writes sizes such as `1.2G`, and `+` (one or more) rather than `*`: `^[0-9]*G` would also match a line that starts with a `G` and no digits at all.

        `du` can also do the filtering itself: `sudo du -sh -t 1G /var/*` shows only entries of at least 1 GB.

??? question "Exercise 3: Separate stdout and stderr"
    Run `find / -name "sshd_config"` and:

    1. Save only the successful results (stdout) to `~/found.txt`
    2. Discard all "Permission denied" errors (stderr)
    3. Print the count of found files to the terminal

    ??? tip "Solution"
        ``` bash title="Separate Streams"
        find / -name "sshd_config" 2>/dev/null > ~/found.txt
        wc -l < ~/found.txt

        find / -name "sshd_config" 2>/dev/null | tee ~/found.txt | wc -l   # (1)!
        ```

        1. Or in one pipeline: `tee` saves the results while `wc -l` counts them.

---

## Quick Recap

- **Three streams:** stdin (0), stdout (1), stderr (2) — redirect each independently
- **`>`** overwrites; **`>>`** appends — the most common mistake is using `>` when you meant `>>`
- **`2>/dev/null`** — silence errors; ubiquitous in `find` and other commands that hit permission-denied directories
- **`2>&1`** — merge stderr into stdout; essential when capturing all output to a file
- **`|`** pipes only stdout — to include stderr, add `2>&1` before the pipe
- **Here documents** — quote the marker (`<< 'EOF'`) unless you want variables expanded; `sudo tee file > /dev/null` to write as root
- **Build pipelines incrementally** — add one stage at a time, verify output, then extend
- **Core toolkit:** `grep`, `sort`, `uniq -c`, `wc -l`, `head`, `tail`, `awk`, `sed`, `cut`, `tee`; most of them read files directly, so `cat file |` is rarely needed

## What's Next?

[grep](grep.md) is next: the filter used in most pipelines, with regular expressions, context around matches, and recursive search.

---

## Further Reading

### Command References

- `man bash` — the "Redirection" section covers every redirect operator
- `man tee` — the tee command in detail
- `man awk` — the full awk reference (also `man gawk` for GNU awk)
- `man sort` — sort options including locale-aware and stable sorting
- `man uniq` — uniq options

### Deep Dives

- [The Art of Command Line: Processing Files and Data](https://github.com/jlevy/the-art-of-command-line#processing-files-and-data) — practical pipeline patterns
- [Bash Hackers Wiki: Illustrated Redirection Tutorial](https://bash-hackers.gabe565.com/howto/redirection_tutorial/) — how each redirection changes the file descriptor table, step by step (community-hosted archive of the original wiki)
- [Unix Philosophy](https://en.wikipedia.org/wiki/Unix_philosophy) — why pipes exist and why they work

### Official Documentation

- [GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/) — sort, uniq, wc, tee, head, tail
- [GNU Bash Manual: Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections) — complete redirect reference, including here documents and here strings

