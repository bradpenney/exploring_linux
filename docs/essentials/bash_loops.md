---
date: "2026-06-03 21:58"
title: "Bash Loops: for, while, and Iterating Command Output"
description: "Bash loops: for over arrays, files and ranges, while read for files and command output, break and continue, and patterns for health checks, reports and retries."
---

# Loops

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 5 of 6

        ---

        ← [Conditionals](bash_conditionals.md) · **you are here** · [Functions](bash_functions.md) →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Much of what scripts automate is one task repeated over many things: every server in a list, every log file in a directory, every line of another command's output. A loop runs the same block of commands once for each.

Bash has two loops, and the choice depends on whether you know the full list before you start. This article covers `for` (lists, files, ranges), then `while` (reading files and command output line by line, and waiting on a condition), then `break` and `continue`, and three patterns that combine them.

---

## Where You Might Have Seen This

Batch files loop with `FOR %%f IN (*.log) DO ...` over files and `FOR /F` over the lines of a file or a command's output, and Bash's `for` and `while read` do the same two jobs. The difference to watch is that Bash's `for` loops over *words* after expansion, so quoting, covered in [Variables and Quoting](bash_variables.md), decides what counts as one item.

---

## The for Loop

Use `for` when the full list is known before the loop starts: servers to check, files to process, numbers in a range. Which loop fits is a single question:

<figure markdown>
![A decision between loops: do you know the full list before you start? Yes, an array, a glob or a range: a for loop, one pass per item. No, you are reading a stream or waiting on a condition: a while loop, which runs until the input or the condition ends.](../images/bash_loops/for_or_while.svg){ width="900" }
<figcaption>A known list means a for loop; a stream or a condition means a while loop.</figcaption>
</figure>

### Iterating Over a List

A list of items is best kept in an *array*, a variable that holds several values. `name=(a b c)` creates one, and `"${name[@]}"` expands to all of its elements:

``` bash title="Basic for Loop" linenums="1"
servers=("web-01" "web-02" "web-03")

for server in "${servers[@]}"; do   # (1)!
    if ping -c 1 -W 2 "${server}" > /dev/null 2>&1; then
        echo "UP:   ${server}"
    else
        echo "DOWN: ${server}"
    fi
done
```

1. The loop runs once per element, with `server` set to each in turn. Quote `"${servers[@]}"` exactly like `"$@"`: unquoted, an element containing a space would become two items.

### Iterating Over Files

The most common use is a glob: run the loop once for every file that matches a pattern.

``` bash title="Loop Over Files" linenums="1"
for report in ~/reports/*.csv; do
    echo "Processing: ${report}"
    wc -l "${report}"
done
```

Each file name arrives as one item, spaces and all, because the glob is expanded after word splitting, never split itself. Quote `"${report}"` inside the loop as usual.

!!! warning "When No Files Match"
    If the pattern matches nothing, Bash leaves it as it is, and the loop runs once with `report` set to the literal text `~/reports/*.csv` (expanded to your home directory). `shopt -s nullglob` makes an unmatched pattern expand to nothing instead:

    ``` bash title="Safe Glob Handling" linenums="1"
    shopt -s nullglob   # (1)!
    for report in ~/reports/*.csv; do
        wc -l "${report}"
    done
    shopt -u nullglob   # (2)!
    ```

    1. Unmatched patterns now expand to nothing, so with no files the loop body never runs.
    2. Turn it off again: with `nullglob` on, a command such as `ls *.csv` with no matches lists the current directory instead.

    The alternative is a check at the top of the loop body: `[[ -e "${report}" ]] || continue`.

### Iterating Over a Range

Numeric ranges come in three forms:

=== "Brace range"

    ``` bash title="Numeric Range" linenums="1"
    for i in {1..10}; do
        echo "Iteration ${i}"
    done
    ```

=== "With step"

    ``` bash title="Range with Step Size" linenums="1"
    for i in {0..100..10}; do
        echo "${i}%"
    done
    ```

=== "C-style"

    Brace ranges are expanded before variables, so `{1..$n}` doesn't work: it loops once, over the literal text `{1..3}`. When a limit comes from a variable, use the C-style form:

    ``` bash title="C-Style for Loop" linenums="1"
    count=5
    for (( i = 0; i < count; i++ )); do
        echo "Index: ${i}"
    done
    ```

---

## The while Loop

Use `while` when the list isn't known in advance: reading a file line by line, processing a command's output, or repeating until something becomes true. It runs its body as long as its condition, any command, exits 0:

``` bash title="Basic while Loop" linenums="1"
count=1
while (( count <= 5 )); do
    echo "Count: ${count}"
    count=$(( count + 1 ))   # (1)!
done
```

1. Adds 1. The shorter `(( count++ ))` also works, but it exits with status 1 whenever the value *before* the increment is 0, because `(( ))` reports a zero result as false. In a script that stops on any failed command (the `set -e` option many scripts use), that ends the script on the first increment from 0.

### Reading a File Line by Line

Reading a file a line at a time has one standard form, and each part of it prevents a specific bug:

