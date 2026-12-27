"""The public Kotlin API of Android, read from the texts android/api_dump writes (check_api.py).

Two texts for each AAR: <name>.jvm.api is what a built app links against, <name>.source.api what a source file is
compiled against. A change of either is a change: a parameter that gets another name is in the second only, a
property that is no longer a @JvmField in the first only.

And what else an AAR gives an app: its resources (R.txt), its permissions, and the oldest Android and compileSdk it
takes (the manifest and aar-metadata.properties).
"""

import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from api_common import ADDED, BREAKING, CHANGED, NEW, REMOVED, Change, Surface, balanced_end, split_top

AARS = ("library", "capi")
DEPRECATED = re.compile(r" @Deprecated\((\w+)\)$")
ANDROID = "{http://schemas.android.com/apk/res/android}"


def blocks(label, text, surface):
    """header -> its lines, of a text whose blocks are "<header> {", the lines, and "}"."""
    found, header = {}, None
    for line in text.splitlines():
        if header is None and line.endswith(" {"):
            header = line[:-2]
            found[header] = []
        elif header is not None and line == "}":
            header = None
        elif header is not None and line.strip():
            found[header].append(line.strip())
        elif line.strip():
            surface.problems.append(f"{label}: cannot read the line '{line.strip()[:80]}'")
    if header is not None:
        surface.problems.append(f"{label}: it ends inside {header}")
    return found


def member_name(line):
    """The name of a member of either text."""
    line = DEPRECATED.sub("", line)
    match = re.search(r"\bfun ", line)
    if match:
        rest = line[match.end():]
        while rest.startswith("<") and not rest.startswith("<init>") and not rest.startswith("<clinit>"):
            rest = rest[balanced_end(rest, 0, "<", ">"):].lstrip()
        return re.split(r"\s*\(", re.sub(r"^.*\.(?=[\w$-]+\()", "", rest))[0]
    match = re.search(r"\b(?:val|var(?:\(protected set\))?) (?:<.*?> )?(?:.*\.)?([\w$]+): ", line) or re.search(r"\bfield ([\w$]+) ", line)
    if match:
        return match.group(1)
    match = re.match(r"(?:entry|typealias) (\w+)", line)
    if match:
        return match.group(1)
    if re.match(r"(?:protected )?constructor\(", line):
        return "<init>"
    return None


def read(folder):
    surface, folder = Surface(), Path(folder)
    surface.types, surface.kotlin, surface.home = {}, {}, {}
    for aar in AARS:
        for kind in ("jvm", "source"):
            label = f"{aar}.{kind}.api"
            path = folder / label
            if not path.is_file():
                surface.problems.append(f"{label} is not there")
                continue
            text = path.read_text(encoding="utf-8")
            if kind == "source":
                first, _, text = text.partition("\n")
                versions = re.fullmatch(r"kotlin (\d+)\.(\d+)", first)
                if not versions:
                    surface.problems.append(f"{label}: its first line is not one version of Kotlin")
                    continue
                surface.kotlin[aar] = tuple(int(part) for part in versions.groups())
            for header, lines in blocks(label, text, surface).items():
                name, head = jvm_head(header) if kind == "jvm" else source_head(header)
                if name is None:
                    surface.problems.append(f"{label}: cannot read '{header[:80]}'")
                    continue
                if surface.home.setdefault(name, aar) != aar:
                    surface.problems.append(f"{name} is in both AARs")
                mark = DEPRECATED.search(head)
                if mark:
                    surface.deprecated.add(name)
                members, marked = {}, set()
                for line in lines:
                    member = member_name(line)
                    if member is None:
                        surface.problems.append(f"{label}, {name}: cannot read '{line[:80]}'")
                        continue
                    members[without_warning(line)] = member
                    if DEPRECATED.search(line):
                        marked.add(without_warning(line))
                        surface.deprecated.add(f"{name}.{signature(line)}")
                # The name alone only when all of its overloads are marked.
                surface.deprecated |= {f"{name}.{member}" for member in {members[line] for line in marked}
                                       if all(line in marked for line, one in members.items() if one == member)}
                surface.types[(kind, name)] = (without_warning(head), members)
                surface.items[(kind, name)] = head
                for line in members:
                    surface.items[(kind, name, line)] = ""
    if not surface.types:
        surface.problems.append("no Kotlin declaration to read")
    return surface


