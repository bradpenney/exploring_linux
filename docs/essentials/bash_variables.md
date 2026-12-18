---
date: "2026-06-03 21:58"
title: "Bash Variables and Quoting: Avoiding Common Pitfalls"
description: "Bash variables and quoting: assigning and expanding values, double versus single quotes, word splitting and globbing, command substitution, and default values."
---

# Variables and Quoting

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 2 of 6

        ---

        ← [Your First Bash Script](bash_first_script.md) · **you are here** · [Arguments and Exit Codes](bash_arguments.md) →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

In Bash scripts, the most damaging bugs tend to come from variables used without quotes. `rm -rf $build_dir/*` cleans out a build directory every time it's tested. If `$build_dir` is ever empty, because a setting was missing or a name was misspelled, the same line becomes `rm -rf /*`. GNU `rm` refuses to remove `/` itself, but `/*` gets no such protection.

This article covers how variables are assigned and expanded, the quoting rules that decide what an expansion turns into, where a script's variables come from, capturing command output, and default values for settings that might be missing.

---

## Where You Might Have Seen This

Bash variables work like `%APP_PATH%` in a Windows batch file: a named value the shell substitutes before the command runs, written `$APP_PATH` in Bash. The difference is what happens after the substitution: unless the variable is in double quotes, Bash goes on to split the value at spaces and expand any wildcards in it, which is what most of this article is about.

---

## Declaring Variables

A variable names a value once so the rest of the script can refer to it; change it in one place and every use follows.

``` bash title="Variable Assignment" linenums="1"
app_name="myapp"                 # (1)!
server_count=5                   # (2)!
log_path="/var/log/app"          # (3)!
greeting="hello world"           # (4)!
```

1. Every Bash variable holds a string. Quotes on the right-hand side are needed only when the value contains spaces or special characters, but quoting by habit costs nothing.
2. Still a string, `"5"`. Bash treats it as a number only inside arithmetic, such as `$(( server_count + 1 ))`.
3. A path.
4. Here the quotes are required: without them, Bash would set `greeting=hello` and then try to run a command called `world`.

Use lowercase names for your script's own variables. Uppercase names are by convention environment variables, and reusing one by accident, such as `PATH` or `USER`, breaks things in confusing ways.

**The rule that trips up most newcomers:** no spaces around `=`.

``` bash title="What NOT to Do" linenums="1"
app_name = "myapp"    # (1)!
```

1. Bash treats `app_name` as a command, `=` as its first argument, and `"myapp"` as its second. Result: `app_name: command not found`.

### Expanding Variables

To use a variable's value, put `$` in front of its name. Braces around the name are optional; they're required only when the name is followed directly by characters that could be part of a name, and many style guides use them everywhere for consistency:

``` bash title="Variable Expansion" linenums="1"
echo $app_name               # (1)!
echo ${app_name}             # (2)!
echo "App: ${app_name}!"     # (3)!
echo 'App: ${app_name}!'     # (4)!
```

1. Works here, but unquoted, which the next section explains. And `$app_namesuffix` would look for a variable called `app_namesuffix`.
2. Braces mark where the name ends: `${app_name}suffix` expands `app_name`.
3. Double quotes: the variable expands, and the result stays one piece of text.
4. Single quotes: nothing expands; this prints `${app_name}` literally.

---

## Quoting Rules

After Bash substitutes a variable's value, two more steps can change it, depending on the quotes around it. *Word splitting* breaks the value into separate arguments wherever it contains spaces, tabs or newlines. *Globbing* (pathname expansion) replaces any word containing `*`, `?` or `[...]` with the matching file names. Quoting decides which steps happen:

| Context | Variable expands? | Word splitting? | Globbing? |
|---------|------------------|-----------------|-----------|
| Unquoted (`$var`) | ✅ Yes | ✅ Yes | ✅ Yes |
| Double quotes (`"$var"`) | ✅ Yes | ❌ No | ❌ No |
| Single quotes (`'$var'`) | ❌ No | ❌ No | ❌ No |

**The default:** put double quotes around every variable and command substitution. Inside double quotes, only `$`, `` ` `` and `\` remain special. Use single quotes for text that must reach the command exactly as written, such as an `awk` program or a regular expression.

### Why Unquoted Variables Break

An unquoted variable can go wrong in three ways, and each one shows up only when a value happens to contain a space, a wildcard, or nothing at all:

``` bash title="Three Ways an Unquoted Variable Breaks" linenums="1"
file="old report.txt"
ls -l $file              # (1)!
ls -l "$file"            # (2)!

pattern="*.log"
echo $pattern            # (3)!
echo "$pattern"          # (4)!

