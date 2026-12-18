---
date: "2026-06-03 21:58"
title: "Bash Conditionals: if/elif and Test Operators"
description: "Bash conditionals: if, elif and else, the [[ ]] test for files, strings and numbers, using any command as a condition, and guard clauses that stop a script early."
---

# Conditionals

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 4 of 6

        ---

        ← [Arguments and Exit Codes](bash_arguments.md) · **you are here** · [Loops](bash_loops.md) →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Most scripts have to make decisions before they act: whether a file exists, whether a command succeeded, whether a setting was given. In Bash, every one of those decisions comes down to an exit code.

This article covers the `if` statement, the `[[ ]]` test and what it can check (files, strings and numbers), how `[[ ]]` differs from the older `[ ]`, and using any command as a condition. It ends with *guard clauses*, the checks a script runs first so that it stops before doing anything if something is wrong.

---

## Where You Might Have Seen This

A batch file's `if exist config.ini` and `if errorlevel 1` are the nearest Windows equivalents. The shift in Bash is that every condition is an exit code: `if` runs a command and treats exit code 0 as true and anything else as false, and even `[[ ]]` is a command that exits 0 or 1.

---

## if / elif / else

An `if` statement runs one block of commands or another, depending on a condition:

``` bash title="Basic if Structure" linenums="1"
if [[ condition ]]; then
    command            # (1)!
elif [[ other_condition ]]; then
    command            # (2)!
else
    command            # (3)!
fi
```

1. Runs if `condition` is true.
2. Runs if the first condition was false and this one is true. There can be any number of `elif` branches, or none.
3. Runs if no condition was true. Optional.

`fi` (`if` backwards) closes every `if`. `then` has to start a new command, so it goes either on the next line or after a `;` on the same line; most scripts use the `; then` form.

---

## The `[[ ]]` Test Operator

`[[ ]]` is Bash's test command. It evaluates the expression inside it and exits 0 if it's true or 1 if it's false, so it works anywhere an exit code does: `if`, `while`, and `&&` or `||` chains. The spaces inside the brackets are required. It can test four kinds of thing:

=== "File Existence"

    Before using a path, confirm it exists and is the kind of thing you expect. `-f` and `-d` are the tests you'll use most:

    ``` bash title="File Existence Tests" linenums="1"
    [[ -e "/path/to/thing" ]]    # (1)!
    [[ -f "/path/to/file" ]]     # (2)!
    [[ -d "/path/to/dir" ]]      # (3)!
    [[ -L "/path/to/link" ]]     # (4)!
    [[ -s "/path/to/file" ]]     # (5)!
    ```

    1. Exists, whatever its type.
    2. Exists and is a regular file.
    3. Exists and is a directory.
    4. Is a symbolic link, even one whose target doesn't exist.
    5. Exists and is larger than zero bytes.

    The other tests follow symbolic links: `-d` is true for a link that points to a directory, and `-e` is false for a link whose target is missing. Use `-L` when the link itself is what matters.

=== "Permissions"

    Check that the script has the access it needs before it starts. A permission error halfway through is harder to diagnose than a clear message at the start. [File Permissions](file_permissions.md) explains the bits these tests read:

    ``` bash title="Permission Tests" linenums="1"
    [[ -r "/path/to/file" ]]     # (1)!
    [[ -w "/path/to/file" ]]     # (2)!
    [[ -x "/path/to/file" ]]     # (3)!
    ```

    1. Readable by the user running the script.
    2. Writable by that user.
    3. Executable by that user; for a directory, it means the user can enter it.

    Under `sudo` these answer for root, who can read and write almost anything, so they're true in cases where the same script run as a normal user would fail.

=== "Strings"

    String tests check variables before they're used, above all for the empty value that turned `rm -rf $dir/*` into `rm -rf /*` in [Variables and Quoting](bash_variables.md):

    ``` bash title="String Tests" linenums="1"
    [[ -z "${value}" ]]              # (1)!
    [[ -n "${value}" ]]              # (2)!
    [[ "${a}" == "${b}" ]]           # (3)!
    [[ "${a}" != "${b}" ]]           # (4)!
    [[ "${text}" == *"error"* ]]     # (5)!
    [[ "${text}" =~ ^[0-9]+$ ]]      # (6)!
    ```

    1. True if `value` is empty or unset.
    2. True if `value` is not empty.
    3. Equal.
    4. Not equal.
    5. Contains "error". On the right of `==`, an *unquoted* `*` or `?` is a wildcard; the quoted part is matched literally. So `[[ $a == $b ]]` treats `$b` as a pattern, and quoting it makes the comparison exact.
    6. Matches a regular expression, here "digits only". The pattern must be unquoted: `"^[0-9]+$"` in quotes is matched as literal text. Long patterns are easier to keep in a variable, as in `re='^[0-9]+$'; [[ $text =~ $re ]]`.

