---
date: "2026-06-03 21:58"
title: "Bash Functions: Reusable Blocks for Better Scripts"
description: "Bash functions: defining and calling them, local variables, returning results through exit codes and output, the main function pattern, and sourcing shared libraries."
---

# Functions

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 6 of 6

        ---

        ← [Loops](bash_loops.md) · **you are here** · *(last step)* →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Once a script passes a few dozen lines, repeated logic becomes a maintenance problem: a check that appears in three places has to be fixed in three places. A function holds that logic once, under a name that says what it does, and the script calls it wherever it's needed.

This article covers defining and calling functions, keeping their variables local, the three ways to get a result back out, and organizing a script around a `main` function, ending with shared function libraries.

---

## Where You Might Have Seen This

Batch files have subroutines: `CALL :check web-01` jumps to a `:check` label, which reads its argument as `%1`. Bash functions work the same way, with one shift: like a command, a function returns only an exit code, so any other result has to be printed and captured.

---

## Defining and Calling Functions

A function is a named block of commands. Defining one doesn't run anything; it runs each time its name is used as a command:

``` bash title="Function Definition" linenums="1"
check_host() {        # (1)!
    local host="$1"
    ping -c 1 -W 2 "${host}" > /dev/null 2>&1
}
```

1. `name() { ... }` is the standard, POSIX form. Bash also accepts `function name { ... }`, which adds nothing and doesn't work in other shells.

Call a function exactly like any other command:

``` bash title="Calling a Function" linenums="1"
check_host "web-01"   # (1)!
```

1. Arguments work the same as script arguments: inside the function, `$1`, `$2` and `"$@"` refer to what was passed here, not to the script's own arguments.

**Define before you call.** Bash reads and runs a script one command at a time, so a function's definition must have run before the line that calls it. Defining every function first and putting the calling code at the bottom guarantees that; the [main function pattern](#practical-function-patterns) below formalizes it.

---

## Arguments and Local Variables

Variables in Bash are global unless declared otherwise, so a function that assigns `counter` changes the script's `counter` too. Declaring the function's variables with `local` keeps them inside the function:

``` bash title="local Variables" linenums="1"
counter=10

increment() {
    counter=$(( counter + 1 ))  # (1)!
}

safe_reset() {
    local counter=0             # (2)!
    echo "Local: ${counter}"
}

increment
echo "${counter}"               # (3)!

safe_reset
echo "${counter}"               # (4)!
```

1. No `local`: this changes the script's `counter`.
2. `local` creates a separate `counter` that exists only while this function runs. The script's one is untouched.
3. Output: `11`. `increment` changed the global.
4. Output: `11`. `safe_reset` didn't, because its `counter` was local.

**Rule:** declare every variable a function uses with `local`. Two details. A local variable is also visible to any function this one calls, which is occasionally surprising. And `local name=$(command)` hides the command's exit code, because `$?` then reports the success of `local` itself; declare first and assign on a second line, `local name` then `name=$(command)`, when the exit code matters.

---

## Return Values

A Bash function's only return value is an exit code, from 0 to 255. Anything else has to come back another way, and which way depends on what the caller needs:

<figure markdown>
![A decision for getting data out of a Bash function, which can only return an exit code. Pass or fail: return a status, which works directly with if. One string or number: echo it and capture it with command substitution. Several values: set global variables, and document the coupling.](../images/bash_functions/return_values.svg){ width="900" }
<figcaption>Exit status says whether it worked; printed output carries the data.</figcaption>
</figure>

=== "Exit Code"

    For pass or fail, the exit code is the natural channel. It works directly with `if`, `&&` and `||`, and with the guard clauses from [Conditionals](bash_conditionals.md):

    ``` bash title="Return via Exit Code" linenums="1"
    is_port_open() {
        local host="$1"
        local port="$2"
        if [[ -z "${host}" || -z "${port}" ]]; then
            return 2                                        # (1)!
        fi
        nc -z -w 3 "${host}" "${port}" > /dev/null 2>&1    # (2)!
    }

    if is_port_open "api-01" 443; then
        echo "HTTPS port is open on api-01"
    fi
    ```

    1. `return` ends the function with the given exit code, the way `exit` ends the script. Inside a function, use `return`; `exit` would end the whole script.
    2. Without a `return`, a function's exit code is that of its last command. `nc -z` connects without sending anything and exits 0 if the port accepted the connection; `-w 3` gives up after 3 seconds. `nc` comes from the `nmap-ncat` package on the RHEL family and `netcat-openbsd` on Debian and Ubuntu.