def without_warning(line):
    """A deprecation that only warns is not a change of the declaration; one that stops the compiler is."""
    return re.sub(r" @Deprecated\(WARNING\)$", "", line)


def jvm_head(header):
    match = re.fullmatch(r"public ([a-z ]*?)(?:class|interface class) ([\w/$]+)(?: : (.*))?", header)
    if not match:
        return None, None
    modifiers = "interface" if "interface" in header.split(" com/")[0] else match.group(1).strip()
    parents = " & ".join(sorted((match.group(3) or "").split(", "))) if match.group(3) else ""
    return match.group(2).replace("/", ".").replace("$", "."), f"{modifiers} class : {parents}"


def source_head(header):
    file = re.fullmatch(r"file ([\w.$]+)", header)
    if file:
        return file.group(1), "file"
    match = re.match(r"type ([\w.]+)(.*)$", header)
    return (match.group(1), match.group(2).strip()) if match else (None, None)


def parts_of(head):
    """(what it is, the types it extends) of the head of a type, its deprecation left out of the types."""
    mark = DEPRECATED.search(head)
    what, _, parents = DEPRECATED.sub("", head).partition(" : ")
    return what + (mark.group(0) if mark else ""), set(split_top(parents, "&"))


def without_type_arguments(name):
    return name.split("<", 1)[0].strip()


def required(surface, name, seen=()):
    """(name(types) of every member a class that extends the type has to write, the types whose members nobody here knows)."""
    if name in ("kotlin.Any", "java.lang.Object") or name in seen:
        return set(), set()
    entry = surface.types.get(("source", name))
    if entry is None:
        return set(), {name}
    head, members = entry
    needed = {signature(line) for line in members if re.match(r"(?:protected )?abstract ", line)}
    given, unknown = {signature(line) for line in members} - needed, set()
    for parent in parts_of(head)[1]:
        more, others = required(surface, without_type_arguments(parent), (*seen, name))
        needed |= more - given
        unknown |= others
    return needed, unknown


def signature(line):
    """A member by its name and the types of its parameters, whatever its modifiers and what it returns."""
    line = DEPRECATED.sub("", line)
    match = re.search(r"\((.*)\)", line) if re.search(r"\bfun |\bconstructor\(", line) else None
    types = [part.split(": ", 1)[-1].replace(" = ...", "") for part in split_top(match.group(1))] if match else []
    return f"{member_name(line)}({', '.join(types)})"


def can_be_extended(head):
    what = parts_of(head)[0]
    return "sealed" not in what and "final" not in what and (" interface" in f" {what}" or "abstract" in what or "open" in what)


def compare_heads(old, new, kind, name):
    before, after = old.types[(kind, name)][0], new.types[(kind, name)][0]
    if before == after:
        return []
    (what, parents), (now, others) = parts_of(before), parts_of(after)
    changes = []
    if what != now:
        looser = what.replace("final ", "open ", 1) if kind == "source" else re.sub(r"\bfinal ", "", what)
        changes.append(Change(ADDED, NEW, name, "it can be extended now") if now == looser else Change(BREAKING, CHANGED, name, f"{what} -> {now}"))
    if parents - others:
        changes.append(Change(BREAKING, CHANGED, name, f"no longer extends {', '.join(sorted(parents - others))}"))
    if others - parents:
        changes.append(Change(ADDED, NEW, name, f"extends {', '.join(sorted(others - parents))}"))
    return changes


