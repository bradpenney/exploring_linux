---
date: "2026-06-03 21:58"
title: "Bash Arguments and Exit Codes: $1, $@, and $?"
description: "Bash script arguments and exit codes: positional parameters, $@ and $#, validating input, forwarding arguments with shift, and exit codes that callers can act on."
---

# Arguments and Exit Codes

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 3 of 6

        ---

        ← [Variables and Quoting](bash_variables.md) · **you are here** · [Conditionals](bash_conditionals.md) →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

A script becomes a tool when it has an interface: arguments going in, and an exit code coming out. Arguments let the same script work on different hosts, versions or directories. The exit code tells whatever ran it, whether another script, a cron job or a monitoring system, whether it worked.

This article covers the arguments side first (positional parameters, `$@` and `$#`, validation and defaults), then exit codes: the conventional values, setting your own, and acting on someone else's.

---

## Where You Might Have Seen This

Batch files read their arguments as `%1`, `%2` and so on, and check the last program's result with `%ERRORLEVEL%`; Bash has `$1`, `$2` and `$?` for the same jobs. The difference is how much Bash builds on that result: `if`, `&&` and `||` all test an exit code directly, so in Bash a command's success or failure *is* the condition.

---

## Positional Arguments

The words after a script's name on the command line reach it as *positional parameters*, `$1`, `$2`, `$3` and so on, and its exit code goes back the other way:

