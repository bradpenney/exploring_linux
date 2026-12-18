#!/usr/bin/env python3
"""Figures for the published Essentials articles.

Every command, path and PID is the article's own, with two corrections drawn
from how the systems actually work:

- processes.md: sshd does not start your shell directly. The listening
  daemon forks a per-connection session process (shown as `sshd: you@pts/0`;
  OpenSSH 9.8+ names it sshd-session), and that starts bash. Its PID is
  illustrative.
- users_and_groups.md: nginx's config is /etc/nginx/nginx.conf, and with
  root:root 644 the www-data worker may READ it but not write it.

The grep pipeline's sample lines and counts are illustrative.

Usage:
    python3 illustrations/linux_essentials.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, chooser, code, curve, node  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


# command_line_fundamentals.md ---------------------------------------------------------------------------------
def anatomy():
    w, h = 900, 360
    parts = frame(w, h, "Every command line has the same three parts")
    parts.append(card(150, 100, 600, 64, "#718096", 0.0))
    parts.append(code(180, 142, "$", MUTED, 22, "start"))
    segs = ((215, 260, "ls", BLUE), (300, 390, "-l -h", YELLOW), (455, 590, "/var/log", GREEN))
    for x0, x1, s, col in segs:
        parts.append(code(x0, 142, s, col, 24, "start", weight="bold"))
        parts.append(f'<path d="M{x0},178 v10 h{x1 - x0} v-10" fill="none" stroke="{col}" stroke-width="2.5"/>')
    labels = ((237, "COMMAND", "what to run", BLUE), (345, "OPTIONS", "how to run it", YELLOW),
              (522, "ARGUMENT", "what to run it on", GREEN))
    for x, t, s, col in labels:
        parts.append(text(x, 215, t, 13, col, weight="bold"))
        parts.append(text(x, 233, s, 11, MUTED, italic=True))
    parts.append(arrow(760, 132, 800, 132, AMBER))
    parts.append(text(830, 137, "output", 12, AMBER_LIGHT, weight="bold"))
    parts.append(code(w / 2, 290, "ls  =  list   ·   -l  =  long format   ·   -h  =  human-readable sizes", TEXT, 12))
    parts.append(text(w / 2, 318, "Options usually start with a dash; arguments usually name a thing.", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "The command line ls -l -h /var/log split into its three parts: the command, ls, is what to run; the "
               "options, -l -h, are how to run it, here long format with human-readable sizes; the argument, /var/log, "
               "is what to run it on. Together they produce the output. Options usually start with a dash; arguments "
               "usually name a thing.")


# overview.md and command_line_overview.md ---------------------------------------------------------------------------
def route(stations, branches=(), title="", alt="", w=900, h=260):
    parts = frame(w, h, title)
    xs = []
    n = len(stations)
    for i, (lab, col) in enumerate(stations):
        x = 110 + i * (680 / max(n - 1, 1))
        xs.append(x)
    parts.append(f'<line x1="{xs[0]}" y1="140" x2="{xs[-1]}" y2="140" stroke="{AMBER}" stroke-width="6" '
                 f'stroke-linecap="round" stroke-opacity="0.7"/>')
    for (lab, col), x in zip(stations, xs):
        parts += node(x, 140, 20, col)
        for k, ln in enumerate(lab.split("\n")):
            parts.append(text(x, 186 + k * 17, ln, 13, TEXT, weight="bold"))
    for frm, lab, col in branches:
        x = xs[frm]
        parts.append(curve(f"M{x},140 C{x},90 {x + 120},90 {x + 200},90", AMBER, wdt=4, head=False))
        parts += node(x + 220, 90, 18, col)
        parts.append(text(x + 250, 95, lab, 13, TEXT, "start", weight="bold"))
    return svg(w, h, "\n".join(parts), alt)


def essentials_route():
    return route((("The\nCommand Line", BLUE), ("Users\n& Access", PURPLE), ("Text &\nPipelines", TEAL),
                  ("System", YELLOW), ("Bash\nScripting", GREEN)),
                 title="Five categories, in order: each one unlocks the next",
                 alt="A route through the five Essentials categories in order: The Command Line, Users and Access, "
                     "Text and Pipelines, System, and Bash Scripting. Each one unlocks the next.")


def command_line_route():
    return route((("Command Line\nFundamentals", BLUE), ("Filesystem\nHierarchy", TEAL), ("Finding Files", GREEN)),
                 branches=((0, "Finding Help", PURPLE),), h=270,
                 title="The Command Line: four articles, one branch",
                 alt="The four Command Line articles as a route: Command Line Fundamentals leads to Filesystem "
                     "Hierarchy and then Finding Files, and branches off to Finding Help.")


# decision fans -------------------------------------------------------------------------------------------------------
def fan(title, question, branches, alt, h=None, qw=210):
    n = len(branches)
    h = h or max(330, 140 + n * 72)
    parts = frame(900, h, title)
    chooser(parts, 40, None, question, branches, qw=qw, tx=520, tw=340, top=85, gap=min(78, (h - 150) / max(n - 1, 1)))
    return svg(900, h, "\n".join(parts), alt)


def permissions_tools():
    return fan("Wrong access to a file? First decide what needs to change", "What needs\nto change?",
               (("the rwx bits", "chmod", "change the file mode bits", BLUE),
                ("the owner or group", "chown / chgrp", "change ownership", PURPLE),
                ("defaults for new files", "umask", "the default permission mask", TEAL),
                ("special behavior", "chmod u+s, g+s, +t", "SUID, SGID, sticky bit", RED)),
               "A decision fan for wrong access to a file: what needs to change? The rwx bits: chmod, which changes "
               "the file mode bits. The owner or group: chown or chgrp. The defaults for new files: umask, the default "
               "permission mask. Special behavior: chmod with the SUID, SGID or sticky bit.")


def finding_tool():
    return fan("Finding a file: what you already know picks the tool", "What do you\nknow about it?",
               (("it's a command", "which / type -a", "searches your PATH", BLUE),
                ("its name, need speed", "locate", "a pre-built database; can be stale", TEAL),
                ("its name, need precision", "find -name", "a live walk of the filesystem", GREEN),
                ("size, age, owner, type", "find -size -mtime -user", "filters on any trait", PURPLE),
                ("something it contains", "grep -r", "searches inside files", YELLOW)),
               "A decision fan for finding a file, by what you already know. It is a command: which or type -a, which "
               "search your PATH. Its name, and you need speed: locate, a pre-built database that can be stale. Its "
               "name, and you need precision: find -name, a live walk of the filesystem. Its size, age, owner or type: "
               "find with filters. Something it contains: grep -r, which searches inside files.")


def help_source():
    return fan("Getting help: pick the source by how much you need", "How much help\ndo you need?",
               (("a one-line summary", "whatis ls", "what the command is", GREEN),
                ("the flags, quickly", "ls --help", "fast flag reference", TEAL),
                ("worked examples", "tldr ls", "the common uses", BLUE),
                ("everything", "man ls", "the complete reference", PURPLE),
                ("you don't know the name", "man -k keyword", "search by keyword (apropos)", YELLOW)),
               "A decision fan for getting help, by how much you need. A one-line summary: whatis. The flags, quickly: "
               "--help. Worked examples: tldr. Everything: man, the complete reference. You don't know the command's "
               "name: man -k with a keyword, the same as apropos.")


def loop_choice():
    return fan("for or while: do you know the list before you start?", "Know the full\nlist up front?",
               (("yes: an array, a glob, a range", "for item in …", "one pass per item", BLUE),
                ("no: a stream or a condition", "while …", "until the input or the condition ends", GREEN)),
               "A decision between loops: do you know the full list before you start? Yes, an array, a glob or a "
               "range: a for loop, one pass per item. No, you are reading a stream or waiting on a condition: a "
               "while loop, which runs until the input or the condition ends.", h=300)


def script_home():
    return fan("Where a script lives decides who can run it", "Who needs\nto run it?",
               (("just you", "~/.local/bin/", "already on PATH on most distros", GREEN),
                ("every user on this box", "/usr/local/bin/", "survives package updates", BLUE),
                ("your whole team", "/opt/company/bin/", "on PATH via /etc/profile.d/", PURPLE)),
               "A decision for where to store a finished script, by who needs to run it. Just you: ~/.local/bin/, "
               "already on PATH on most distributions. Every user on this box: /usr/local/bin/, which survives package updates. Your whole "
               "team: /opt/company/bin/, added to PATH via /etc/profile.d/.", h=330)


def return_values():
    return fan("Bash functions return exit codes, so pick the channel for the answer", "What does the\ncaller need?",
               (("pass or fail", "return 1", "an exit code: works directly with if", GREEN),
                ("one string or number", 'echo "$x"  →  $(fn)', "printed, then captured", BLUE),
                ("several values", "RESULT_A=… RESULT_B=…", "globals: document the coupling", YELLOW)),
               "A decision for getting data out of a Bash function, which can only return an exit code. Pass or fail: "
               "return a status, which works directly with if. One string or number: echo it and capture it with "
               "command substitution. Several values: set global variables, and document the coupling.", h=330)


# bash_variables.md --------------------------------------------------------------------------------------------
def variable_sources():
    w, h = 900, 390
    parts = frame(w, h, "A variable in your script came from one of three places")
    srcs = ((95, "Your script", "name=value", BLUE), (195, "The environment", "$HOME  $USER  exported vars", GREEN),
            (295, "Bash itself", "$0  $$  $?", PURPLE))
    for y, t, ex, col in srcs:
        yy = y - 10 + 30
        parts.append(card(40, yy - 32, 300, 64, col, 0.12))
        parts.append(text(60, yy - 8, t, 13, col, "start", weight="bold"))
        parts.append(code(60, yy + 16, ex, TEXT, 12, "start"))
        parts.append(curve(f"M342,{yy} C460,{yy} 470,210 560,210", col, wdt=2.5))
    parts.append(f'<circle cx="650" cy="210" r="80" fill="url(#glow)"/>')
    parts.append(card(565, 175, 290, 70, AMBER, 0.15))
    parts.append(text(710, 205, "visible inside this script", 13, AMBER_LIGHT, weight="bold"))
    parts.append(text(710, 225, "debug by asking: which source?", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Three sources feed the variables visible inside a script: your script, declared with name=value; the "
               "environment, such as $HOME, $USER and exported variables; and Bash itself, such as $0, $$ and $?. "
               "Debugging a variable starts with asking which source it came from.")


# bash_arguments.md --------------------------------------------------------------------------------------------
def round_trip():
    w, h = 900, 380
    parts = frame(w, h, "Arguments go in, an exit code comes back: the whole contract")
    parts.append(card(40, 140, 250, 80, BLUE, 0.12))
    parts.append(text(165, 166, "Caller", 13, BLUE, weight="bold"))
    parts.append(code(165, 192, "./deploy.sh production 1.4.2", TEXT, 11))
    parts.append(arrow(292, 165, 560, 165, BLUE))
    parts.append(code(426, 150, "$0  $1  $2  $#  $@", BLUE, 12, weight="bold"))
    parts.append(code(426, 186, "$1=production  $2=1.4.2  $#=2", MUTED, 10))
    parts.append(f'<circle cx="660" cy="180" r="70" fill="url(#glow)"/>')
    parts += box3d(600, 205, 120, 40, 40, "#4a5568")
    parts.append(text(668, 128, "your script runs", 12, TEXT, weight="bold"))
    parts.append(curve("M640,215 C560,300 330,300 200,226", GREEN, wdt=2.5))
    parts.append(code(420, 288, "exit 0  →  $? -eq 0: success", GREEN, 12, weight="bold"))
    parts.append(curve("M700,215 C700,350 260,350 160,226", RED, wdt=2.5))
    parts.append(code(420, 340, "exit 1+  →  $? -ne 0: failure", RED, 12, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "The script contract as a round trip. The caller runs ./deploy.sh production 1.4.2, and the script "
               "receives $0, $1, $2, $# and $@: $1 is production, $2 is 1.4.2 and $# is 2. When it finishes, exit 0 "
               "means the caller sees $? equal to 0, success; exit 1 or higher means a non-zero $?, failure.")


# bash_conditionals.md -----------------------------------------------------------------------------------------
def guard_clauses():
    w, h = 900, 340
    parts = frame(w, h, "Guard clauses: check everything up front, fail fast, then do the work")
    gates = (("Required vars set?", 200), ("Tools installed?", 390), ("Connection works?", 580))
    parts.append(card(40, 145, 100, 46, MUTED))
    parts.append(text(90, 173, "start", 12, TEXT, weight="bold"))
    prev = 142
    for t, x in gates:
        parts.append(arrow(prev, 168, x - 62, 168, GREEN))
        parts.append(f'<path d="M{x},118 L{x + 60},168 L{x},218 L{x - 60},168 Z" fill="{shade(YELLOW, -0.6)}" '
                     f'stroke="{YELLOW}" stroke-width="2"/>')
        for k, ln in enumerate(t.split(" ", 1)):
            parts.append(text(x, 164 + k * 15, ln, 11, YELLOW, weight="bold"))
        parts.append(arrow(x, 220, x, 262, RED, wdt=2.5))
        parts.append(card(x - 40, 266, 80, 32, RED, 0.15))
        parts.append(code(x, 287, "exit 1", RED, 12, weight="bold"))
        parts.append(text(x + 34, 142 if x != 580 else 142, "", 1, MUTED))
        prev = x + 62
    parts.append(arrow(prev, 168, 712, 168, GREEN))
    parts.append(card(716, 140, 140, 56, GREEN, 0.15))
    parts.append(text(786, 166, "main work", 13, GREEN, weight="bold"))
    parts.append(text(786, 184, "runs safely", 11, MUTED, italic=True))
    parts.append(text(w / 2, 322 - 4, "no: stop before anything has changed", 11, RED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Guard clauses in a script: three checks up front. Are the required variables set? Are the tools "
               "installed? Does the connection work? Any no exits with status 1 before anything has changed; only when "
               "all three pass does the main work run.")


# filesystem_hierarchy.md --------------------------------------------------------------------------------------
def fhs_map():
    w, h = 900, 640
    parts = frame(w, h, "The filesystem map: every top-level directory has one job")
    parts.append(f'<circle cx="95" cy="330" r="60" fill="url(#glow)"/>')
    parts += node(95, 330, 30, AMBER, "/", 20)
    parts.append(text(95, 388, "the root", 11, MUTED, italic=True))
    tops = (("/etc", "system configuration", BLUE, []),
            ("/var", "data that changes", YELLOW, [("/var/log", "log files"), ("/var/lib", "application state"),
                                                   ("/var/cache", "cached data")]),
            ("/usr", "installed software", GREEN, [("/usr/bin", "user programs"), ("/usr/sbin", "admin programs"),
                                                   ("/usr/local", "installed by you")]),
            ("/home", "users' home directories", TEAL, []), ("/opt", "third-party applications", PURPLE, []),
            ("/boot", "boot loader and kernel", RED, []),
            ("/proc /sys /run /dev", "virtual: made by the kernel, not on disk", "#a0aec0", []),
            ("/tmp /srv /mnt /root", "everything else", "#718096", []))
    y = 80
    for name, desc, col, kids in tops:
        dashed = name.startswith("/proc")
        parts.append(curve(f"M125,330 C200,330 200,{y + 18} 255,{y + 18}", col, wdt=2, head=False,
                           dash="5 4" if dashed else ""))
        parts.append(f'<rect x="258" y="{y}" width="230" height="36" rx="8" fill="{shade(col, -0.6)}" stroke="{col}" '
                     f'stroke-width="2"{" stroke-dasharray=\"5 4\"" if dashed else ""}/>')
        parts.append(code(270, y + 23, name, TEXT, 12, "start", weight="bold"))
        if not kids:
            parts.append(text(500, y + 23, desc, 11, MUTED, "start", italic=True))
        else:
            parts.append(text(373, y + 52, desc, 11, MUTED, italic=True))
            for k, (kn, kd) in enumerate(kids):
                ky = y + 4 + (k - 1) * 30
                parts.append(curve(f"M488,{y + 18} C520,{y + 18} 520,{ky + 14} 548,{ky + 14}", col, wdt=1.5, head=False))
                parts.append(code(552, ky + 18, kn, col, 12, "start", weight="bold"))
                parts.append(text(660, ky + 18, kd, 11, MUTED, "start", italic=True))
        y += 100 if kids else 52
    return svg(w, h, "\n".join(parts),
               "The top of the Linux filesystem tree. From the root, /: /etc holds system configuration; /var holds data "
               "that changes, including /var/log for log files, /var/lib for application state and /var/cache for "
               "cached data; /usr holds installed software, including /usr/bin for user programs, /usr/sbin for admin "
               "programs and /usr/local for software you install yourself; /home holds users' home directories; /opt "
               "holds third-party applications; /boot holds the boot loader and kernel; /proc, /sys, /run and /dev are "
               "virtual, made by the kernel rather than stored on disk; and /tmp, /srv, /mnt and /root cover the rest.")


# grep.md ------------------------------------------------------------------------------------------------------
def grep_pipeline():
    w, h = 900, 380
    parts = frame(w, h, "grep in a pipeline: each stage hands a smaller, sharper stream to the next")
    stages = (("access.log", "the file: every line", ('10.0.0.5 GET / 200 612', '10.0.0.9 GET /api 500 89',
                                                       '10.0.0.5 GET /a 200 1043', '10.0.0.7 POST /api 500 89',
                                                       '10.0.0.9 GET /x 500 89'), BLUE),
              ("grep ' 500 '", "only server errors", ('10.0.0.9 GET /api 500 89', '10.0.0.7 POST /api 500 89',
                                                      '10.0.0.9 GET /x 500 89'), YELLOW),
              ("awk '{print $1}'", "just the client IP", ("10.0.0.9", "10.0.0.7", "10.0.0.9"), TEAL),
              ("sort | uniq -c", "count per IP", ("2 10.0.0.9", "1 10.0.0.7"), GREEN))
    for i, (cmd, what, lines, col) in enumerate(stages):
        x = 40 + i * 212
        wd = 196
        parts.append(f'<rect x="{x}" y="90" width="{wd}" height="40" rx="8" fill="{shade(col, -0.5)}" stroke="{col}" '
                     f'stroke-width="2"/>')
        parts.append(code(x + wd / 2, 116, cmd, TEXT, 12, weight="bold"))
        parts.append(text(x + wd / 2, 150, what, 11, col, italic=True))
        hh = 30 + len(lines) * 22
        parts.append(card(x + 6, 168, wd - 12, hh, col, 0.06))
        for k, ln in enumerate(lines):
            parts.append(code(x + 16, 190 + k * 22, ln, TEXT, 10, "start"))
        if i < 3:
            parts.append(arrow(x + wd + 1, 110, x + 211, 110, AMBER, wdt=2.5))
    parts.append(text(w / 2, 325, "Read it left to right: 5 lines become 2 answers. On a real log, 10,000 lines can "
                      "become 3.", 12, TEXT))
    parts.append(text(w / 2, 347, "Sample lines are illustrative.", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "A pipeline in four stages, with sample data. The file access.log holds every line. grep ' 500 ' keeps "
               "only the three server errors. awk '{print $1}' keeps just the client IP of each. sort | uniq -c counts them: 2 from "
               "10.0.0.9 and 1 from 10.0.0.7. Each stage hands a smaller, sharper stream to the next. The sample lines "
               "are illustrative.")


# pipes_and_redirection.md -------------------------------------------------------------------------------------
def three_streams():
    w, h = 900, 400
    parts = frame(w, h, "Every process starts with three streams, and each can be pointed somewhere else")
    parts.append(f'<circle cx="450" cy="200" r="80" fill="url(#glow)"/>')
    parts += box3d(395, 225, 110, 40, 44, "#4a5568")
    parts.append(text(458, 182, "a command", 13, TEXT, weight="bold"))
    streams = ((160, 200, "stdin", "0", "keyboard, or a pipe", "< input.txt", BLUE, True),
               (740, 130, "stdout", "1", "screen, or a pipe", "> out.txt", GREEN, False),
               (740, 280, "stderr", "2", "screen, even when piped", "2> err.log", RED, False))
    for x, y, name, fd, default, redir, col, inbound in streams:
        parts.append(card(x - 110, y - 40, 220, 80, col, 0.12))
        parts.append(text(x, y - 16, f"{name} ({fd})", 14, col, weight="bold"))
        parts.append(text(x, y + 4, default, 11, MUTED, italic=True))
        parts.append(code(x, y + 26, redir, TEXT, 12, weight="bold"))
        if inbound:
            parts.append(arrow(x + 112, y, 388, 200, col))
        else:
            parts.append(arrow(512, 200 + (y - 200) * 0.3, x - 114, y, col))
    parts.append(code(w / 2, 360, "command < input.txt > out.txt 2> err.log", AMBER_LIGHT, 14, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A command with its three standard streams. stdin, file descriptor 0, reads from the keyboard or a pipe "
               "and can be redirected with < input.txt. stdout, 1, goes to the screen or a pipe and can be redirected "
               "with > out.txt. stderr, 2, goes to the screen even when stdout is piped, and can be redirected with "
               "2> err.log. All three at once: command < input.txt > out.txt 2> err.log.")


# processes.md -------------------------------------------------------------------------------------------------
def process_tree():
    w, h = 900, 470
    parts = frame(w, h, "Every process has a parent; follow them up and you reach PID 1")
    nodes = {"systemd": (450, 110, "systemd", "1", AMBER),
             "sshd": (250, 200, "sshd", "892", BLUE), "sess": (250, 290, "sshd-session: you@pts/0", "1220", BLUE),
             "bash": (250, 380, "bash", "1234", GREEN), "ls": (450, 420, "ls", "1235", GREEN),
             "ngm": (680, 210, "nginx master", "445", PURPLE), "ngw": (680, 330, "nginx worker", "446", PURPLE)}
    edges = (("systemd", "sshd"), ("sshd", "sess"), ("sess", "bash"), ("bash", "ls"), ("systemd", "ngm"), ("ngm", "ngw"))
    for a, b in edges:
        (x1, y1, *_), (x2, y2, *_) = nodes[a], nodes[b]
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#718096" stroke-width="2.5"/>')
    for key, (x, y, name, pid, col) in nodes.items():
        wd = max(110, len(name) * 9 + 40)
        parts.append(f'<rect x="{x - wd / 2}" y="{y - 22}" width="{wd}" height="44" rx="10" fill="{shade(col, -0.55)}" '
                     f'stroke="{col}" stroke-width="2"/>')
        parts.append(code(x, y - 2, name, TEXT, 12, weight="bold"))
        parts.append(code(x, y + 15, f"PID {pid}", col, 10))
    parts.append(text(522, 115, "ancestor of every user-space process", 12, TEXT, "start", italic=True))
    parts.append(text(62, 292, "one per login", 11, BLUE, "middle", italic=True))
    parts.append(text(120, 382, "your shell", 11, GREEN, "middle", italic=True))
    parts.append(text(560, 425, "the command you ran", 11, GREEN, "start", italic=True))
    parts.append(text(680, 374, "does the actual serving", 11, PURPLE, italic=True))
    return svg(w, h, "\n".join(parts),
               "A process tree. systemd, PID 1, is the ancestor of every user-space process. Under it, the SSH daemon sshd, "
               "PID 892, starts one session process per login, shown as sshd-session: you@pts/0; that session starts "
               "your shell, bash, "
               "PID 1234, which starts the command you ran, ls, PID 1235. Also under systemd, the nginx master, PID "
               "445, starts an nginx worker, PID 446, which does the actual serving.")


# users_and_groups.md ------------------------------------------------------------------------------------------
def service_account():
    w, h = 900, 430
    parts = frame(w, h, "A service account limits the damage: nginx can reach only what it needs")
    parts.append(f'<circle cx="80" cy="230" r="22" fill="url(#eball)"/>')
    parts.append(text(80, 272, "a request", 11, TEXT))
    parts.append(arrow(104, 230, 170, 230, AMBER))
    parts += box3d(180, 255, 150, 40, 40, shade(BLUE, -0.45))
    parts.append(text(262, 210, "nginx worker", 13, TEXT, weight="bold"))
    parts.append(code(255, 290, "runs as www-data", BLUE, 12))
    rows = ((130, "read the web files", "/var/www/html/index.html", "root:www-data 640", "allowed: through its group", GREEN),
            (230, "read app secrets", "/etc/myapp/secrets", "root:root 600", "denied", RED),
            (330, "write its own config", "/etc/nginx/nginx.conf", "root:root 644", "denied: 644 lets it read, not write",
             RED))
    for y, what, path, own, verdict, col in rows:
        parts.append(curve(f"M335,230 C400,230 400,{y} 460,{y}", col, wdt=2.5))
        parts.append(text(475, y - 26, what, 11, MUTED, "start", italic=True))
        parts.append(f'<rect x="465" y="{y - 20}" width="390" height="40" rx="8" fill="{shade(col, -0.65)}" '
                     f'stroke="{col}" stroke-width="2"/>')
        parts.append(code(478, y + 5, path, TEXT, 12, "start", weight="bold"))
        parts.append(code(842, y + 5, own, MUTED, 11, "end"))
        parts.append(text(855, y + 38, verdict, 11, col, "end", weight="bold"))
    parts.append(text(w / 2, 410, "If nginx is compromised, the attacker inherits www-data, not root.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "A request reaches an nginx worker running as the service account www-data. Reading the web files in "
               "/var/www/html/index.html, root:www-data with mode 640, is allowed through its group, though it cannot change the file. Reading the app secrets in /etc/myapp/secrets, root:root "
               "with mode 600, is denied. Writing its own config, /etc/nginx/nginx.conf, root:root with mode 644, is "
               "denied: 644 lets it read the file but not write it. If nginx is compromised, the attacker inherits "
               "www-data, not root.")


FIGURES = {
    "command_line_fundamentals": {"anatomy.svg": anatomy},
    "essentials_overview": {"route.svg": essentials_route},
    "command_line_overview": {"route.svg": command_line_route},
    "file_permissions": {"tools.svg": permissions_tools},
    "finding_files": {"choose_tool.svg": finding_tool},
    "finding_help": {"choose_source.svg": help_source},
    "bash_loops": {"for_or_while.svg": loop_choice},
    "bash_first_script": {"where_to_store.svg": script_home},
    "bash_functions": {"return_values.svg": return_values},
    "bash_variables": {"three_sources.svg": variable_sources},
    "bash_arguments": {"round_trip.svg": round_trip},
    "bash_conditionals": {"guard_clauses.svg": guard_clauses},
    "filesystem_hierarchy": {"map.svg": fhs_map},
    "grep": {"pipeline.svg": grep_pipeline},
    "pipes_and_redirection": {"three_streams.svg": three_streams},
    "processes": {"tree.svg": process_tree},
    "users_and_groups": {"service_account.svg": service_account},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