=== "Numeric"

    Numbers need numeric operators. `==`, `<` and `>` compare text, character by character, so `[[ 10 > 9 ]]` is *false*: `1` sorts before `9`. Use `-eq`, `-lt`, `-gt` and the rest:

    ``` bash title="Numeric Tests" linenums="1"
    [[ $a -eq $b ]]    # (1)!
    [[ $a -ne $b ]]    # (2)!
    [[ $a -lt $b ]]    # (3)!
    [[ $a -gt $b ]]    # (4)!
    [[ $a -le $b ]]    # (5)!
    [[ $a -ge $b ]]    # (6)!
    ```

    1. Equal.
    2. Not equal.
    3. Less than.
    4. Greater than.
    5. Less than or equal.
    6. Greater than or equal.

    These work on whole numbers only: `[[ 1.5 -eq 1 ]]` is an error. For arithmetic comparisons, `(( a > b ))` reads more naturally and accepts the usual operators (`<`, `>=`, `==`), with no `$` needed on the names. Validate input before comparing it: a value like `abc` is treated as the name of a variable, which is 0 if unset, so `[[ abc -eq 0 ]]` is true.

### Combining Conditions

`&&` (and), `||` (or) and `!` (not) combine tests inside one `[[ ]]`, instead of nesting `if` blocks:

``` bash title="Logical Operators" linenums="1"
if [[ -f "${config}" && -r "${config}" ]]; then   # (1)!
    echo "Config is readable"
fi

if [[ "${env}" == "production" || "${env}" == "staging" ]]; then  # (2)!
    echo "Deploying to a live environment"
fi

if [[ ! -d "${output_dir}" ]]; then   # (3)!
    mkdir -p "${output_dir}"
fi
```

1. Both must be true: the file exists *and* is readable.
2. Either is enough: `production` *or* `staging`.
3. `!` inverts the test: the body runs when the directory doesn't exist. (`mkdir -p` would succeed anyway; the test is here to show `!`.)

---

## `[[ ]]` vs `[ ]`

Older scripts use `[ ]` (also called `test`), which is an ordinary command that every POSIX shell has. `[[ ]]` is part of Bash's own syntax, which is what lets it skip splitting and globbing:

| Feature | `[[ ]]` | `[ ]` |
|---------|---------|-------|
| Word splitting and globbing on variables | ❌ No | ✅ Yes, so every variable must be quoted |
| Pattern matching with `==` | ✅ Glob patterns | ❌ No |
| Regex with `=~` | ✅ Yes | ❌ No |
| `&&` and <code>&#124;&#124;</code> inside the test | ✅ Yes | ❌ No |
| Portability | Bash only | POSIX sh compatible |

Use `[[ ]]` in Bash scripts, and `[ ]` only in scripts that must run under `#!/bin/sh`. In `[ ]`, combine tests with separate brackets, `[ -f "$f" ] && [ -r "$f" ]`; the `-a` and `-o` operators some old scripts use inside one `[ ]` are obsolete.

---

## Testing Command Success

Because `if` tests an exit code, *any* command can be its condition, not just `[[ ]]`. The script branches on whether the command succeeded, without capturing its output or checking `$?`:

``` bash title="Commands as Conditions" linenums="1"
if grep -q "error" /var/log/app.log; then   # (1)!
    echo "Errors found in log"
fi

if ! systemctl is-active --quiet nginx; then  # (2)!
    echo "nginx is not running; starting it"
    sudo systemctl start nginx
fi

if ! command -v jq > /dev/null; then   # (3)!
    echo "Error: jq is required but not installed" >&2
    exit 1
fi
```