=== "String via echo"

    To return a string or a number, print it, and capture it in the caller with command substitution:

    ``` bash title="Return a String via echo" linenums="1"
    get_timestamp() {
        date '+%Y-%m-%d %H:%M:%S'              # (1)!
    }

    log_entry() {
        local message="$1"
        local timestamp
        timestamp=$(get_timestamp)            # (2)!
        echo "[${timestamp}] ${message}"
    }

    log_entry "Deployment started"
    ```

    1. Whatever the function prints to standard output is its result; here `date` prints it directly. A function computing a value itself would `echo` it. Anything else the function prints to standard output, such as a progress message, ends up in the result too, so send messages to standard error (`>&2`).
    2. The caller captures it with `$(...)`, the same command substitution used anywhere else. `local` and the assignment are on separate lines so that the exit code survives.

=== "Global Variable"

    When a function has several values to hand back, it can set global variables. That couples the function to its callers, which have to know the variable names, so document them in a comment above the function:

    ``` bash title="Return via Global Variable" linenums="1"
    # Sets: parsed_major, parsed_minor, parsed_patch
    parse_version() {
        local version="$1"
        parsed_major="${version%%.*}"           # (1)!
        parsed_minor="${version#*.}"
        parsed_minor="${parsed_minor%%.*}"
        parsed_patch="${version##*.}"           # (2)!
    }

    parse_version "2.14.3"
    echo "Major: ${parsed_major}, Minor: ${parsed_minor}, Patch: ${parsed_patch}"
    ```

    1. `${version%%.*}` removes the longest match of `.*` from the end, leaving `2`; `#` and `##` remove from the start instead. These operators are in the "Parameter Expansion" section of `man bash`. The shared `parsed_` prefix marks the variables as this function's output.
    2. After the call, the three variables are available to the caller.

---

## Practical Function Patterns

=== "Logging Functions"

    Logging functions put a timestamp and a severity on every message without repeating `date` throughout the script:

    ``` bash title="Structured Logging" linenums="1"
    #!/usr/bin/env bash

    log_info() {
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] INFO:  $*" >&2   # (1)!
    }

    log_error() {
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" >&2
    }

    log_info "Starting deployment"
    log_error "Connection refused to api-01"
    ```

    1. `$*` joins all the arguments into one string, which suits a log message. Both functions write to standard error, which keeps standard output for the script's actual results. That way a function that returns a value by printing it can also log, without the log lines ending up in the value.

=== "Validation Functions"

    Guard checks moved into named functions make the top of the script read as a list of requirements:

    ``` bash title="Reusable Validation" linenums="1"
    #!/usr/bin/env bash

    require_command() {
        local cmd="$1"
        if ! command -v "${cmd}" &>/dev/null; then
            echo "Error: required command '${cmd}' is not installed" >&2
            exit 1
        fi
    }

    require_file() {
        local path="$1"
        if [[ ! -f "${path}" ]]; then
            echo "Error: required file not found: ${path}" >&2
            exit 1
        fi
    }

    require_command curl
    require_command jq
    require_file "/etc/myapp/config.yml"

    echo "All prerequisites met"
    ```

    These use `exit`, not `return`, on purpose: a missing prerequisite should stop the whole script, and `exit` inside a function does that.

=== "Main Function Pattern"

    For a script with more than a few functions, put the top-level logic in a function called `main` too, and call it on the last line. Every other line of the file is then a definition, so the functions can appear in any order, and `main`'s own variables can be `local`:

    ``` bash title="main() Pattern" linenums="1"
    #!/usr/bin/env bash

    log_info() { echo "[$(date '+%H:%M:%S')] $*"; }

    setup() {
        log_info "Checking prerequisites..."
        command -v curl > /dev/null || { echo "Error: curl required" >&2; exit 1; }
    }

    deploy() {
        local version="$1"
        log_info "Deploying version ${version}..."
    }

    verify() {
        log_info "Verifying deployment..."
    }

    main() {
        local version="${1:?Error: version argument required}"
        setup
        deploy "${version}"
        verify
        log_info "Done"
    }

    main "$@"   # (1)!
    ```

    1. The only line that runs directly. It passes all the script's arguments to `main`; by this point every function has been defined.

---

## Sourcing Function Libraries

Functions that several scripts need can live in one shared file, which each script loads with `source` (or its short form, `.`). `source` runs the file's commands in the current shell, so its functions become available to the script:

``` bash title="lib/functions.sh" linenums="1"
#!/usr/bin/env bash

log_info()  { echo "[$(date '+%H:%M:%S')] INFO:  $*"; }
log_error() { echo "[$(date '+%H:%M:%S')] ERROR: $*" >&2; }

require_command() {
    local cmd="$1"
    command -v "${cmd}" > /dev/null || { log_error "${cmd} not found"; exit 1; }
}
```