<figure markdown>
![The script contract as a round trip. The caller runs ./deploy.sh production 1.4.2, and the script receives $0, $1, $2, $# and $@: $1 is production, $2 is 1.4.2 and $# is 2. When it finishes, exit 0 means the caller sees $? equal to 0, success; exit 1 or higher means a non-zero $?, failure.](../images/bash_arguments/round_trip.svg){ width="900" }
<figcaption>Positional parameters in, an exit code out.</figcaption>
</figure>

Copy them into named variables at the top of the script. Ten lines down, `$1` tells a reader nothing; `environment` explains itself:

``` bash title="Using Positional Arguments" linenums="1"
#!/usr/bin/env bash
# Usage: ./deploy.sh <environment> <version>

environment="$1"  # (1)!
version="$2"      # (2)!

echo "Deploying version ${version} to ${environment}"
```

1. The first argument, under a name that says what it is.
2. The same for the second. The rest of the script uses the names.

``` bash title="Calling the Script" linenums="1"
./deploy.sh production 1.4.2  # (1)!
```

1. Output: `Deploying version 1.4.2 to production`

---

## The Argument Special Variables

Besides the numbered parameters, Bash sets three variables that describe the arguments as a whole:

<div class="grid cards" markdown>

-   :material-numeric-1-box: **`$1`, `$2`, ... `${N}`**

    ---

    Positional arguments. `$1` is the first argument, `$2` the second. From the tenth on, braces are required: `$10` means `$1` followed by a literal `0`, so write `${10}`.

    ``` bash title="Positional Arguments" linenums="1"
    echo "First:  $1"
    echo "Second: $2"
    echo "Tenth:  ${10}"
    ```

-   :material-format-list-bulleted: **`"$@"`**

    ---

    All the arguments, each kept as a separate word exactly as the caller passed it, spaces included. Use it to loop over a list the caller supplies, or to pass arguments on to another command. The quotes are essential: unquoted, `$@` is split and globbed like any other variable.

    ``` bash title="$@ in Practice" linenums="1"
    # Called as: ./check-servers.sh web-01 web-02 web-03

    for server in "$@"; do  # (1)!
        if ping -c 1 -W 2 "${server}" > /dev/null 2>&1; then
            echo "UP:   ${server}"
        else
            echo "DOWN: ${server}"
        fi
    done
    ```

    1. Runs once per argument, with `server` set to each in turn. `-W 2` stops `ping` waiting more than 2 seconds for a reply.

-   :material-counter: **`$#`**

    ---

    The number of arguments. Check it at the top of any script that needs specific input, and stop with a usage message rather than running with missing values. Exit code 2 is the convention for "called incorrectly", as the [exit code list](#exit-codes) below shows.

    ``` bash title="Argument Count" linenums="1"
    if [[ $# -lt 2 ]]; then
        echo "Usage: $0 <environment> <version>" >&2
        exit 2
    fi
    ```

-   :material-script: **`$0`**

    ---

    The script's name exactly as it was called: `./deploy.sh`, `/usr/local/bin/deploy`, or the name of a symbolic link to it. Using it in usage messages keeps them right however the script was run or renamed; `${0##*/}` strips the directory part if you want just the name.

    ``` bash title="Script Name in Usage Message" linenums="1"
    echo "Usage: $0 <environment> <version>"  # (1)!
    ```

    1. Output, when run as `./deploy.sh`: `Usage: ./deploy.sh <environment> <version>`.

</div>

!!! tip "\"$@\" vs \"$*\""
    `"$@"` keeps the arguments separate; `"$*"` joins them into one string with spaces between. Use `"$*"` only to *display* the arguments, as in `echo "Called with: $*"`, and `"$@"` whenever they're passed on to another command.

---

## Exit Codes

Every program finishes with an exit code, a number from 0 to 255. When a cron job, a monitoring agent or another script runs yours, the exit code is the one result it can act on without reading the output.

Only 0 has a fixed meaning; the rest are conventions, and some are set by the shell rather than the program:

- **0** — success
- **1** — general failure
- **2** — called incorrectly (bad arguments or options); Bash's built-ins and many tools use it
- **126** — set by the shell: the command was found but couldn't be run, usually because it isn't executable
- **127** — set by the shell: command not found
- **128+N** — the process was ended by signal N: 130 after `Ctrl+C` (SIGINT, 2), 137 after SIGKILL (9), 143 after SIGTERM (15)

Values wrap around at 256: `exit 256` reports 0, so keep your own codes below 126.

``` bash title="Checking Exit Codes" linenums="1"
grep "error" /var/log/app.log
echo "grep exit code: $?"    # (1)!

ls /nonexistent 2>/dev/null
echo "ls exit code: $?"      # (2)!
```

1. 0 if the pattern was found, 1 if it wasn't, 2 if an error occurred, such as an unreadable file. `grep` is a case where non-zero doesn't always mean failure.
2. 2: GNU `ls` uses it for a path that doesn't exist.

A pipeline's exit code is the exit code of its *last* command, so `grep error app.log | sort` reports `sort`'s result even if `grep` failed. `set -o pipefail` makes a pipeline fail if any command in it fails; [the Bash manual](https://www.gnu.org/software/bash/manual/bash.html#Pipelines) has the details.

### Setting Your Script's Exit Code

`exit` ends the script with the code you give it. Exit with a non-zero code as soon as you know something has gone wrong, rather than carrying on:

``` bash title="Returning Exit Codes" linenums="1"
#!/usr/bin/env bash

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <hostname>" >&2
    exit 2                            # (1)!
fi

host="$1"

if ! ping -c 1 -W 2 "${host}" > /dev/null 2>&1; then
    echo "Host ${host} is unreachable" >&2
    exit 1                            # (2)!
fi

echo "Host ${host} is reachable"
exit 0                                # (3)!
```

1. Called incorrectly: stop before doing any work.
2. The check failed: a non-zero code tells the caller.
3. Without this line, the script would exit with the status of its last command, here `echo`, which is 0. That default is a trap when the last command is one that can fail: a script ending in `false` exits 1. An explicit `exit 0` states the intent.

### Using Exit Codes in the Calling Script

A calling script can test another command's exit code in two ways, and the second is the one to use:

``` bash title="Acting on an Exit Code" linenums="1"
./check-host.sh api-01
if [[ $? -ne 0 ]]; then               # (1)!
    echo "API host is down" >&2
    exit 1
fi

if ! ./check-host.sh api-01; then     # (2)!
    echo "API host is down" >&2
    exit 1
fi
```

1. Checking `$?` afterward works, but `$?` changes after every command, so anything added between the two lines (even an `echo`) silently breaks the check.
2. Using the command itself as the condition: `if` runs it and tests its exit code, with nothing in between to go wrong. `!` inverts the result.

---

## Real-World Argument Patterns

The same few argument-handling patterns come up in most scripts:

=== "Validate Required Arguments"

    A script with required arguments checks `$#` first and stops with a usage message if they're missing. Putting the message in a small function (functions get [their own article](bash_functions.md)) lets every check reuse it:

    ``` bash title="Argument Validation" linenums="1"
    #!/usr/bin/env bash

    usage() {
        echo "Usage: $0 <environment> <version>" >&2
        echo "" >&2
        echo "  environment: production | staging | dev" >&2
        echo "  version:     semantic version (e.g., 1.4.2)" >&2
        exit 2
    }

    if [[ $# -ne 2 ]]; then
        usage
    fi

    environment="$1"
    version="$2"

    echo "Deploying ${version} to ${environment}"
    ```

=== "Optional Arguments with Defaults"

    Optional arguments take a default when the caller leaves them out, using the `:-` operator from [Variables and Quoting](bash_variables.md#default-values):

    ``` bash title="Arguments with Defaults" linenums="1"
    #!/usr/bin/env bash

    environment="${1:-staging}"  # (1)!
    timeout="${2:-30}"           # (2)!

    echo "Target:  ${environment}"
    echo "Timeout: ${timeout}s"
    ```

    1. `staging` if there's no first argument, or it's empty.
    2. 30 seconds if there's no second argument. Positional arguments can't be skipped: to pass a timeout, the caller has to give an environment too.

=== "Pass-Through Arguments"

    Wrapper scripts take fixed arguments for themselves and forward the rest to another command. `shift` consumes the fixed arguments, leaving `"$@"` as the remainder:

    ``` bash title="Forwarding Arguments with shift" linenums="1"
    #!/usr/bin/env bash
    # Wrapper around rsync that always uses compression and archive mode

    if [[ $# -lt 2 ]]; then
        echo "Usage: $0 <source> <destination> [rsync-options...]" >&2
        exit 1
    fi

    src="$1"
    dest="$2"
    shift 2    # (1)!

    rsync -az "$@" "${src}" "${dest}"  # (2)!
    ```

    1. Discards the first two arguments; what was `$3` is now `$1`, and `$#` drops by 2.
    2. `"$@"` now holds only the extra options the caller added, such as `--dry-run`, passed to `rsync` unchanged.

Positional arguments suit two or three required values. Once a script needs named options (`-n` for a dry run, `-e production`), Bash's built-in `getopts` parses single-letter options; `help getopts` documents it. Long options such as `--dry-run` and a generated `--help` are where many teams move the script to Python, as [My Bash Script Is Getting Out of Hand](https://python.bradpenney.io/day_one/wrapping_bash/) describes.

---

## Practice Exercises

??? question "Exercise 1: Write an Argument Validator"
    Write a script called `backup.sh` that:

    1. Requires exactly two arguments: a source directory and a destination directory
    2. Prints a usage message to stderr and exits with code 2 if the wrong number of arguments is given
    3. Prints `"Backing up /source to /destination"` when called correctly

    ??? tip "Solution"
        ``` bash title="backup.sh" linenums="1"
        #!/usr/bin/env bash

        if [[ $# -ne 2 ]]; then
            echo "Usage: $0 <source-dir> <destination-dir>" >&2
            exit 2
        fi

        source_dir="$1"
        destination_dir="$2"

        echo "Backing up ${source_dir} to ${destination_dir}"
        ```

??? question "Exercise 2: Exit Code Chain"
    Write a script called `preflight.sh` that checks three conditions and exits with a non-zero code if any fails, or 0 if all pass:

    1. A hostname was given as the first argument (exit 2 if not)
    2. The `curl` command is available (use `command -v curl`; exit 1 if not)
    3. The host is reachable (use `ping -c 1 -W 2 "$host"`; exit 1 if not)

    Print a specific error message for each failure.

    ??? tip "Solution"
        ``` bash title="preflight.sh" linenums="1"
        #!/usr/bin/env bash

        if [[ $# -lt 1 ]]; then
            echo "Usage: $0 <hostname>" >&2
            exit 2
        fi

        host="$1"

        if ! command -v curl > /dev/null; then
            echo "Error: curl is not installed" >&2
            exit 1
        fi

        if ! ping -c 1 -W 2 "${host}" > /dev/null 2>&1; then
            echo "Error: ${host} is not reachable" >&2
            exit 1
        fi

        echo "All preflight checks passed"
        exit 0
        ```

        `command -v` prints the path of a command and exits 0 if it exists, or exits 1 if it doesn't, which makes it the standard way to check for a dependency.

---

## Quick Recap

- Copy `$1`, `$2` into named variables at the top; `${10}` needs braces
- `$#` — argument count; check it first and exit 2 with a usage message if it's wrong
- `"$@"` — all arguments, each kept intact; always quoted, and the form to pass arguments on
- `$0` — the script's name as called; use it in usage messages
- Exit codes: 0 is success, anything else failure; 2 for usage errors, 126/127 from the shell, 128+N for a signal
- A script exits with its last command's status unless you call `exit`; a pipeline reports its last command unless `pipefail` is set
- Use `if ! command; then` rather than checking `$?` afterward
- Write error messages to stderr: `echo "Error" >&2` — covered in [Pipes and Redirection](pipes_and_redirection.md)

## What's Next?

[Conditionals](bash_conditionals.md) is next: `if`, `elif` and `else`, the `[[ ]]` test, and the comparisons it can make.

---

## Further Reading

### Command References

- `man bash` — the "Special Parameters" section documents `$@`, `$*`, `$#`, `$?`, `$$`, and `$0`
- `help shift` — documentation for the `shift` builtin
- `help getopts` — Bash's built-in parser for single-letter options

### Deep Dives

- [Bash FAQ: Capture Output and Exit Status](https://mywiki.wooledge.org/BashFAQ/002) — Wooledge on storing command output and checking `$?`
- [GNU Bash Manual: Pipelines](https://www.gnu.org/software/bash/manual/bash.html#Pipelines) — a pipeline's exit status, and what `pipefail` changes

### Official Documentation

- [GNU Bash Manual: Special Parameters](https://www.gnu.org/software/bash/manual/bash.html#Special-Parameters)
- [GNU Bash Manual: Exit Status](https://www.gnu.org/software/bash/manual/bash.html#Exit-Status)

### Exploring Python

- [My Bash Script Is Getting Out of Hand](https://python.bradpenney.io/day_one/wrapping_bash/) — moving a script with many options to Python, with proper parsing and `--help` output