``` bash title="Read File Line by Line" linenums="1"
while IFS= read -r line || [[ -n "${line}" ]]; do   # (1)!
    echo "Line: ${line}"
done < "${HOME}/hosts.txt"                           # (2)!
```

1. `read` reads one line into `line` and exits non-zero at the end of the file. `IFS=` stops it trimming leading and trailing whitespace, and `-r` stops it treating backslashes as escape characters. The `|| [[ -n "${line}" ]]` keeps a last line that has no newline at the end, which `read` reports as end-of-file and the loop would otherwise skip.
2. The file becomes the loop's standard input, and the loop runs in the current shell, so variables it sets are still there afterward.

The loop's standard input is the file, so any command inside it that also reads standard input takes the rest of the file. `ssh` is the usual culprit: the loop processes the first host and stops. Use `ssh -n`, or redirect the command's input with `< /dev/null`.

### Reading Command Output

When the input is a command's output rather than a file, *process substitution*, `<(command)`, feeds it to the loop. This one shows the last few log lines of every failed systemd unit:

``` bash title="Read Command Output Line by Line" linenums="1"
while read -r unit _; do                                             # (1)!
    echo "=== ${unit}"
    systemctl status "${unit}" --no-pager --lines=5 < /dev/null
done < <(systemctl list-units --state=failed --plain --no-legend)   # (2)!
```

1. With more than one variable name, `read` splits the line into fields: the first word goes into `unit`, and everything else into `_`, a conventional name for a value you don't need.
2. `<(command)` runs the command and presents its output as a file, and the first `<` redirects that file into the loop. Piping instead (`systemctl ... | while read ...`) also works, but runs the loop in a *subshell*, a separate copy of the shell, so any variable the loop sets, such as a counter, is lost when it ends.

---

## Loop Control

`break` and `continue` change a loop's flow from inside its body:

``` bash title="break and continue" linenums="1"
for file in /var/log/*.log; do
    if [[ ! -s "${file}" ]]; then
        continue   # (1)!
    fi

    if [[ "${file}" == *"debug"* ]]; then
        break      # (2)!
    fi

    echo "Processing: ${file}"
done
```

1. Skip empty files: go straight to the next item.
2. Leave the loop entirely, here at the first file with "debug" in its name. Files are processed in alphabetical order, so everything after it is skipped too.

---

## Real-World Loop Patterns