dir=""
echo rm -rf $dir/*       # (5)!
```

1. Splits into two arguments, `old` and `report.txt`: `ls: cannot access 'old': No such file or directory`, and the same for `report.txt`.
2. One argument, the actual file name.
3. Globbing: prints the names of the `.log` files in the current directory, such as `a.log b.log`.
4. Prints `*.log`.
5. An empty variable disappears, and the argument becomes `/*`, which globs to every top-level directory. With `echo` in front, it only prints the command that would have run; without it, this is the bug from the start of the article. Quoting alone doesn't save you here (`"$dir"/*` is still `/*`); the fix is to refuse an empty value, shown in [Default Values](#default-values).

---

## Where Variables Come From

Every variable a running script sees comes from one of three sources. When a value isn't what you expect, finding out which source set it is usually the quickest way to the cause.

<figure markdown>
![Three sources feed the variables visible inside a script: your script, declared with name=value; the environment, such as $HOME, $USER and exported variables; and Bash itself, such as $0, $$ and $?. Debugging a variable starts with asking which source it came from.](../images/bash_variables/three_sources.svg){ width="900" }
<figcaption>Script, environment, or Bash itself: every variable has one origin.</figcaption>
</figure>

**1. Your script:** variables you assign yourself, for any value you compute, configure, or use more than once:

``` bash title="Script Variables" linenums="1"
deploy_env="production"
max_retries=3
log_dir="/var/log/${app_name}"  # (1)!
```

1. Variables can reference other variables. `${app_name}` expands at the time this line runs.

**2. The environment:** variables inherited from whatever started the script, whether a shell, a scheduler, or a service manager. In a login session, `$HOME`, `$USER` and `$PATH` are always set. A script run by cron or by a systemd service gets a much smaller environment, often with a shorter `PATH`, which is a common reason a script works at the prompt and fails on a schedule. Settings such as API endpoints arrive the same way:

``` bash title="Environment Variables" linenums="1"
echo "${HOME}"                              # (1)!
echo "${USER}"                              # (2)!
echo "${PATH}"                              # (3)!

export API_URL="https://api.internal:8443"  # (4)!
```

1. Your home directory, set at login.
2. Your login name.
3. The colon-separated list of directories searched for commands; [Filesystem Hierarchy](filesystem_hierarchy.md) explains the directories in it.
4. `export` copies a variable into the environment of every program this script starts from then on. Without it, the variable exists only inside the script.

**3. Bash itself:** special variables Bash sets on its own. You read them; you can't assign to them:

``` bash title="Special Variables" linenums="1"
echo "Script: $0"   # (1)!
echo "PID:    $$"   # (2)!
echo "Exit:   $?"   # (3)!
```

1. The script's name as it was called, which is useful in usage and error messages.
2. The script's process ID.
3. The exit code of the last command: 0 for success, anything else for failure.

[Arguments and Exit Codes](bash_arguments.md) covers these in full.

You can also mark your own variables `readonly`, so that any later attempt to change them is an error. It suits values that must stay fixed once set:

``` bash title="Readonly Variables" linenums="1"
readonly MAX_CONNECTIONS=100
readonly CONFIG_DIR="/etc/myapp"
```

---

## Command Substitution

Some values exist only when the script runs: today's date, free disk space, the current Git commit. *Command substitution*, `$(...)`, runs a command and puts its output in place, to assign to a variable or use inside a string:

``` bash title="Command Substitution" linenums="1"
current_date=$(date +%Y-%m-%d)                        # (1)!
free_disk=$(df -h / | awk 'NR==2 {print $4}')        # (2)!
host_count=$(grep -c "^[^#]" /etc/hosts)             # (3)!
```

1. Today's date in `YYYY-MM-DD` format.
2. A whole pipeline works inside `$(...)`; what's captured is the output of its last command.
3. The number of lines in `/etc/hosts` that are neither comments nor empty: `[^#]` requires a first character that isn't `#`.

Two details matter. Only standard output is captured: error messages still go to the terminal, and a failed command usually leaves the variable empty. And trailing newlines are removed, so `$(...)` gives you `2026-12-18`, not `2026-12-18` plus a newline. Quote the result like any variable:

``` bash title="Quote Command Substitution Output" linenums="1"
latest=$(ls -t ~/reports | head -n 1)

ls -l ~/reports/$latest       # (1)!
ls -l ~/reports/"$latest"     # (2)!
```

1. Breaks if the newest report's name contains a space, and globs if it contains a `*` or `?`.
2. Always one argument, whatever the command printed. (Parsing `ls` output has other problems with unusual file names; it's used here only to have output to capture.)

The backtick syntax (`` `command` ``) is equivalent but harder to read and can't be nested cleanly. Use `$(...)`.

---

## Default Values

A script that reads a setting from the environment has to cope when it isn't set. Bash's default-value operators handle that inside the expansion itself, without an `if`:

``` bash title="Default Value Operators" linenums="1"
log_dir="${LOG_DIR:-/var/log/myapp}"  # (1)!
log_dir="${LOG_DIR-/var/log/myapp}"   # (2)!
: "${DEPLOY_ENV:=production}"         # (3)!
: "${API_KEY:?API_KEY must be set}"   # (4)!
```

1. Use the default if `LOG_DIR` is unset **or empty**.
2. Use the default only if `LOG_DIR` is unset — an empty string is kept as-is.
3. Set `DEPLOY_ENV` to `production` if unset or empty, and keep it set. The `:` command discards the value; the side effect is the assignment.
4. Print the message to standard error and exit with a non-zero status if `API_KEY` is unset or empty. In an interactive shell it stops the command instead of closing the shell.

=== "Configuration Pattern"

    ``` bash title="Script with Configurable Defaults" linenums="1"
    #!/usr/bin/env bash

    LOG_DIR="${LOG_DIR:-/var/log/myapp}"
    MAX_RETRIES="${MAX_RETRIES:-3}"
    TIMEOUT="${TIMEOUT:-30}"

    echo "Logging to: ${LOG_DIR}"
    echo "Max retries: ${MAX_RETRIES}"
    echo "Timeout: ${TIMEOUT}s"
    ```

    Run it as-is for the defaults, or override one for a single run: `LOG_DIR=~/test-logs ./deploy.sh`. A `name=value` before a command sets that variable in the command's environment for that run only.

=== "Require a Variable"

    ``` bash title="Validate Required Variables" linenums="1"
    #!/usr/bin/env bash

    : "${API_KEY:?Error: API_KEY must be set. Export it before running this script.}"
    : "${DB_HOST:?Error: DB_HOST must be set.}"

    echo "Connecting to ${DB_HOST}..."
    ```

    Put these checks at the top of any script that depends on outside settings. It then fails at once with a clear message, instead of carrying on with an empty value and failing later, somewhere harder to diagnose.

---

## Practice Exercises

??? question "Exercise 1: Diagnose the Quoting Bug"
    This script has a dangerous quoting bug. Identify it and fix it:

    ``` bash title="Buggy Script" linenums="1"
    #!/usr/bin/env bash
    target_dir="$1"
    rm -rf $target_dir/cache
    ```

    ??? tip "Solution"
        `$target_dir` is unquoted, which causes two failures. With no argument, it expands to nothing and the command becomes `rm -rf /cache`. With an argument containing a space, such as `/srv/my app`, it splits and the command becomes `rm -rf /srv/my app/cache`, which deletes `/srv/my` and a relative `app/cache`. Quote it, and refuse to run without the argument:

        ``` bash title="Fixed Script" linenums="1"
        #!/usr/bin/env bash
        target_dir="${1:?Error: target directory required}"
        rm -rf "${target_dir}/cache"
        ```

        The `:?` operator exits with an error if the value is unset or empty. Quoting covers the space; `:?` covers the empty value, which quoting alone wouldn't (`"${target_dir}/cache"` would still be `/cache`).

??? question "Exercise 2: Build a Deployment Info Script"
    Write a script that:

    1. Captures the current git branch with `git rev-parse --abbrev-ref HEAD`
    2. Captures the current commit hash with `git rev-parse --short HEAD`
    3. Captures the current timestamp with `date "+%Y-%m-%d %H:%M:%S"`
    4. Prints a formatted header:

        ``` text title="Expected Output"
        === Deployment Info ===
        Branch: main
        Commit: a1b2c3d
        Time:   2026-05-25 14:30:00
        ```

    ??? tip "Solution"
        ``` bash title="deployment-info.sh" linenums="1"
        #!/usr/bin/env bash

        branch=$(git rev-parse --abbrev-ref HEAD)
        commit=$(git rev-parse --short HEAD)
        timestamp=$(date "+%Y-%m-%d %H:%M:%S")

        echo "=== Deployment Info ==="
        echo "Branch: ${branch}"
        echo "Commit: ${commit}"
        echo "Time:   ${timestamp}"
        ```

---

## Quick Recap

- `name="value"` — no spaces around `=`; a space makes `name` a command. Every value is a string
- Always quote variable expansions, `"$var"`: unquoted, a value is split at spaces and its wildcards are expanded
- Double quotes expand variables; single quotes are literal
- Variables come from your script, the environment, or Bash itself — knowing the source speeds up debugging
- `$(command)` captures standard output, minus trailing newlines; quote the result like any other variable
- `${VAR:-default}` for optional settings; `${VAR:?message}` to stop when a required value is missing or empty
- `export VAR` makes a variable visible to child processes; `readonly VAR` prevents reassignment

## What's Next?

[Arguments and Exit Codes](bash_arguments.md) is next: reading the arguments a script was given, and reporting success or failure to whatever ran it.

---

## Further Reading

### Command References

- `man bash` — search the "Parameter Expansion" section for the full list of `${VAR:-}` operators
- `man env` — running a command with a changed environment, and how `env` works in shebangs

### Deep Dives

- [Bash Pitfalls](https://mywiki.wooledge.org/BashPitfalls) — the Wooledge wiki's list of common Bash mistakes; many are about quoting
- [Wooledge wiki: Quotes](https://mywiki.wooledge.org/Quotes) — a thorough guide to quoting, with the reasoning behind each rule

### Official Documentation

- [GNU Bash Manual: Shell Parameters](https://www.gnu.org/software/bash/manual/bash.html#Shell-Parameters) — all special variables
- [GNU Bash Manual: Command Substitution](https://www.gnu.org/software/bash/manual/bash.html#Command-Substitution)

### Exploring Python

- [Environment Variables and Secrets](https://python.bradpenney.io/essentials/env_and_secrets/) — the same ideas in Python: `os.environ`, `.env` files, and keeping secrets out of code

