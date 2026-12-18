---
date: "2026-02-03 21:52"
title: "grep: Linux Text Search and Pattern Matching"
description: "Search text with grep: the flags that matter, basic and extended regular expressions, fixed strings, context, recursive search, and grep patterns for logs and config files."
---

# grep

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Text & Pipelines](pipes_and_redirection.md){: .pathway-pill } [Debugging With Nothing But a Terminal](https://bradpenney.io/pathways/nothing-but-a-terminal){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-pipe: __Text & Pipelines__ — step 2 of 2

        ---

        ← [Pipes and Redirection](pipes_and_redirection.md) · **you are here** · *(last step)* →

        [Start the deep dive →](pipes_and_redirection.md)

    -   :material-console: __Debugging With Nothing But a Terminal__ — step 4 of 20

        ---

        ← [Pipes and Redirection](https://linux.bradpenney.io/essentials/pipes_and_redirection/) · **you are here** · [Regular Expressions for SREs](https://tools.bradpenney.io/essentials/regex_for_sres/) →

        [Start the pathway →](https://bradpenney.io/pathways/nothing-but-a-terminal)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Most incident investigations reach the same question early: *what does the log say?* On Linux, answering it usually involves `grep`, whether the text is one file, a directory of configuration, or the live output of `journalctl`.

Using `grep` well depends less on its flags than on its patterns: describing what you're looking for precisely enough that it matches those lines and no others. This article covers the flags that matter first, then the regular expressions that make up the patterns, then `grep` at work on logs, configuration and command output.

---

## Where You Might Have Seen This

The closest Windows equivalents are `findstr` in `cmd.exe` and `Select-String` in PowerShell, and the same operation sits behind find-in-files in an editor, `WHERE … LIKE '%pattern%'` in SQL, and the search bar of a log platform such as Splunk or Elasticsearch: keep the lines that match a pattern.

`grep` differs in where it fits. It reads from a pipe as easily as from a file, and writes plain lines that the next command can use, so it works as a filter in the middle of a pipeline as well as a search tool at the start of one.

Its regular expressions resemble the ones in Python, JavaScript and Go, but aren't identical. `grep -E` uses POSIX extended regular expressions, which have no `\d` for a digit, no lazy quantifiers and no lookahead. GNU `grep -P` accepts Perl-compatible syntax, the family those languages belong to, when you need those features.

---

## The Core Idea

`grep` reads its input a line at a time and prints the lines that match a pattern. Everything else comes from three things around that: the pattern language (regular expressions), flags that control what counts as a match and what gets printed, and pipes that connect it to other commands.

``` bash title="grep Basics"
grep "error" /var/log/syslog          # (1)!
journalctl -b | grep "Failed"         # (2)!
grep -r "api_url" /etc/myapp/         # (3)!
```

1. Search a file. `/var/log/syslog` is the general log on Debian and Ubuntu with `rsyslog` installed; the RHEL family's is `/var/log/messages`, readable only by root.
2. Filter a stream: here, the journal since the last boot.
3. Search every file under a directory.

![Running grep "error" against a syslog file, printing only the two matching lines](../images/terminal/grep_basics.gif)

The second form, filtering a stream, is what lets `grep` work with everything else on this page. It sits in the middle of a pipeline as easily as at the start:

<figure markdown>
![A pipeline in four stages, with sample data. The file access.log holds every line. grep ' 500 ' keeps only the three server errors. awk '{print $1}' keeps just the client IP of each. sort | uniq -c counts them: 2 from 10.0.0.9 and 1 from 10.0.0.7. Each stage hands a smaller, sharper stream to the next. The sample lines are illustrative.](../images/grep/pipeline.svg){ width="900" }
<figcaption>grep is the filter stage: everything after it works on less data.</figcaption>
</figure>

---

## Essential Flags

`grep` has dozens of flags; these cards group the ones that come up daily by what they control:

<div class="grid cards" markdown>

-   :material-magnify: **Matching Control**

    ---

    ``` bash title="What to Match"
    grep -i "error" logfile           # (1)!
    grep -v "debug" logfile           # (2)!
    grep -w "fail" logfile            # (3)!
    grep -F "literal.string" file     # (4)!
    grep -E "pattern1|pattern2" file  # (5)!
    ```

    1. Case-insensitive (`-i`).
    2. Invert — exclude matching lines (`-v`).
    3. Whole word only (`-w`): matches "fail" but not "failure".
    4. Treat the pattern as literal text, not a regular expression (`-F`).
    5. Extended regular expressions (`-E`): here, either pattern.

-   :material-format-list-numbered: **Output Format**

    ---

    ``` bash title="Controlling Output"
    grep -n "error" logfile         # (1)!
    grep -c "error" logfile         # (2)!
    grep -l "error" /var/log/*.log  # (3)!
    grep -L "error" /etc/*.conf     # (4)!
    grep -o "pattern" logfile       # (5)!
    grep -h "error" /var/log/*.log  # (6)!
    ```

    1. Show line numbers (`-n`).
    2. Count of matching lines (`-c`).
    3. Show only filenames (`-l`).
    4. Files that do **not** match (`-L`).
    5. Print only the matched part (`-o`).
    6. Suppress the filename in output (`-h`).

-   :material-text-search: **Context**

    ---

    ``` bash title="Show Surrounding Lines"
    grep -A 3 "error" logfile      # (1)!
    grep -B 3 "error" logfile      # (2)!
    grep -C 3 "error" logfile      # (3)!
    ```

    1. 3 lines **after** the match (`-A`).
    2. 3 lines **before** the match (`-B`).
    3. 3 lines on **both** sides (`-C`, context).

    **Key insight:** in logs, the line that says "error" is often the least informative one. The lines before it usually show what led up to the failure, and `-B` shows them; groups of matches are separated by `--` lines.

-   :material-folder-search: **Recursive Search**

    ---

    ``` bash title="Search Directories"
    grep -r "pattern" /etc/                      # (1)!
    grep -rl "pattern" /etc/                     # (2)!
    grep -ri "pattern" /etc/                     # (3)!
    grep -r "pattern" --include="*.conf" /etc/   # (4)!
    grep -r "pattern" --exclude="*.log" /var/    # (5)!
    ```

    1. Search every file under the directory (`-r`). `-r` skips symbolic links it meets along the way; `-R` follows them.
    2. File names only (`-rl`).
    3. Recursive and case-insensitive (`-ri`).
    4. Only files whose names match `*.conf`.
    5. Skip files whose names match `*.log`.

</div>

---

## Regular Expressions

A regular expression is a pattern in which some characters stand for something other than themselves: `.` for any character, `*` for repetition, and so on. `grep` understands two dialects. By default it uses basic regular expressions (BRE), where `+`, `?`, `|`, `{` and `(` are ordinary characters and need a backslash to become special. With `-E` it uses extended regular expressions (ERE), where they're special as written. GNU `grep` can express the same patterns in both; ERE needs fewer backslashes, so it's the dialect to use by default. (`egrep` was the old name for `grep -E`; current GNU `grep` prints a warning when it's used.)

### Anchors and Wildcards

Anchors tie a pattern to the start (`^`) or end (`$`) of the line; without them, a pattern matches anywhere in it. Single quotes keep the shell from interpreting `$` and other characters before `grep` sees them:

``` bash title="Anchors"
grep '^error' logfile                         # (1)!
grep 'error$' logfile                         # (2)!
grep '^$' logfile                             # (3)!
grep '^#' /etc/nginx/nginx.conf               # (4)!
grep -Ev '^\s*(#|$)' /etc/nginx/nginx.conf    # (5)!
```

1. Lines **starting** with "error".
2. Lines **ending** with "error".
3. Empty lines.
4. Comment lines.
5. Everything except comments and blank lines: `-v` inverts the match, and the pattern matches lines that are only optional whitespace (`\s*`) followed by `#` or by the end of the line.

Wildcards match characters you don't specify:

``` bash title="Wildcards"
grep "err.r" logfile        # (1)!
grep "err.*log" logfile     # (2)!
grep "colou\?r" logfile     # (3)!
grep -E "colou?r" logfile   # (4)!
```

1. `.` matches any single character.
2. `.*` matches any sequence of characters.
3. `\?` makes the previous character optional (BRE) — matches "color" and "colour".
4. ERE equivalent — no backslash needed.

### Character Classes

Square brackets match any *one* of the characters inside them:

``` bash title="Character Classes"
grep "[0-9]" logfile           # (1)!
grep "[a-zA-Z]" logfile        # (2)!
grep "[[:digit:]]" logfile     # (3)!
grep "[[:alpha:]]" logfile     # (4)!
grep "[[:space:]]" logfile     # (5)!
grep "[^0-9]" logfile          # (6)!
```

1. Lines containing any digit.
2. Lines containing any letter (ASCII letters; ranges like `a-z` can behave differently in some locales).
3. POSIX class: any digit.
4. POSIX class: any letter, including accented ones in a suitable locale.
5. POSIX class: whitespace.
6. `^` as the first character inside `[]` means NOT: a line containing at least one character that isn't a digit. It does *not* mean "lines without digits"; for that, invert the match with `grep -v '[0-9]'`.

### Extended Regex: Quantifiers and Alternation

Quantifiers say how many times the item before them repeats, and `|` separates alternatives. With `-E`, they need no backslashes:

``` bash title="Extended Regex (-E)"
grep -E "error|warning|critical" logfile                          # (1)!
grep -E "err+" logfile                                            # (2)!
grep -E "err?" logfile                                            # (3)!
grep -E "err{2}" logfile                                          # (4)!
grep -E "err{2,4}" logfile                                        # (5)!
grep -E "(ERROR|error): (disk|memory)" logfile                    # (6)!
grep -E "^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}" logfile  # (7)!
```

1. Alternation — match any of these patterns.
2. `+` = one or more of the previous character: "err", "errr", and so on.
3. `?` = zero or one of the previous character: "er" or "err". With no anchors, this also matches every line that merely contains "er", such as "user"; quantifiers only help when the rest of the pattern pins the match down.
4. `{n}` = exactly n repetitions.
5. `{n,m}` = between n and m repetitions.
6. Group and alternate.
7. Matches lines starting with an IPv4 address pattern: 1–3 digits then a dot, four times. Not a perfect IP validator, but useful for extracting IP lines from logs.

### Fixed String Mode (-F)

When the text you're searching for contains characters that are special in regular expressions (`.`, `*`, `[`, `(` and so on), `-F` treats the whole pattern as plain text:

``` bash title="Literal String Search"
grep -F '2.5.0.1' versions.txt        # (1)!
grep -F 'user[admin]' config.txt      # (2)!
grep -F 'price: $9.99' catalog.txt    # (3)!
```

1. The literal `2.5.0.1`. Without `-F`, each `.` matches any character, so `grep '2.5.0.1'` also matches `2050001`.
2. Literal brackets, not a character class.
3. Literal `$` and `.`. The single quotes matter as much as `-F`: inside double quotes the *shell* would replace `$9` with the script's ninth argument, usually empty, and `grep` would search for `price: .99`.

`-F` still matches inside longer text: `grep -F '2.5.0.1'` also finds `12.5.0.15`. Add `-w` (whole word) or `-x` (whole line) when the match must stand alone. Use `-F` for version strings, IP addresses, file paths and any other literal text.

---

## grep in the Real World

Most real uses of `grep` fall into three groups: logs, configuration files, and the output of other commands.

### Log Analysis Patterns

Log searches usually combine a pattern with context, counting, or a second filter:

``` bash title="Production Log Investigation"
journalctl --since "1 hour ago" | grep -iE -A 2 'error|fail|critical'                    # (1)!
grep -oE '(ERROR|WARNING|CRITICAL)' /var/log/myapp/app.log | sort | uniq -c | sort -nr  # (2)!
grep "user=jsmith" app.log | grep "FAILED"                                              # (3)!
grep -E '" [45][0-9]{2} ' /var/log/nginx/access.log                                     # (4)!
grep "Restart" app.log | tail -n 1                                                      # (5)!
grep -B 5 -A 10 "OutOfMemoryError" /var/log/myapp/app.log                               # (6)!
```

1. Errors from the last hour, each with the 2 lines after it.
2. Count log lines by level, most frequent first: `-o` prints only the matched word.
3. Lines that match *both* patterns: each `grep` in a chain narrows the result further.
4. 4xx and 5xx responses in an nginx access log. Anchoring on the `"` that ends the request field keeps the pattern from matching a response size such as ` 404 `; for exact field matching, `awk '$9 >= 400'` is better still, as [Pipes and Redirection](pipes_and_redirection.md#building-pipelines) shows.
5. The last occurrence of a pattern.
6. Context around an error, mostly the lines before it.

### Configuration File Analysis

Configuration files are mostly comments, so the first job is usually to see only the active lines:

``` bash title="Working with Config Files"
grep -Ev '^\s*(#|$)' /etc/ssh/sshd_config               # (1)!
grep -w "PermitRootLogin" /etc/ssh/sshd_config          # (2)!
sudo grep -rl "orders-api.internal" /etc/               # (3)!
grep -rE '^\s*listen' /etc/nginx/                       # (4)!
sudo grep -r "ssl_certificate" /etc/nginx/              # (5)!
```

1. The active lines of the file: no comments, no blank lines.
2. Every line mentioning the setting, including commented-out defaults such as `#PermitRootLogin prohibit-password`. The value that actually applies can come from another file entirely, so `sudo sshd -T | grep -i permitrootlogin` is the definitive answer.
3. Which configuration files refer to a hostname.
4. Every active `listen` directive in nginx's configuration, across all its files.
5. A setting across several files. For nginx, `sudo nginx -T` prints the complete configuration it would load, every included file in order, which is the surest way to see what's in effect.

### Process and System Filtering

Many commands print tables meant for people; `grep` cuts them down to the rows you need:

``` bash title="Filtering System Output"
ps aux | grep "[n]ginx"                                  # (1)!
systemctl list-units --type=service | grep running       # (2)!
sudo ss -tlnp | grep ':443 '                             # (3)!
grep -vE '(nologin|false)$' /etc/passwd | cut -d: -f1    # (4)!
```

1. The bracket trick: the pattern `[n]ginx` matches the text "nginx", but `grep`'s own command line contains `[n]ginx`, which doesn't, so `grep` doesn't list itself. `pgrep -a nginx` does the same job with no trick.
2. Running services only. Many commands have a filter of their own that's more precise than `grep`, such as `systemctl --failed` for failed units and `df -x tmpfs` to skip in-memory filesystems; reach for `grep` when they don't.
3. What's listening on port 443. The trailing space keeps it from matching `:4430`.
4. Users with a real login shell.

---

## Common Scenarios

=== "Something Is Failing: Find the Error"

    Something's wrong, but you don't know what yet. Start broad and narrow down.

    ``` bash title="Error Investigation Workflow"
    # Step 1: Recent errors anywhere
    journalctl -p err --since "1 hour ago" | head -30

    # Step 2: One service's log, with context
    journalctl -u nginx --since "1 hour ago" | grep -i -B 3 -A 5 "error"

    # Step 3: A file-based log, same approach
    sudo grep -i "error" /var/log/nginx/error.log | tail -n 50

    # Step 4: Find where a message occurs, then read around it
    sudo grep -n "upstream timed out" /var/log/nginx/error.log | tail -n 5
    # 1187:2026/12/18 15:02:11 [error] ... upstream timed out ...
    sudo sed -n '1160,1200p' /var/log/nginx/error.log
    ```

    `-n` prints each match's line number, and `sed -n '1160,1200p'` prints a range of lines around it. `journalctl -p err` (step 1) selects by priority instead of searching for the word, so it also catches errors whose text never says "error".

=== "Config Change: What's Actually Set?"

    After editing configuration, check what's actually set:

    ``` bash title="Verifying Configuration"
    # See all non-comment, non-empty lines
    grep -Ev '^\s*(#|$)' /etc/nginx/nginx.conf

    # A setting across every file nginx loads
    sudo nginx -T 2>/dev/null | grep -E '^\s*worker_processes'

    # Active TLS settings only, wherever they're set
    sudo grep -rE '^\s*ssl_' /etc/nginx/

    # Lines of actual.conf that appear exactly in expected.conf
    grep -Fxf expected.conf actual.conf
    ```

    `-f expected.conf` reads the patterns from a file, one per line, and `-Fx` makes each one a literal whole-line match. Add `-v` to list the lines of `actual.conf` that *aren't* in `expected.conf`; for a full comparison, `diff expected.conf actual.conf` shows both directions.

=== "Security Audit: Find Suspicious Patterns"

    Looking for signs of unauthorized access. These read the SSH server's journal, whose unit is `sshd` on the RHEL family and `ssh` on Debian and Ubuntu:

    ``` bash title="Security Investigation"
    # Failed SSH login attempts
    sudo journalctl -u sshd -o cat | grep "Failed password" | tail -n 50

    # Successful logins, counted by source address
    sudo journalctl -u sshd -o cat | grep "Accepted" | awk '{print $(NF-3)}' | sort | uniq -c

    # Root sessions opened, by any route
    sudo journalctl -o cat | grep "session opened for user root"

    # Commands run through sudo
    sudo journalctl _COMM=sudo -o cat | grep "COMMAND=" | tail -n 20
    ```

    `-o cat` prints only the messages. In an "Accepted" line the address is fourth from the end, as in the [failed-login exercise](pipes_and_redirection.md#practice-exercises). `_COMM=sudo` selects journal entries written by the `sudo` program, whose `COMMAND=` field records what was run. Searching for files with unsafe permissions is a job for `find`, covered in [Finding Files](finding_files.md#filtering-by-owner-and-permissions).

=== "Find Which File Contains Something"

    A setting exists somewhere, but you don't know which file:

    ``` bash title="Hunting for Config Values"
    # Which file in /etc refers to an internal hostname?
    sudo grep -rl "orders-api.internal" /etc/

    # Which config file sets a specific IP? (-F: the dots are literal)
    sudo grep -rF "192.168.10.50" /etc/

    # Which log files contain a specific error?
    sudo grep -rl "certificate verify failed" /var/log/

    # Once you find the file, read the match in context
    grep -n -B 2 -A 2 "orders-api.internal" /etc/myapp/config.yml
    ```

---

## Quick Reference

### Essential Flag Combinations

| Pattern | Use Case |
|---------|---------|
| `grep -i "error" file` | Case-insensitive search |
| `grep -v "debug" file` | Exclude lines matching pattern |
| `grep -c "error" file` | Count matches |
| `grep -n "error" file` | Show line numbers |
| `grep -l "error" *.log` | Filenames with matches |
| `grep -r "setting" /etc/` | Recursive directory search |
| `grep -rl "setting" /etc/` | Recursive, filenames only |
| `grep -A 5 "error" file` | Match plus 5 lines after |
| `grep -B 5 "error" file` | Match plus 5 lines before |
| `grep -C 5 "error" file` | Match plus 5 lines each side |
| <code>grep -E 'a&#124;b' file</code> | Match either pattern |
| `grep -w "fail" file` | Whole word only |
| `grep -F '1.2.3.4' file` | Literal string (no regex) |
| `grep -o 'pattern' file` | Print only the matched text |
| <code>grep -Ev '^\s*(#&#124;$)' file</code> | Remove comments and blank lines |

### Common Regex Patterns

| Pattern | Matches |
|---------|---------|
| `^word` | Lines starting with "word" |
| `word$` | Lines ending with "word" |
| `^$` | Empty lines |
| `word.` | "word" followed by any character |
| `word.*end` | "word" then anything then "end" |
| `[0-9]` | Any digit |
| `[[:digit:]]` | Any digit (POSIX) |
| <code>-E 'a&#124;b'</code> | Either "a" or "b" |
| `-E 'err+'` | "er" then one or more "r" |
| `[^0-9]` | One character that isn't a digit |
| `-E "[0-9]{3}"` | Exactly three digits |

---

## Practice Exercises

??? question "Exercise 1: Multi-Flag Combination"
    In `/var/log/secure` (RHEL family) or `/var/log/auth.log` (Debian and Ubuntu with `rsyslog`), reading with `sudo`:

    1. Find all lines containing "Failed" (case-insensitive)
    2. Show the 2 lines after each match for context
    3. Count how many total matches there are

    ??? tip "Solution"
        ``` bash title="Auth Log Investigation"
        # With context
        sudo grep -i -A 2 "failed" /var/log/secure

        # Count matching lines
        sudo grep -ic "failed" /var/log/secure
        ```

        Count with `-c`, not by piping the first command into `wc -l`: that would also count the context lines and the `--` separators between groups.

??? question "Exercise 2: Config File Cleanup"
    Show the "effective" configuration from `/etc/ssh/sshd_config` — only lines that are actually set (no comment lines, no blank lines).

    ??? tip "Solution"
        ``` bash title="Effective Config View"
        grep -Ev '^[[:space:]]*(#|$)' /etc/ssh/sshd_config
        ```

        `^[[:space:]]*` matches any leading whitespace; after it, `(#|$)` matches either a `#` (a comment line) or the end of the line (a blank line). `-v` removes both kinds and keeps the rest. `[[:space:]]` is the portable spelling of GNU's `\s`.

        This shows what the file says. What the server actually uses can also come from files in `/etc/ssh/sshd_config.d/`, and `sudo sshd -T` prints that final result.

??? question "Exercise 3: Process Filter"
    List all running processes containing "python" in their command, but exclude the grep process itself from the results.

    ??? tip "Solution"
        ``` bash title="Process Filter Without Self-Match"
        ps aux | grep "[p]ython"   # (1)!
        ```

        1. `grep`'s own command line contains `[p]ython`, which the pattern doesn't match, so it doesn't list itself.

        `pgrep` is built for this job and has no self-match problem:

        ``` bash title="Alternative: pgrep"
        pgrep -a python
        ```

??? question "Exercise 4: Find Files Containing Multiple Patterns"
    Find all `.conf` files in `/etc/` that contain *both* the word "ssl" AND the word "certificate".

    ??? tip "Solution"
        ``` bash title="Files Matching Multiple Patterns"
        sudo grep -rlZ --include="*.conf" "ssl" /etc/ \
          | xargs -0 sudo grep -l "certificate"
        ```

        The first `grep` lists the `.conf` files containing "ssl"; `-Z` ends each name with a null byte so that names with spaces survive the pipe, and `xargs -0` reads them that way. The second `grep -l` keeps only the files that also contain "certificate". One `grep` matches line by line, so finding files with *both* words anywhere in them takes two passes.

---

## Quick Recap

- **Default grep:** basic regular expressions, case-sensitive, prints matching lines
- **`-E`:** extended regular expressions, so `|`, `+`, `?` and `{n}` need no backslashes — the dialect to use by default; `-P` for Perl-style features like `\d` and lookahead
- **`-i`:** Case-insensitive; **`-v`:** invert; **`-w`:** whole word; **`-F`:** literal string; single-quote patterns so the shell leaves `$` alone
- **`-r`:** recursive directory search; **`-l`:** filenames only; **`-n`:** line numbers
- **`-A/-B/-C`:** context lines — essential for log analysis
- **`-c`:** count; **`-o`:** print only matched part
- **Config trick:** `grep -Ev '^\s*(#|$)'` removes comments and blank lines; the daemon's own dump (`sshd -T`, `nginx -T`) shows what's really in effect
- **Process trick:** `[p]attern` in brackets stops `grep` matching itself; `pgrep -a` avoids the problem

## What's Next?

[Processes](processes.md) is next: what's running on the system, what each process is doing, and how to control it with signals.

---

## Further Reading

### Command References

- `man grep` — complete reference including all flags and regex syntax
- `man 7 regex` — the POSIX basic and extended regular expression syntax
- `man zgrep` — `grep` for compressed (rotated) log files

### Deep Dives

- [Regular Expressions Info](https://www.regular-expressions.info/) — comprehensive regex tutorial and reference
- [Regular Expressions for SREs](https://tools.bradpenney.io/essentials/regex_for_sres/) — the handful of regex characters that solve most log searches, and the patterns that can stall a production system
- [DigitalOcean: Using grep and regular expressions](https://www.digitalocean.com/community/tutorials/using-grep-regular-expressions-to-search-for-text-patterns-in-linux) — a tutorial with worked examples

### Official Documentation

- [GNU grep Manual](https://www.gnu.org/software/grep/manual/grep.html) — the authoritative grep reference
- [Red Hat: Find text in files using grep](https://www.redhat.com/en/blog/find-text-files-using-grep) — common `grep` uses, with examples
- [Arch Wiki: grep](https://wiki.archlinux.org/title/Grep) — a concise reference with examples

