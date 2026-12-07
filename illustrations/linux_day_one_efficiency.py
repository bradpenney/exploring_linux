#!/usr/bin/env python3
"""Figures for the published Day One and Efficiency articles.

Every command and path is the one the article teaches:

- day_one/orientation.md: whoami, id; hostname, /etc/os-release; free -h,
  df -h /, uptime; w.
- day_one/permissions.md: root (uid 0), a regular user with sudo, a regular
  user; and the enterprise access-request flow.
- day_one/reading_logs.md: journalctl -u, -p err, --since/--until; flat files
  with tail and grep, looping until a pattern appears.
- day_one/safe_exploration.md: the read-only commands vs the article's own
  "Dangerous Commands" table.
- efficiency/memory_swap_oom.md: reclaim cache, then swap (vm.swappiness),
  then the OOM killer choosing by oom_score.
- efficiency/namespaces_cgroups.md: what a process can see, use and do.
- efficiency/capabilities.md: Bounding ⊇ Permitted ⊇ Effective; Inheritable and
  Ambient sit outside the containment. Example capabilities are ones the
  article names.

Usage:
    python3 illustrations/linux_day_one_efficiency.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, code, curve  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


def orientation():
    w, h = 900, 470
    parts = frame(w, h, "First minutes on a new server: four questions, all answered read-only")
    cx, cy = 450, 260
    qs = ((200, 140, "1 · Who am I?", ("whoami", "id"), "your user, your groups"),
          (700, 140, "2 · What is this box?", ("hostname", "cat /etc/os-release"), "name and distribution"),
          (200, 370, "3 · How healthy is it?", ("free -h", "df -h /", "uptime"), "memory, disk, load"),
          (700, 370, "4 · Who else is here?", ("w",), "other sessions, and what they run"))
    for x, y, q, cmds, note in qs:
        hh = 52 + len(cmds) * 20
        ex = x + 130 if x < cx else x - 130
        ey = y + hh / 2 if y < cy else y - hh / 2
        parts.append(curve(f"M{cx},{cy} L{ex},{ey}", GREEN, dash="6 5", wdt=2, head=False))
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="70" fill="url(#glow)"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="url(#vball)"/>')
    parts.append(text(cx, cy + 58, "you, just logged in", 12, AMBER_LIGHT, weight="bold"))
    for x, y, q, cmds, note in qs:
        hh = 52 + len(cmds) * 20
        parts.append(card(x - 130, y - hh / 2, 260, hh, GREEN, 0.1))
        parts.append(text(x, y - hh / 2 + 22, q, 13, GREEN, weight="bold"))
        for k, c in enumerate(cmds):
            parts.append(code(x, y - hh / 2 + 44 + k * 20, c, TEXT, 12))
        ny = y + hh / 2 + 18 if y < cy else y - hh / 2 - 10
        parts.append(text(x, ny if y < cy else y + hh / 2 + 18, note, 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Four questions to answer in your first minutes on a new server, all with read-only commands. 1, who "
               "am I: whoami and id show your user and groups. 2, what is this box: hostname and cat /etc/os-release "
               "show its name and distribution. 3, how healthy is it: free -h, df -h / and uptime show memory, disk "
               "and load. 4, who else is here: w shows other sessions and what they are running.")


def permission_levels():
    w, h = 900, 440
    parts = frame(w, h, "Three levels of power on a Linux box, and the risk rises with each")
    steps = ((90, 60, "Regular user", "$", "your own files only:", "the safest default", GREEN),
             (320, 130, "Regular user + sudo", "sudo", "root for one command,", "after you authenticate", YELLOW),
             (550, 200, "root (uid 0)", "#", "no restrictions:", "can change, or break, anything", RED))
    base = 360
    for x, hh, t, prompt, n1, n2, col in steps:
        parts += box3d(x, base, 200, 50, hh, shade(col, -0.45))
        parts.append(text(x + 100, base - hh - 62, t, 14, TEXT, weight="bold"))
        parts.append(code(x + 100, base - hh - 40, f"prompt: {prompt}", col, 12))
        parts.append(text(x + 100, base + 28, n1, 11, col, italic=True))
        parts.append(text(x + 100, base + 44, n2, 11, col, italic=True))
    parts.append(arrow(840, 400, 840, 110, RED, wdt=2.5))
    parts.append(text(828, 255, "power and risk", 11, MUTED, "end", italic=True))
    return svg(w, h, "\n".join(parts),
               "Three steps of increasing power. A regular user, with a $ prompt, can touch only their own files: the "
               "safest default. A regular user with sudo becomes root for one command, after authenticating. root, "
               "uid 0, with a # prompt, has no restrictions and can change or break anything. Power and risk rise "
               "together.")


def access_request():
    w, h = 900, 300
    parts = frame(w, h, "Enterprise access: every gate leaves a record")
    steps = (("Request", "ticket: ServiceNow, Jira", BLUE), ("Justify", "business reason, server list", BLUE),
             ("Manager", "approves", YELLOW), ("Security", "validates", YELLOW),
             ("Granted", "limited scope, time-limited", GREEN), ("Monitored", "every action logged", PURPLE))
    for i, (t, note, col) in enumerate(steps):
        x = 90 + i * 144
        parts.append(f'<circle cx="{x}" cy="150" r="30" fill="{shade(col, -0.45)}" stroke="{col}" stroke-width="3"/>')
        parts.append(f'<circle cx="{x}" cy="150" r="30" fill="url(#gloss)"/>')
        parts.append(code(x, 156, str(i + 1), TEXT, 15, weight="bold"))
        parts.append(text(x, 204, t, 13, col, weight="bold"))
        parts.append(text(x, 222, note, 10, MUTED, italic=True))
        if i < 5:
            parts.append(arrow(x + 33, 150, x + 108, 150, "#718096", wdt=2))
    parts.append(text(w / 2, 265, "Slow on purpose: two approvals before access, an audit trail after.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The enterprise access process in six steps: submit a request in a ticketing system such as ServiceNow "
               "or Jira; justify it with a business reason and server list; your manager approves; the security team "
               "validates; access is granted, limited in scope and time; and every action is logged and auditable. "
               "Slow on purpose: two approvals before access, an audit trail after.")


def investigation():
    w, h = 900, 500
    parts = frame(w, h, "Investigating with logs: narrow the haystack until the pattern shows")
    parts.append(card(40, 85, 200, 50, RED, 0.15))
    parts.append(text(140, 115, "Something is broken", 13, RED, weight="bold"))
    boxes = ((140, 200, "journalctl -u nginx", "the service's own logs"), (140, 290, "journalctl -p err", "errors only"))
    parts.append(arrow(140, 137, 140, 172, AMBER))
    for x, y, c, n in boxes:
        parts.append(card(x - 110, y - 26, 220, 52, BLUE, 0.12))
        parts.append(code(x, y - 2, c, TEXT, 12, weight="bold"))
        parts.append(text(x, y + 16, n, 11, MUTED, italic=True))
    parts.append(arrow(140, 318, 140, 352, AMBER))
    # decision
    parts.append(f'<path d="M140,355 L230,400 L140,445 L50,400 Z" fill="{shade(YELLOW, -0.6)}" stroke="{YELLOW}" stroke-width="2"/>')
    parts.append(text(140, 397, "Pattern", 12, YELLOW, weight="bold"))
    parts.append(text(140, 413, "found?", 12, YELLOW, weight="bold"))
    # no branch -> flat files -> grep -> back
    parts.append(arrow(232, 400, 330, 400, RED))
    parts.append(text(280, 390, "no", 11, RED, weight="bold"))
    parts.append(card(335, 375, 210, 52, PURPLE, 0.12))
    parts.append(code(440, 397, "tail /var/log/app/", TEXT, 12, weight="bold"))
    parts.append(text(440, 415, "the flat-file logs", 11, MUTED, italic=True))
    parts.append(arrow(440, 372, 440, 318, PURPLE))
    parts.append(card(335, 262, 210, 52, PURPLE, 0.12))
    parts.append(code(440, 284, "grep -i error logfile", TEXT, 12, weight="bold"))
    parts.append(text(440, 302, "search inside them", 11, MUTED, italic=True))
    parts.append(curve("M440,260 C440,200 300,250 220,385", PURPLE, dash="6 5", wdt=2.5))
    parts.append(text(330, 225, "look again", 11, PURPLE, italic=True))
    # yes branch
    parts.append(curve("M140,447 C140,475 600,480 640,300", GREEN, wdt=3))
    parts.append(text(380, 470, "yes", 11, GREEN, weight="bold"))
    parts.append(card(570, 240, 260, 56, GREEN, 0.12))
    parts.append(code(700, 263, "journalctl --since … --until …", TEXT, 11, weight="bold"))
    parts.append(text(700, 283, "narrow to the moment it broke", 11, MUTED, italic=True))
    parts.append(arrow(700, 238, 700, 178, GREEN))
    parts.append(f'<circle cx="700" cy="135" r="52" fill="url(#glow)"/>')
    parts.append(card(600, 112, 200, 46, GREEN, 0.2))
    parts.append(text(700, 140, "Root cause", 14, GREEN, weight="bold"))
    parts.append(text(700, 465 - 0, "", 1, MUTED))
    return svg(w, h, "\n".join(parts),
               "Investigating with logs. Something is broken: start with the service's own logs, journalctl -u nginx, "
               "then errors only, journalctl -p err. If a pattern shows, narrow to the moment it broke with journalctl "
               "--since and --until, and find the root cause. If not, check the flat-file logs with tail /var/log/app/, "
               "search inside them with grep -i error, and look again.")


def read_only_zone():
    w, h = 900, 430
    parts = frame(w, h, "Exploring is safe as long as you stay inside the read-only zone")
    parts.append(f'<rect x="40" y="80" width="520" height="320" rx="16" fill="{GREEN}" fill-opacity="0.08" '
                 f'stroke="{GREEN}" stroke-width="2.5"/>')
    parts.append(text(60, 104, "Read-only: changes nothing", 14, GREEN, "start", weight="bold"))
    groups = (("Look at directories", ("ls -la", "tree -L 2"), 150, BLUE),
              ("Read files", ("cat", "less", "head", "tail"), 245, TEAL),
              ("Watch a log live", ("tail -f",), 340, PURPLE))
    for t, cmds, y, col in groups:
        parts.append(text(70, y, t, 13, col, "start", weight="bold"))
        for k, c in enumerate(cmds):
            x = 80 + k * 115
            parts.append(f'<rect x="{x - 10}" y="{y + 12}" width="100" height="32" rx="16" fill="{shade(col, -0.55)}" '
                         f'stroke="{col}"/>')
            parts.append(code(x + 40, y + 33, c, TEXT, 12, weight="bold"))
    parts.append(f'<rect x="590" y="80" width="270" height="320" rx="16" fill="{RED}" fill-opacity="0.06" '
                 f'stroke="{RED}" stroke-width="2" stroke-dasharray="7 5"/>')
    parts.append(text(610, 104, "Changes things: not yet", 14, RED, "start", weight="bold"))
    danger = ("rm", "mv", "cp", "chmod / chown", "systemctl restart", "vim / nano", "> and >>", "sudo anything")
    for k, c in enumerate(danger):
        parts.append(code(615, 140 + k * 31, c, RED if c.startswith(("rm", "sudo", "systemctl")) else TEXT, 12, "start"))
    return svg(w, h, "\n".join(parts),
               "Two zones. Inside the read-only zone, which changes nothing: look at directories with ls -la and tree "
               "-L 2; read files with cat, less, head and tail; watch a log live with tail -f. Outside it, commands "
               "that change things and wait for later: rm, mv, cp, chmod and chown, systemctl restart, the vim and "
               "nano editors, the > and >> redirects, and sudo anything.")


def oom_ladder():
    w, h = 900, 420
    parts = frame(w, h, "Under memory pressure the kernel escalates, cheapest first")
    parts.append(card(40, 290, 160, 60, AMBER, 0.15))
    parts.append(text(120, 316, "A process needs", 12, AMBER_LIGHT, weight="bold"))
    parts.append(text(120, 334, "more RAM", 12, AMBER_LIGHT, weight="bold"))
    steps = (("1 · Drop clean page cache", ("re-read from disk later:", "nearly free"), GREEN),
             ("2 · Swap out anonymous pages", ("slower; how eagerly is", "set by vm.swappiness"), YELLOW),
             ("3 · OOM killer", ("kills the process with", "the highest oom_score"), RED))
    for i, (t, notes, col) in enumerate(steps):
        x, y = 230 + i * 220, 280 - i * 95
        parts.append(card(x, y, 200, 80, col, 0.15))
        parts.append(text(x + 100, y + 24, t, 12, col, weight="bold"))
        for k, n in enumerate(notes):
            parts.append(text(x + 100, y + 46 + k * 16, n, 11, TEXT if k == 0 else MUTED, italic=True))
        if i < 2:
            parts.append(curve(f"M{x + 150},{y - 2} C{x + 150},{y - 50} {x + 190},{y - 55} {x + 216},{y - 55}", col, wdt=2.5))
            parts.append(text(x + 160, y - 50, "not enough", 11, col, "end", italic=True))
    parts.append(arrow(202, 320, 226, 320, AMBER))
    parts.append(text(w / 2, 396, "The OOM kill is a decision, not a crash: the kernel chose your process so the system survives.",
                      11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "When a process needs more RAM, the kernel escalates, cheapest first. 1, drop clean page cache, which "
               "can be re-read from disk later, nearly free. If that is not enough, 2, swap out anonymous pages, slower, "
               "with the eagerness set by vm.swappiness. If that is still not enough, 3, the OOM killer kills the process "
               "with the highest oom_score. The kill is a decision, not a crash.")


def three_lenses():
    w, h = 900, 430
    parts = frame(w, h, "Three separate controls on one process: what it sees, uses, and may do")
    cx, cy = 450, 230
    for ex, ey, col in ((280, 170, BLUE), (620, 170, GREEN), (450, 330, PURPLE)):
        parts.append(curve(f"M{cx},{cy} L{ex},{ey}", col, dash="6 5", wdt=2, head=False))
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="70" fill="url(#glow)"/>')
    parts += box3d(cx - 35, cy + 20, 70, 34, 40, "#4a5568", shadow=False)
    parts.append(text(cx + 60, cy + 30, "a process", 13, TEXT, "start", weight="bold"))
    for x, t, q, lines, col in ((160, "Namespaces", "what it can SEE", ("its own PID tree, filesystem,", "network, hostname"), BLUE),
                                (740, "cgroups", "how much it can USE", ("capped CPU, memory,", "process count, I/O"), GREEN)):
        parts.append(card(x - 120, 120, 240, 100, col, 0.12))
        parts.append(text(x, 144, t, 14, col, weight="bold"))
        parts.append(text(x, 164, q, 11, TEXT, weight="bold"))
        for k, ln in enumerate(lines):
            parts.append(text(x, 184 + k * 16, ln, 11, MUTED, italic=True))
    parts.append(card(240, 330, 420, 66, PURPLE, 0.12))
    parts.append(text(450, 356, "Capabilities: what it may DO", 14, PURPLE, weight="bold"))
    parts.append(text(450, 378, "least privilege, not all-or-nothing root", 11, MUTED, italic=True))
    parts.append(text(w / 2, 86, "Containers are these three, configured together.", 12, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Three separate controls on one process. Namespaces decide what it can see: its own PID tree, "
               "filesystem, network and hostname. cgroups decide how much it can use: capped CPU, memory, process "
               "count and I/O. Capabilities decide what it may do: least privilege instead of all-or-nothing root. "
               "Containers are these three, configured together.")


def capability_sets():
    w, h = 900, 480
    parts = frame(w, h, "Each capability set is a ceiling on the next: it can shrink, never grow")
    rings = ((60, 85, 560, 360, "Bounding", "the fixed ceiling for this process and all it starts", "#718096"),
             (110, 150, 460, 245, "Permitted", "what this process is allowed to use", BLUE),
             (160, 215, 360, 155, "Effective", "active right now: what the kernel checks", GREEN))
    for x, y, ww, hh, t, note, col in rings:
        parts.append(f'<rect x="{x}" y="{y}" width="{ww}" height="{hh}" rx="18" fill="{col}" fill-opacity="0.1" '
                     f'stroke="{col}" stroke-width="2.5"/>')
        parts.append(text(x + 18, y + 24, t, 14, col, "start", weight="bold"))
        parts.append(text(x + 18, y + 42, note, 11, MUTED, "start", italic=True))
    caps = (("CAP_NET_BIND_SERVICE", 340, 300, GREEN), ("CAP_KILL", 260, 340, BLUE), ("CAP_SETUID", 430, 360, BLUE),
            ("CAP_SYS_TIME", 230, 422, "#718096"), ("CAP_NET_RAW", 470, 422, "#718096"))
    for c, x, y, col in caps:
        parts.append(code(x, y, c, col, 11, weight="bold"))
    parts.append(f'<rect x="650" y="150" width="210" height="150" rx="14" fill="none" stroke="{PURPLE}" '
                 f'stroke-dasharray="6 5"/>')
    parts.append(text(755, 176, "Inheritable, Ambient", 13, PURPLE, weight="bold"))
    parts.append(text(755, 198, "carry capabilities", 11, MUTED, italic=True))
    parts.append(text(755, 214, "across exec;", 11, MUTED, italic=True))
    parts.append(text(755, 230, "outside this nesting", 11, MUTED, italic=True))
    parts.append(text(w / 2, 466, "A capability missing from an outer box can never appear in an inner one.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "Three nested capability sets. Bounding, the fixed ceiling for the process and everything it starts, "
               "contains Permitted, what the process is allowed to use, which contains Effective, what is active right "
               "now and what the kernel checks. Example capabilities sit at each level: CAP_NET_BIND_SERVICE in "
               "Effective; CAP_KILL and CAP_SETUID in Permitted; CAP_SYS_TIME and CAP_NET_RAW only in Bounding. "
               "Inheritable and Ambient, which carry capabilities across exec, sit outside the nesting. A capability "
               "missing from an outer box can never appear in an inner one.")


FIGURES = {
    "orientation": {"four_questions.svg": orientation},
    "permissions": {"levels.svg": permission_levels, "access_request.svg": access_request},
    "reading_logs": {"investigation.svg": investigation},
    "safe_exploration": {"read_only_zone.svg": read_only_zone},
    "memory_swap_oom": {"escalation.svg": oom_ladder},
    "namespaces_cgroups": {"three_lenses.svg": three_lenses},
    "capabilities": {"nested_sets.svg": capability_sets},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