``` bash title="deploy.sh" linenums="1"
#!/usr/bin/env bash

script_dir=$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")
source "${script_dir}/lib/functions.sh"   # (1)!

log_info "Starting deployment"
require_command curl
require_command jq
```

1. Finds the library relative to the script, so it works from any current directory. `${BASH_SOURCE[0]}` is the path of the file being run, and `readlink -f` resolves it to a full path, following symbolic links. The shorter `$(dirname "$0")` breaks when the script is run through a symbolic link in another directory, such as `/usr/local/bin/deploy`, because it looks for `lib/` beside the link.

A library is only read, never run directly, so it doesn't need the executable bit. When a script grows into several libraries shared between repositories, it has usually outgrown Bash; [My Bash Script Is Getting Out of Hand](https://python.bradpenney.io/day_one/wrapping_bash/) covers moving it to Python.

---

## Practice Exercises

??? question "Exercise 1: Refactor to Functions"
    This script has repetitive code. Refactor it using a function:

    ``` bash title="Before — Repetitive" linenums="1"
    #!/usr/bin/env bash

    if ping -c 1 -W 2 "web-01" > /dev/null 2>&1; then
        echo "web-01: UP"
    else
        echo "web-01: DOWN"
    fi

    if ping -c 1 -W 2 "web-02" > /dev/null 2>&1; then
        echo "web-02: UP"
    else
        echo "web-02: DOWN"
    fi

    if ping -c 1 -W 2 "web-03" > /dev/null 2>&1; then
        echo "web-03: UP"
    else
        echo "web-03: DOWN"
    fi
    ```

    ??? tip "Solution"
        ``` bash title="After — With Function" linenums="1"
        #!/usr/bin/env bash

        check_host() {
            local host="$1"
            if ping -c 1 -W 2 "${host}" > /dev/null 2>&1; then
                echo "${host}: UP"
            else
                echo "${host}: DOWN"
            fi
        }

        for host in web-01 web-02 web-03; do
            check_host "${host}"
        done
        ```

        The function removes the repetition; a [loop](bash_loops.md) over the host names removes the three calls.

??? question "Exercise 2: Function That Returns a Value"
    Write a function called `get_disk_usage` that:

    1. Accepts a directory path as its argument
    2. Returns (via `echo`) the disk usage as a percentage — just the number, e.g. `63`
    3. In `main()`, call the function and print: `"/ is 63% full"`

    ??? tip "Solution"
        ``` bash title="disk-check.sh" linenums="1"
        #!/usr/bin/env bash

        get_disk_usage() {
            local path="$1"
            df --output=pcent "${path}" | tail -n 1 | tr -dc '0-9'   # (1)!
        }

        main() {
            local usage
            usage=$(get_disk_usage "/")
            echo "/ is ${usage}% full"
        }

        main
        ```

        1. `--output=pcent` makes GNU `df` print only the "Use%" column, `tail -n 1` drops the header, and `tr -dc '0-9'` deletes every character that isn't a digit, leaving `63`.

---

## Quick Recap

- `name() { }` is the standard function syntax; the definition must run before the first call
- Use `local` for every function variable; without it, variables are global
- Function arguments work exactly like script arguments: `$1`, `$2`, `"$@"`
- Pass or fail through the exit code (`return N`); strings by printing them and capturing with `$(...)`; globals only for several values, documented
- Log to standard error, so log lines never mix with a function's printed result
- `main "$@"` at the bottom of a script: the only line that runs directly, everything else is a definition
- Shared functions go in a library file, loaded with `source` from a path built on `${BASH_SOURCE[0]}`

## What's Next?

That completes Linux Essentials; [Efficiency](../efficiency/overview.md) is next, starting with how the kernel isolates and limits processes.

---

## Further Reading

### Command References

- `man bash` — the "Functions" section and the `local` and `source` builtins
- `help local` — Bash built-in help for the `local` keyword
- `help source` — how `source` (or `.`) loads function files

### Deep Dives

- [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) — function naming, comments, and the `main` convention
- [BashGuide: Compound Commands](https://mywiki.wooledge.org/BashGuide/CompoundCommands) — the Wooledge guide's section on functions and local scope

### Official Documentation

- [GNU Bash Manual: Shell Functions](https://www.gnu.org/software/bash/manual/bash.html#Shell-Functions)
- [GNU Bash Manual: The local builtin](https://www.gnu.org/software/bash/manual/bash.html#index-local)

### Exploring Python

- [My Bash Script Is Getting Out of Hand](https://python.bradpenney.io/day_one/wrapping_bash/) — moving a script that has outgrown Bash to Python, with proper module structure

