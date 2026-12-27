"""The public Swift API of iOS and macOS, read from the text of a framework (check_api.py).

Three readings, as none sees everything:

  swift-api-digester, its API mode   what a source file no longer compiles against.
  swift-api-digester, its ABI mode   what a built app no longer finds: a completion handler that gets
                                     @MainActor or @Sendable is in this one only.
  the swiftinterface itself          what both leave out: the labels and the types of an enum case, a function
                                     that gets a global actor, and one that needs a newer OS.

The digester writes an almost empty file and says success when it cannot load a module, so its error output has
to be empty, and every type of the swiftinterface has to be in what it wrote.

What no reading can see: the raw values of an enumeration and the values of constants are not in a
swiftinterface. check_api.py says so, and a person looks at them.
"""

import atexit
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from api_common import ADDED, BREAKING, CHANGED, NEW, REMOVED, Change, Surface, balanced_end, split_top

UNSEEN = "the raw values of enumerations and the values of constants are not in a swiftinterface: look at them by hand"
TARGET = re.compile(r"^// swift-module-flags: .*-target (\S+)", re.M)
COMPILER = re.compile(r"^// swift-compiler-version: .*?Swift version (\S+)", re.M)
KEYWORDS = "class|struct|enum|protocol|extension|actor|func|var|let|init|case|typealias|subscript|associatedtype|deinit"
DECLARATION = re.compile(rf"^((?:@[\w.]+(?:\((?:[^()\"]|\"(?:[^\"\\]|\\.)*\"|\([^()]*\))*\))?\s+|(?:[a-z_]+(?:\([\w ]+\))?\s+))*?)({KEYWORDS})\b[?!]?\s*(.*)$")
ACCESSOR = re.compile(r"^(?:(?:@[\w.]+|mutating|nonmutating|__consuming|borrowing|consuming)\s+)*(?:get|set|_read|_modify|read|modify|willSet|didSet)\b[\w\s()]*(?:\{.*)?$")
ATTRIBUTE = re.compile(r"^(?:@[\w.]+(?:\((?:[^()\"]|\"(?:[^\"\\]|\\.)*\"|\([^()]*\))*\))?\s*)+$")
ACTOR = re.compile(r"@(?:[\w]+\.)*\w*Actor\b")
# The modules of the SDK, built once from their own interfaces: minutes the first time, seconds after it.
MODULE_CACHE = Path(__file__).resolve().parents[2] / "build" / "api-module-cache"
SCRATCH = {}


def scratch():
    """A folder for the dumps of this run."""
    if "folder" not in SCRATCH:
        SCRATCH["folder"] = Path(tempfile.mkdtemp(prefix="ntk-api-"))
        atexit.register(shutil.rmtree, SCRATCH["folder"], ignore_errors=True)
        SCRATCH["count"] = itertools.count()
    return SCRATCH["folder"]


def forget_old(modules):
    """The cache also keeps the frameworks of each run, under the path of that run: yesterday's are of no use."""
    for module in modules:
        for path in MODULE_CACHE.rglob(f"{module}-*"):
            try:
                if path.stat().st_mtime < time.time() - 24 * 60 * 60:
                    path.unlink()
            except OSError:
                pass  # another run took it away first


def run(*arguments):
    return subprocess.run(["xcrun", *map(str, arguments)], capture_output=True, text=True, check=False)


def sdk_of(target):
    name = "macosx" if "macos" in target else "iphonesimulator" if target.endswith("simulator") else "iphoneos"
    if name not in SCRATCH:
        SCRATCH[name] = run("--sdk", name, "--show-sdk-path").stdout.strip()
    return SCRATCH[name]


# ---------------------------------------------------------------------------
# The swiftinterface as text
# ---------------------------------------------------------------------------

def labels(parameters):
    """(name, _:label:) and the types of a parameter list, without the names only its body uses and the defaults."""
    names, types = "", []
    for parameter in split_top(parameters):
        head, _, rest = parameter.partition(":")
        words = re.sub(r"@[\w.]+(?:\([^()]*\))?\s+", "", head).split()
        names += (words[0].strip("`") if words else "_") + ":"
        types.append(re.split(r"\s=\s", rest, maxsplit=1)[0].strip())  # a default is not part of which function it is
    return names, types


def restrictions(attributes, platform):
    """What the @available of a declaration ask of a caller on platform: {what: from which version, or True}."""
    found = {}
    for one in attributes:
        parts = split_top(one)
        named = re.match(r"^(\*|[A-Za-z]\w*)$", parts[0]) if len(parts) > 1 else None
        if named and any(re.match(r"(?:introduced|deprecated|obsoleted|unavailable|noasync|message|renamed)\b", part) for part in parts[1:]):
            of = [(parts[0], part) for part in parts[1:]]
        else:  # the short form: macOS 26, iOS 18, *
            of = [(part.split()[0], f"introduced: {part.split()[1]}") for part in parts if len(part.split()) == 2]
        for where, part in of:
            word, _, value = part.partition(":")
            if word in ("deprecated", "message", "renamed"):
                continue
            if platform and where not in ("*", "swift", "_PackageDescription", platform, platform + "ApplicationExtension"):
                continue
            key = f"{word} on {where}"
            found[key] = max(found.get(key, ()), number(value)) if value.strip() else True
    return found