These patterns combine loops with commands from earlier articles: [`grep`](grep.md) and `awk` for filtering, and the [exit codes](bash_arguments.md#exit-codes) that tell a caller how it went.

=== "Server Health Check"

    Check a list of servers, count the failures, and exit non-zero if any are unreachable, so a monitoring system or a calling script can act on the result:

    ``` bash title="Check a List of Servers" linenums="1"
    #!/usr/bin/env bash

    servers=("web-01" "web-02" "web-03" "web-04")
    failed=0

    for server in "${servers[@]}"; do
        if ping -c 1 -W 2 "${server}" > /dev/null 2>&1; then
            echo "OK:   ${server}"
        else
            echo "FAIL: ${server}"
            failed=$(( failed + 1 ))
        fi
    done

    if [[ ${failed} -gt 0 ]]; then
        echo "${failed} server(s) unreachable" >&2
        exit 1
    fi

    echo "All servers reachable"
    ```

=== "Log File Batch Processing"

    Summarize every log file in a directory into one report, the kind of script that runs nightly from a scheduler. nginx's log directory is readable only by root, so it runs as root or with `sudo`:

    ``` bash title="Summarize Every Log File" linenums="1"
    #!/usr/bin/env bash

    log_dir="${1:-/var/log/nginx}"
    report_file="${HOME}/log-report-$(date +%Y%m%d).txt"     # (1)!

    shopt -s nullglob
    for logfile in "${log_dir}"/*.log; do
        size=$(du -sh "${logfile}" | cut -f1)
        lines=$(wc -l < "${logfile}")
        errors=$(awk '$9 ~ /^5/ { n++ } END { print n + 0 }' "${logfile}")   # (2)!
        echo "${logfile}: ${lines} lines, ${size}, ${errors} 5xx responses"
    done > "${report_file}"                                     # (3)!
    shopt -u nullglob

    echo "Report written to: ${report_file}"
    ```

    1. A dated file in the home directory. A fixed, predictable name in `/tmp` is a known hazard, because any user can create that file first; a script that needs a temporary file should get one from `mktemp`.
    2. Counts lines whose status field (`$9` in nginx's default format) starts with 5. A common shortcut, `$(grep -c pattern file || echo 0)`, is wrong: when nothing matches, `grep -c` prints `0` *and* exits 1, so the variable holds `0` twice, on two lines.
    3. One redirection for the whole loop: the file is opened once, and replaced on each run (`>`), rather than reopened for every line.

=== "Retry Loop with Backoff"

    Wait for a service to become available, retrying with longer delays each time. Deployment scripts need this after starting a service and before using it:

    ``` bash title="Wait for a Service to Come Up" linenums="1"
    #!/usr/bin/env bash

    max_attempts=5
    attempt=1

    while (( attempt <= max_attempts )); do
        echo "Attempt ${attempt}/${max_attempts}..."

        if curl -fsS --max-time 5 -o /dev/null "https://api.example.com/health"; then
            echo "Service is up"
            exit 0
        fi

        if (( attempt < max_attempts )); then
            echo "Not ready yet, waiting..."
            sleep $(( attempt * 5 ))   # (1)!
        fi
        attempt=$(( attempt + 1 ))
    done

    echo "Service did not come up after ${max_attempts} attempts" >&2
    exit 1
    ```

    1. Waits 5, 10, 15 and then 20 seconds between attempts, giving the service longer each time; there's no wait after the last attempt. Doubling the delay instead (5, 10, 20, 40) is *exponential* backoff, the usual choice when many clients might retry against the same service at once.

---

## Practice Exercises

??? question "Exercise 1: Count Files by Extension"
    Write a script that accepts a directory as its argument and prints the count of files with each of these extensions: `.log`, `.gz`, and `.txt`.

    ??? tip "Solution"
        ``` bash title="count-by-extension.sh" linenums="1"
        #!/usr/bin/env bash

        dir="${1:-.}"

        for ext in log gz txt; do
            count=$(find "${dir}" -maxdepth 1 -type f -name "*.${ext}" | wc -l)
            echo ".${ext}: ${count} files"
        done
        ```

        `-maxdepth 1` keeps `find` in the directory itself, and `-type f` counts only regular files, not a directory that happens to be called `old.log`. [Finding Files](finding_files.md) covers `find`'s other filters.

??? question "Exercise 2: Process a Server List File"
    Write a script that reads a file of hostnames (one per line, `#` lines are comments) and for each hostname:

    1. Skips blank lines and lines starting with `#`
    2. Prints `OK: <hostname>` if ping succeeds
    3. Prints `FAIL: <hostname>` if ping fails
    4. At the end, prints how many hosts failed, and exits 1 if any did (0 if all pass)

    ??? tip "Solution"
        ``` bash title="check-hosts.sh" linenums="1"
        #!/usr/bin/env bash

        hosts_file="${1:-hosts.txt}"
        failed=0

        while IFS= read -r host || [[ -n "${host}" ]]; do
            [[ -z "${host}" || "${host}" == \#* ]] && continue   # (1)!

            if ping -c 1 -W 2 "${host}" > /dev/null 2>&1; then
                echo "OK:   ${host}"
            else
                echo "FAIL: ${host}"
                failed=$(( failed + 1 ))
            fi
        done < "${hosts_file}"

        echo "${failed} host(s) failed"
        (( failed == 0 ))   # (2)!
        ```

        1. Skips empty lines and lines starting with `#`. The `\` makes the `#` literal, so it isn't read as the start of a comment.
        2. The script's last command sets its exit code: `(( ))` exits 0 when the expression is true (no failures) and 1 otherwise. Exiting with the failure count itself looks neat but breaks down: exit codes wrap at 256, and values from 126 up mean something else to the shell.

---

## Quick Recap

- Use `for` when you have a defined list — an array, a glob, or a range; `{1..$n}` doesn't work, `(( ))` does
- Use `while` when you don't know the size upfront — file input, command output, retry loops
- `while IFS= read -r line || [[ -n $line ]]; do ... done < file` — reading a file line by line, last line included
- `done < <(command)` — process substitution; feeds command output to a loop without a subshell
- `shopt -s nullglob` before glob loops — prevents the literal pattern when no files match
- Quote array expansions: `"${array[@]}"` — each element stays one item
- Count with `n=$(( n + 1 ))`; `(( n++ ))` fails from 0 under `set -e`
- `break` exits the loop; `continue` skips to the next iteration

## What's Next?

[Functions](bash_functions.md) is next: naming a block of commands, keeping its variables local, and organizing a larger script around a `main` function.

---

## Further Reading

### Command References

- `man bash` — the "Looping Constructs" section covers `for`, `while`, `until`, and `select`
- `help read` — documentation for the `read` builtin, including all flags
- `help shopt` — shell options such as `nullglob`

### Deep Dives

- [Bash FAQ: How do I read a file line by line?](https://mywiki.wooledge.org/BashFAQ/001) — the `IFS= read -r` pattern, its variations and its traps
- [Bash FAQ: Why is my loop eating my input?](https://mywiki.wooledge.org/BashFAQ/089) — the `ssh`-inside-`while read` problem and its fixes
- [Process Substitution](https://mywiki.wooledge.org/ProcessSubstitution) — Wooledge wiki on `< <(command)` and when to use it

### Official Documentation

- [GNU Bash Manual: Looping Constructs](https://www.gnu.org/software/bash/manual/bash.html#Looping-Constructs)
- [GNU Bash Manual: Process Substitution](https://www.gnu.org/software/bash/manual/bash.html#Process-Substitution)

### Exploring Python

- [What Just Broke?](https://python.bradpenney.io/day_one/parsing_logs/) — log parsing in Python, for when a `while read` loop is no longer enough
- [Run This Everywhere](https://python.bradpenney.io/day_one/run_everywhere/) — running a task across many hosts in parallel, with structured error handling