1. `-q` prints nothing; the exit code is the answer: 0 if the pattern was found, 1 if not. An error, such as a missing log file, exits 2, which `if` also treats as false; add a `[[ -r ]]` check first when "no file" and "no errors" must be told apart.
2. `!` inverts the exit code: the block runs when `nginx` isn't active.
3. `command -v` exits 0 if the program is on `PATH`, and is the POSIX way to check.

---

## Real-World Patterns

The checks in these patterns all go at the top of the script, so any failure stops it before it has changed anything:

<figure markdown>
![Guard clauses in a script: three checks up front. Are the required variables set? Are the tools installed? Does the connection work? Any no exits with status 1 before anything has changed; only when all three pass does the main work run.](../images/bash_conditionals/guard_clauses.svg){ width="900" }
<figcaption>Every check runs before the first change, so a failure leaves nothing half-done.</figcaption>
</figure>

=== "File System Checks"

    A script that reads a configuration file or writes to a directory should check those paths before doing any work, and fail with a clear message instead of partway through:

    ``` bash title="Validate Before Running" linenums="1"
    #!/usr/bin/env bash

    config_file="${1:-/etc/myapp/config.yml}"

    if [[ ! -f "${config_file}" ]]; then       # (1)!
        echo "Error: config file not found: ${config_file}" >&2
        exit 1
    fi

    if [[ ! -r "${config_file}" ]]; then       # (2)!
        echo "Error: config file not readable: ${config_file}" >&2
        exit 1
    fi

    echo "Config OK: ${config_file}"
    ```

    1. A missing file.
    2. A permission problem, checked separately so the message says exactly what's wrong.

=== "String Comparisons"

    Check an argument's value as soon as the script receives it, before anything depends on it. A bad value caught at the start gives a clear error; caught later, it produces confusing behavior:

    ``` bash title="Validate String Arguments" linenums="1"
    #!/usr/bin/env bash

    target_env="$1"

    if [[ -z "${target_env}" ]]; then    # (1)!
        echo "Usage: $0 <production|staging|dev>" >&2
        exit 2
    fi

    if [[ "${target_env}" != "production" && "${target_env}" != "staging" && "${target_env}" != "dev" ]]; then  # (2)!
        echo "Error: invalid environment '${target_env}'. Must be: production, staging, dev" >&2
        exit 2
    fi

    echo "Target environment: ${target_env}"
    ```

    1. Missing argument: a usage error, exit 2.
    2. An allowlist: anything not explicitly permitted is rejected. For longer lists, a `case` statement is easier to read; `help case` shows its form.

=== "Preflight Checks"

    A *preflight* block gathers everything that must be true before the main work starts, in the order of the figure above:

    ``` bash title="Preflight Check" linenums="1"
    #!/usr/bin/env bash

    if [[ -z "${API_URL}" || -z "${API_TOKEN}" ]]; then   # (1)!
        echo "Error: API_URL and API_TOKEN must be set" >&2
        exit 1
    fi

    if ! command -v curl > /dev/null; then                # (2)!
        echo "Error: curl is not installed" >&2
        exit 1
    fi

    if ! curl -fsS --max-time 5 -o /dev/null "${API_URL}/health"; then  # (3)!
        echo "Error: cannot reach ${API_URL}" >&2
        exit 1
    fi

    echo "All checks passed; starting deployment"
    ```

    1. Required settings first: the cheapest check, and the most common failure.
    2. Required tools, before anything tries to use them.
    3. The connection itself: the slowest check, so it comes last. `-f` makes `curl` exit non-zero on an HTTP error status, `-sS` hides the progress output but keeps error messages, and `--max-time 5` stops it waiting forever.

---

## Practice Exercises

??? question "Exercise 1: File Validation Script"
    Write a script that accepts a file path as its argument and:

    1. Exits with code 2 (a usage error) if no argument is provided
    2. Exits with code 3 if the path is a directory, not a file
    3. Exits with code 4 if the file doesn't exist
    4. Exits with code 5 if the file exists but isn't readable
    5. Otherwise prints `File OK: <path>` and exits with code 0

    ??? tip "Solution"
        ``` bash title="validate-file.sh" linenums="1"
        #!/usr/bin/env bash

        if [[ $# -lt 1 ]]; then
            echo "Usage: $0 <file-path>" >&2
            exit 2
        fi

        path="$1"

        if [[ -d "${path}" ]]; then
            echo "Error: ${path} is a directory, not a file" >&2
            exit 3
        fi

        if [[ ! -f "${path}" ]]; then
            echo "Error: ${path} does not exist" >&2
            exit 4
        fi

        if [[ ! -r "${path}" ]]; then
            echo "Error: ${path} is not readable" >&2
            exit 5
        fi

        echo "File OK: ${path}"
        exit 0
        ```

        The order matters: the directory check comes before `! -f`, because a directory also fails `-f` and would otherwise be reported as missing. (A path that exists but is neither, such as a device file, is also reported as missing here; `-e` would tell those apart.)