class Interface:
    """The declarations of a swiftinterface: name(labels:) with its types -> what the digester does not compare."""

    def __init__(self, text, module, problems):
        self.module, self.problems = module, problems
        self.declared, self.deprecated, self.types = {}, set(), set()
        target = TARGET.search(text)
        system = target.group(1).split("-")[2] if target else ""
        self.platform = "macOS" if system.startswith("macos") else "iOS" if system.startswith("ios") else ""
        self.least = number(system)
        scopes, waiting, protocols, conditions = [], "", set(), 0
        for line in (raw.strip() for raw in text.splitlines()):
            if not line or line.startswith(("//", "import ", "@_exported import ", "@_spi")):
                continue
            if line.startswith("#"):
                conditions += line.startswith("#if") - line.startswith("#endif")
                continue
            if line == "}":
                if not scopes:
                    problems.append("a '}' closes nothing")
                    return
                scopes.pop()
                continue
            opens = line.endswith("{")
            if scopes and scopes[-1] is None:
                if opens:
                    scopes.append(None)  # inside a property: its accessors, which the digester compares
                continue
            if ATTRIBUTE.match(line):
                waiting += line + " "
                continue
            match = DECLARATION.match(waiting + line)
            waiting = ""
            if not match:
                if not ACCESSOR.match(line):
                    problems.append(f"cannot read '{line[:90]}'")
                if opens:
                    scopes.append(None)
                continue
            before, keyword, rest = match.groups()
            owner = next((scope for scope in reversed(scopes) if scope), "")
            name = self.declaration(before, keyword, rest, owner, owner in protocols)
            if keyword == "protocol":
                protocols.add(name)
            if opens:
                scopes.append(name if keyword in ("class", "struct", "enum", "protocol", "extension", "actor") else None)
        if scopes or conditions:
            problems.append("it ends inside a declaration")
        # An overload that is marked by itself, for the day it goes away by itself.
        self.deprecated |= {full_name(key) for key, about in self.declared.items() if about["marked"] and self.overloads(key[0]) > 1}

    def overloads(self, name):
        return sum(key[0] == name for key in self.declared)

    def declaration(self, before, keyword, rest, owner, in_protocol):
        prefix = owner + "." if owner else ""
        if keyword == "case":
            for case in split_top(rest):
                named, _, payload = case.partition("(")
                self.add(prefix + named.strip("` "), (), before, f"({payload}" if payload else "", False)
            return None
        if keyword == "extension":
            return re.match(r"[\w.`]+", rest).group(0).removeprefix(self.module + ".")
        if keyword in ("func", "init", "subscript"):
            opening = rest.index("(")
            head = rest[:opening].split("<")[0].strip() if keyword == "func" and not re.match(r"^[<=>!+\-*/&|^~?]", rest) else rest[:opening].strip()
            names, types = labels(rest[opening + 1:balanced_end(rest, opening) - 1])
            name = f"{prefix}{head.strip('`') if keyword == 'func' else keyword}({names})"
            self.add(name, tuple(types), before, "", in_protocol or " open " in f" {before}")
            return name
        found = re.match(r"[\w`]+", rest)
        if keyword == "deinit" or found is None:
            return None
        name = prefix + found.group(0).strip("`")
        if keyword in ("class", "struct", "enum", "protocol", "actor"):
            self.types.add(name)
        self.add(name, (), before, "", in_protocol or " open " in f" {before}")
        return name

    def add(self, name, types, before, payload, implemented):
        available = re.findall(r"@available\(((?:[^()\"]|\"(?:[^\"\\]|\\.)*\")*)\)", before)
        # A name is deprecated when all of its overloads are.
        if any("deprecated" in one for one in available):
            if name not in {key[0] for key in self.declared}:
                self.deprecated.add(name)
        else:
            self.deprecated.discard(name)
        needs = {what: since for what, since in restrictions(available, self.platform).items()
                 if since is True or not (what == f"introduced on {self.platform}" and since <= self.least)}
        self.declared[(name, types)] = {"actor": " ".join(ACTOR.findall(before)), "needs": needs, "payload": payload, "implemented": implemented,
                                        "marked": any("deprecated" in one for one in available)}

    @staticmethod
    def compare(old, new):
        changes = []
        for key, before in old.declared.items():
            name, after = key[0], new.declared.get(key)
            if after is None:
                # Its types are not the same. The digester says so, but not of every part of a type; and what else
                # changed with them is looked at all the same, when it is clear which one it became.
                left = [one for one in old.declared if one[0] == name and one not in new.declared]
                fresh = [one for one in new.declared if one[0] == name and one not in old.declared]
                if len(left) != 1 or len(fresh) != 1:
                    continue
                after = new.declared[fresh[0]]
                changes.append(Change(BREAKING, CHANGED, name, f"({', '.join(key[1])}) -> ({', '.join(fresh[0][1])})"))
            if before["payload"] != after["payload"]:
                changes.append(Change(BREAKING, CHANGED, name, f"case{before['payload']} -> case{after['payload']}"))
            if before["actor"] != after["actor"] and (after["actor"] or before["implemented"]):
                changes.append(Change(BREAKING, CHANGED, name, f"isolated to {after['actor'] or 'no actor'} now"))
            narrower = [what for what in after["needs"] if asks_more(what, before["needs"].get(what), after["needs"][what])]
            if narrower:
                gone = any(what.startswith(("unavailable", "obsoleted")) for what in narrower)
                said = ", ".join(what if after["needs"][what] is True else f"{what}: {'.'.join(map(str, after['needs'][what]))}" for what in narrower)
                changes.append(Change(BREAKING, REMOVED if gone else CHANGED, name, f"now {said}"))
            elif before["needs"] != after["needs"]:
                changes.append(Change(ADDED, NEW, name, "it can be used on more versions"))
        return changes