def compare(old, new):
    changes = []
    source_said = set()  # what the source text already told, so that the JVM text does not say it again
    for kind in ("source", "jvm"):
        for (one, name), (head, members) in old.types.items():
            if one != kind:
                continue
            if (kind, name) not in new.types:
                if any(name.startswith(owner + ".") for owner in gone(old, new)) or name in source_said:
                    continue
                source_said.add(name)
                changes.append(Change(BREAKING, REMOVED, name))
                continue
            for change in compare_heads(old, new, kind, name):
                if kind == "jvm" and (name, change.level) in source_said:
                    continue
                source_said.add((name, change.level))
                changes.append(change)
            changes += compare_members(name, kind, members, new.types[(kind, name)][1], source_said)
        if kind == "source":
            changes += new_duties(old, new)
    changes += [Change(BREAKING, REMOVED, name, f"it is in the AAR of {new.home[name]} now, not of {home}")
                for name, home in old.home.items() if new.home.get(name, home) != home]
    known = {name for _, name in old.types}
    fresh = sorted({name for _, name in new.types} - known)
    changes += [Change(ADDED, NEW, name) for name in fresh if not any(name.startswith(owner + ".") for owner in fresh)]
    for aar in AARS:
        if new.kotlin[aar] > old.kotlin[aar]:
            changes.append(Change(ADDED, NEW, f"Kotlin of {aar}", "needs a compiler that reads Kotlin " + ".".join(map(str, new.kotlin[aar]))))
    return changes


def gone(old, new):
    return {name for kind, name in old.types if (kind, name) not in new.types}


def compare_members(name, kind, before, after, said):
    changes = []
    left, added = set(after.values()), {}
    for line, member in after.items():
        if line not in before:
            added.setdefault(member, []).append(line)
    for line, member in before.items():
        if line in after:
            continue
        full = f"{name}.{member}"
        more = next((one for one in added.get(member, []) if kind == "source" and only_gains_defaults(line, one)), None)
        if more:
            added[member].remove(more)
            said.add((name, ADDED, member))
            changes.append(Change(ADDED, NEW, full, f"a default: {more}"))
            continue
        if kind == "jvm":
            # A property is a field and accessors here, so its name is not the one in source: a change, not a removal.
            if not any(isinstance(one, tuple) and one[0] == name and one[1] == BREAKING and same_member(one[2], member) for one in said if len(one) == 3):
                changes.append(Change(BREAKING, CHANGED, full, f"a built app no longer finds '{line}'"))
            continue
        said.add((name, BREAKING, member))
        if member in left and list(before.values()).count(member) > list(after.values()).count(member):
            changes.append(Change(BREAKING, REMOVED, f"{name}.{signature(line)}", "an overload"))
        elif member in left:
            changes.append(Change(BREAKING, CHANGED, full, f"{line} -> {'; '.join(added.get(member, []))}"))
        else:
            changes.append(Change(BREAKING, REMOVED, full))
    broken = {change.name.split("(")[0] for change in changes if change.level == BREAKING}
    for member, lines in added.items():
        full = f"{name}.{member}"
        if full in broken or not lines:
            continue
        if kind == "source":
            said.add((name, ADDED, member))
        elif any(isinstance(one, tuple) and len(one) == 3 and one[0] == name and same_member(one[2], member) for one in said):
            continue
        changes.append(Change(ADDED, NEW, full, lines[0]))
    return changes


def only_gains_defaults(before, after):
    """Whether after is before with a default for more of its parameters: every call there is still compiles."""
    default = " = ..."
    if before.replace(default, "") != after.replace(default, "") or "(" not in before:
        return False
    old, new = (split_top(line[line.index("(") + 1:balanced_end(line, line.index("(")) - 1]) for line in (before, after))
    return all(not one.endswith(default) or other.endswith(default) for one, other in zip(old, new))