??? question "Exercise 2: OS Family Detector"
    Every current distribution describes itself in `/etc/os-release`, a file of shell-style `NAME=value` lines. `ID` names the distribution (`fedora`, `ubuntu`, `rocky`), and `ID_LIKE`, when present, lists the ones it derives from (`debian` on Ubuntu; `rhel centos fedora` on Rocky Linux). Write a script that prints:

    1. "RHEL family" if `ID` or `ID_LIKE` includes `rhel` or `fedora`
    2. "Debian family" if either includes `debian`
    3. "Unknown family: " followed by the `ID` otherwise

    Hint: the file can be read into the script with `source /etc/os-release`.

    ??? tip "Solution"
        ``` bash title="detect-family.sh" linenums="1"
        #!/usr/bin/env bash

        if [[ ! -r /etc/os-release ]]; then
            echo "Error: /etc/os-release not found" >&2
            exit 1
        fi

        source /etc/os-release           # (1)!
        ids=" ${ID} ${ID_LIKE} "         # (2)!

        if [[ "${ids}" == *" rhel "* || "${ids}" == *" fedora "* ]]; then
            echo "RHEL family"
        elif [[ "${ids}" == *" debian "* ]]; then
            echo "Debian family"
        else
            echo "Unknown family: ${ID}"
        fi
        ```

        1. `source` runs the file's lines in the current script, which sets `ID`, `ID_LIKE` and the rest as variables. That's safe for a system file owned by root; never `source` a file other users can write.
        2. Joins both values with a space at each end, so a pattern like `*" rhel "*` matches whole words: `rhel` in `rhel centos fedora`, but not, say, `rhelx`.

        Checking for marker files such as `/etc/debian_version` also works, but `os-release` is the documented interface, and it covers derivatives the marker files don't name.

---

## Quick Recap

- Guard clauses: check what can go wrong at the top and exit early, before anything changes
- `if [[ condition ]]; then ... elif ... else ... fi` — `fi` closes every `if`
- Use `[[ ]]` rather than `[ ]` in Bash scripts: no word splitting or globbing, and it supports patterns and regular expressions
- File tests: `-f` (regular file), `-d` (directory), `-e` (exists), `-L` (symbolic link), `-r/-w/-x` (permissions), `-s` (non-empty)
- String tests: `-z` (empty), `-n` (non-empty), `==`, `!=`, `=~` (regex, unquoted), `==` with an unquoted `*` (wildcard)
- Numeric tests: `-eq`, `-ne`, `-lt`, `-gt`, `-le`, `-ge`, or `(( ))`; never `<` or `>` inside `[[ ]]`, which compare text
- Any command works as a condition — its exit code is the test
- `&&` and `||` combine conditions; `!` inverts them

## What's Next?

[Loops](bash_loops.md) is next: `for` and `while`, and running the same commands over files, lists and command output.

---

## Further Reading

### Command References

- `man bash` — the "Conditional Expressions" section lists every test operator
- `help test` — every file, string and numeric test operator
- `help case` — the `case` statement, for matching one value against several patterns

### Deep Dives

- [Bash FAQ: test, \[, and \[\[](https://mywiki.wooledge.org/BashFAQ/031) — the Wooledge wiki's comparison of the three test commands

### Official Documentation

- [GNU Bash Manual: Conditional Constructs](https://www.gnu.org/software/bash/manual/bash.html#Conditional-Constructs)
- [GNU Bash Manual: Bash Conditional Expressions](https://www.gnu.org/software/bash/manual/bash.html#Bash-Conditional-Expressions)

### Exploring Python

- [Is It Still Up?](https://python.bradpenney.io/day_one/health_check/) — health checks in Python, for when the checks need retries and structured reporting