def asks_more(what, before, after):
    """Whether a caller that could use a declaration may not be able to now. before is None without such a restriction."""
    if before is None:
        return True
    if before is True or after is True:
        return before != after
    return after < before if what.startswith("obsoleted") else after > before


def full_name(key):
    """The name of one overload: with its types."""
    return f"{key[0]}({', '.join(key[1])})"


# ---------------------------------------------------------------------------
# The digester
# ---------------------------------------------------------------------------

class Slice:
    """One swiftinterface: one architecture of one framework."""

    def __init__(self, framework, interface):
        self.problems = []
        self.framework, self.module = framework, framework.stem
        text = interface.read_text(encoding="utf-8")
        target = TARGET.search(text)
        self.target = target.group(1) if target else ""
        compiler = COMPILER.search(text)
        self.compiler = compiler.group(1) if compiler else ""
        if not self.target or not self.compiler:
            self.problems.append("no target or no compiler in the swiftinterface")
        self.interface = Interface(text, self.module, self.problems)
        self.dumps = {}

    def dump(self, mode):
        path = scratch() / f"{next(SCRATCH['count'])}-{mode}.json"
        done = run("swift-api-digester", "-dump-sdk", "-module", self.module, "-F", self.framework.parent, "-sdk", sdk_of(self.target),
                   "-target", self.target, "-module-cache-path", MODULE_CACHE, "-avoid-location", "-swift-only",
                   *(["-abi"] if mode == "abi" else []), "-o", path)
        if done.returncode != 0 or done.stderr.strip():
            return f"swift-api-digester: {(done.stderr.strip().splitlines() or ['failed'])[0][:160]}"
        try:
            tree = json.loads(path.read_text(encoding="utf-8"))["ABIRoot"]
        except (OSError, ValueError, KeyError):
            return "swift-api-digester wrote nothing that can be read"
        found = set()

        def types_in(node, owner):
            for child in node.get("children", []):
                if child.get("kind") == "TypeDecl":
                    name = owner + child["name"]
                    found.add(name)
                    types_in(child, name + ".")
        types_in(tree, "")
        missing = sorted(self.interface.types - found)
        if missing:
            return f"swift-api-digester did not read {', '.join(missing[:3])}" + (f" and {len(missing) - 3} more" if len(missing) > 3 else "")
        self.dumps[mode] = path
        return None


def number(version):
    return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


def diagnose(old, new, mode):
    done = run("swift-api-digester", "-diagnose-sdk", "-input-paths", old.dumps[mode], "-input-paths", new.dumps[mode],
               *(["-abi"] if mode == "abi" else []))
    if done.returncode != 0:
        raise ValueError(f"swift-api-digester cannot compare: {(done.stderr.strip().splitlines() or ['failed'])[0][:160]}")
    return [line for line in (done.stdout + done.stderr).splitlines() if line.strip() and not line.startswith("/*")]