def same_member(source, jvm):
    """Whether a member of the JVM text is what the compiler makes of a member of the source text."""
    jvm = jvm.split("$", 1)[0].split("-", 1)[0]
    capital = source[:1].upper() + source[1:]
    return jvm in (source, f"get{capital}", f"set{capital}", re.sub("^is", "set", source)) or (
        source == "<init>" and bool(re.match(r"component\d+$|copy$", jvm)))


def new_duties(old, new):
    """What a class of an app that extends a type of the library has to write now and did not before."""
    changes = []
    for (kind, name), (head, _) in old.types.items():
        if kind != "source" or not can_be_extended(head) or (kind, name) not in new.types:
            continue
        (before, strangers), (after, others) = required(old, name), required(new, name)
        if after - before:
            changes.append(Change(BREAKING, CHANGED, name, f"must now be implemented: {', '.join(sorted(after - before))}"))
        elif others - strangers:
            changes.append(Change(BREAKING, CHANGED, name, f"extends {', '.join(sorted(others - strangers))} now, which may have to be implemented"))
    return changes


# ---------------------------------------------------------------------------
# The rest of an AAR
# ---------------------------------------------------------------------------

class Resources:
    """What an AAR gives besides its classes, as a reader of its own."""

    @staticmethod
    def read(folder):
        surface = Surface()
        for aar in AARS:
            place = Path(folder) / aar
            try:
                for line in (place / "R.txt").read_text(encoding="utf-8").splitlines():
                    java, kind, name = line.split(" ")[:3]
                    surface.items[("resource", aar, f"{kind}/{name}")] = java
                manifest = ElementTree.fromstring((place / "AndroidManifest.xml").read_text(encoding="utf-8"))
                surface.items[("namespace", aar, "the package of R")] = manifest.attrib["package"]
                surface.items[("least", aar, "minSdk")] = int(manifest.find("uses-sdk").get(ANDROID + "minSdkVersion"))
                for permission in manifest.findall("uses-permission"):
                    surface.items[("permission", aar, permission.get(ANDROID + "name"))] = permission.get(ANDROID + "maxSdkVersion", "")
                properties = dict(line.split("=", 1) for line in (place / "aar-metadata.properties").read_text(encoding="utf-8").splitlines() if "=" in line)
                for name in ("minCompileSdk", "minCompileSdkExtension"):
                    surface.items[("least", aar, name)] = int(properties[name])
                surface.items[("least", aar, "coreLibraryDesugaringEnabled")] = {"false": 0, "true": 1}[properties["coreLibraryDesugaringEnabled"]]
                surface.items[("least", aar, "minAndroidGradlePluginVersion")] = tuple(
                    int(part) for part in properties["minAndroidGradlePluginVersion"].split("."))
            except (OSError, ValueError, KeyError, AttributeError, TypeError, ElementTree.ParseError) as error:
                surface.problems.append(f"{aar}: cannot read its resources or its manifest ({type(error).__name__})")
        return surface

    @staticmethod
    def compare(old, new):
        changes = []
        for key in sorted(set(old.items) | set(new.items), key=str):
            kind, aar, name = key
            before, after = old.items.get(key), new.items.get(key)
            if before == after:
                continue
            if kind == "least":
                if after > before:
                    changes.append(Change(ADDED, NEW, f"{aar} {name}", f"goes up: {before} -> {after}"))
            elif kind == "permission":
                # It is for a person to say what a permission asks of an app: listed, and no version is asked for.
                changes.append(Change(None, CHANGED, name, "a permission is " + ("gone" if after is None else "new" if before is None else "not the same")))
            elif after is None:
                changes.append(Change(BREAKING, REMOVED, name, "a resource"))
            elif before is None:
                changes.append(Change(ADDED, NEW, name, "a resource"))
            else:
                changes.append(Change(BREAKING, CHANGED, name, f"{before} -> {after}"))
        return changes