def read(folder):
    """The Swift API of the frameworks in folder: <slice>/<Module>.framework, as text."""
    surface, folder = Surface(), Path(folder)
    scratch()
    surface.slices = {}
    # What is built from the tree is one architecture of what a distributable has.
    surface.partial = (folder / "built").is_dir()
    for interface in sorted(folder.glob("*/*.framework/Modules/*.swiftmodule/*.swiftinterface")):
        if interface.name.endswith(".private.swiftinterface"):
            continue
        framework = interface.parents[2]
        one = Slice(framework, interface)
        name = interface.stem
        surface.slices[name] = one
        surface.problems += [f"{name}: {problem}" for problem in one.problems]
        for key in one.interface.declared:
            surface.items[(name, *key)] = ""
        surface.deprecated |= one.interface.deprecated
    if not surface.slices:
        surface.problems.append("no swiftinterface to read")
    if surface.problems:
        return surface
    MODULE_CACHE.mkdir(parents=True, exist_ok=True)
    forget_old({one.module for one in surface.slices.values()})
    jobs = [(name, one, mode) for name, one in surface.slices.items() for mode in ("api", "abi")]
    with ThreadPoolExecutor(max(2, min(6, (os.cpu_count() or 4) // 2))) as pool:
        for (name, _, _), problem in zip(jobs, pool.map(lambda job: job[1].dump(job[2]), jobs)):
            if problem:
                surface.problems.append(f"{name}: {problem}")
    return surface


LINE = re.compile(r"^(\w+) (\S+) (.*)$")


def understand(line, stays):
    """One line of the digester as a Change, breaking. stays: the names that have as many overloads as before, or more."""
    match = LINE.match(line)
    if not match:
        return Change(BREAKING, CHANGED, line)
    kind, name, said = match.groups()
    if kind == "Accessor":
        return Change(BREAKING, CHANGED, name.rsplit(".", 1)[0], f"{name.rsplit('.', 1)[1]} {said}")
    if "mangled name changing" in said:
        return Change(BREAKING, CHANGED, name, "a built app no longer finds it: its type is not the same")
    if said == "has been removed" or said.startswith("has been renamed to"):
        # Its labels are part of its name: the one with the old labels could have stayed, and been deprecated.
        return Change(BREAKING, CHANGED if name in stays else REMOVED, name, "" if said == "has been removed" else said)
    return Change(BREAKING, CHANGED, name, said)


def compare(old, new):
    """The changes of every slice both have, each said once."""
    found, added, lost = {}, {}, {}
    changes = []
    for name in sorted(set(old.slices) - set(new.slices)):
        if not new.partial:
            changes.append(Change(BREAKING, REMOVED, name, "the framework has no such architecture"))
    changes += [Change(ADDED, NEW, name, "an architecture") for name in sorted(set(new.slices) - set(old.slices))]
    for name in sorted(set(old.slices) & set(new.slices)):
        before, after = old.slices[name], new.slices[name]
        texts = before.interface, after.interface
        stays = {key[0] for key in texts[0].declared if texts[1].overloads(key[0]) >= texts[0].overloads(key[0])}
        for mode in ("api", "abi"):
            for line in diagnose(before, after, mode):
                if line.endswith("is a new API without '@available'"):
                    continue
                change = understand(line, stays)
                found.setdefault(change.name, []).append(change)
        for change in Interface.compare(*texts):
            if change.level == BREAKING:
                found.setdefault(change.name, []).append(change)
            else:
                added.setdefault(change.name, change.detail)
        # Overloads that are gone while others stay: each by its own name, unless the mark is of all of them.
        for key in texts[0].declared:
            if key not in texts[1].declared and texts[1].overloads(key[0]) and key[0] not in stays:
                lost.setdefault(key[0], set()).add(key[0] if key[0] in texts[0].deprecated else full_name(key))
        for line in diagnose(after, before, "api"):
            match = LINE.match(line)
            kind, subject, said = match.groups() if match else ("", line, "")
            subject = subject.rsplit(".", 1)[0] if kind == "Accessor" else subject
            added.setdefault(subject, "" if said == "has been removed" else f"compared backwards: it {said}")
        least, now = (tuple(int(part) for part in re.search(r"(\d+(?:\.\d+)*)", one.target.split("-")[2]).group(1).split(".")) for one in (before, after))
        if now > least:
            added[f"{name}: the oldest OS"] = f"{'.'.join(map(str, least))} -> {'.'.join(map(str, now))}"
        if before.compiler != after.compiler:
            changes.append(Change(None, CHANGED, name, f"built with Swift {after.compiler}, and {before.compiler} before"))
    for name, all_of_it in found.items():
        what = REMOVED if any(change.what == REMOVED for change in all_of_it) else CHANGED
        details = list(dict.fromkeys(change.detail for change in all_of_it if change.detail))
        plain = [detail for detail in details if not detail.startswith("a built app")]
        for named in sorted(lost.get(name, {name})) if what == REMOVED else [name]:
            changes.append(Change(BREAKING, what, named, "; ".join(plain or details)[:300]))
    changes += [Change(ADDED, NEW, name, detail) for name, detail in added.items()
                if name not in found and not any(name.startswith(owner + ".") for owner in [*found, *added] if owner != name)]
    return changes
