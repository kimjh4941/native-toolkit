"""The public C++ API of Windows, read from its headers with clang (check_api.py).

clang reads the headers of NativeToolkit/ on a Mac too: they include only the standard library and each other. It is
not the compiler of Windows, so nothing may be declared under a condition: this would read one side of it only.
From its syntax tree this takes what a caller can use: the namespaces but `detail` (which is not for callers),
the public and protected members, the computed values of the enumerations, and, for each class that is not a
template, whether it can be constructed, copied, moved and used as an aggregate (a private member can change
that without any declaration changing).

A kind of declaration this does not know is a problem, never something it leaves out quietly.
"""

import json
import re
import subprocess
import tempfile
from pathlib import Path

import c_abi_contract_common as contract
from api_c import conditional_macros
from api_common import (ADDED, BREAKING, CHANGED, NEW, REMOVED, Change, Surface, balanced_end, compile_alone, header_problems,
                        split_top)

NAMESPACE = "NativeToolkit"
LANGUAGE = ["-x", "c++", "-std=c++20", "-fms-extensions"]
CLANG = ["xcrun", "clang++", *LANGUAGE, "-Wno-everything", "-fsyntax-only"]
INCLUDE = re.compile(r'^\s*#\s*include\s*["<]NativeToolkit/(\w+\.h)[">]', re.M)
FUNCTIONS = {"FunctionDecl", "CXXMethodDecl", "CXXConstructorDecl", "CXXDestructorDecl", "CXXConversionDecl",
             "CXXDeductionGuideDecl"}
TEMPLATES = {"ClassTemplateDecl", "FunctionTemplateDecl", "TypeAliasTemplateDecl", "VarTemplateDecl"}
RECORDS = {"CXXRecordDecl", "ClassTemplatePartialSpecializationDecl", "ClassTemplateSpecializationDecl"}
PARAMETERS = {"TemplateTypeParmDecl", "NonTypeTemplateParmDecl", "TemplateTemplateParmDecl", "ParmVarDecl"}
# Said about other declarations, or nothing a caller can name.
QUIET = {"AccessSpecDecl", "StaticAssertDecl", "EmptyDecl"}
TRAITS = ["is_aggregate_v<{0}>", "is_abstract_v<{0}>", "is_default_constructible_v<{0}>", "is_copy_constructible_v<{0}>",
          "is_copy_assignable_v<{0}>", "is_move_constructible_v<{0}>", "is_move_assignable_v<{0}>", "is_destructible_v<{0}>",
          "is_final_v<{0}>"]


# What stands for the arguments of a class template when clang is asked what it can do: a type that can be copied,
# and one that can only be moved.
EXAMPLES = ("int", "std::unique_ptr<int>")


class Reader:
    def __init__(self, folder, surface):
        self.folder, self.surface = Path(folder).resolve(), surface
        self.sources = {}
        self.file = None       # clang writes the file of a place only when it is not the one it wrote last
        self.classes = []      # the classes to ask the traits of
        self.renamed = []      # the names of the template parameters around what is read: the caller never writes them

    # -- where a declaration is ------------------------------------------------------------------------------
    def follow(self, place):
        """Takes the file of a place from the tree, in the order clang wrote it."""
        for part in (place, place.get("spellingLoc", {}), place.get("expansionLoc", {})):
            if "file" in part:
                self.file = part["file"]

    def locate(self, node):
        """Gives node and everything in it the file it is in, before any of it is read."""
        if "loc" in node:
            self.follow(node["loc"])
            node["file"] = self.file
        for end in ("begin", "end"):
            if end in node.get("range", {}):
                self.follow(node["range"][end])
                node.setdefault("file", self.file)
        for child in node.get("inner", []):
            self.locate(child)

    def text(self, node):
        """(source of the file, begin, name, end) of a declaration, as offsets."""
        path = node.get("file")
        if path not in self.sources:
            self.sources[path] = Path(path).read_bytes()
        begin, end = node["range"]["begin"], node["range"]["end"]
        if "offset" not in begin or "offset" not in end:
            raise ValueError("it comes from a macro")
        return self.sources[path], begin["offset"], node.get("loc", {}).get("offset", begin["offset"]), end["offset"] + end["tokLen"]

    @staticmethod
    def clean(raw):
        text = contract.strip_comments(raw.decode("utf-8"))
        text = re.sub(r"\[\[.*?\]\]", " ", text, flags=re.S)
        return re.sub(r"\s*([^\w\s])\s*", r"\1", re.sub(r"\s+", " ", text)).strip()

    # -- what is written about it ----------------------------------------------------------------------------
    def neutral(self, text):
        for name, number, _ in self.renamed:
            text = re.sub(rf"\b{re.escape(name)}\b", number, text)
        return text

    def add(self, key, value, node):
        key = tuple(map(self.neutral, key))
        value = self.neutral(value) if isinstance(value, str) else value
        if key in self.surface.items and self.surface.items[key] != value:
            self.surface.problems.append(f"{key}: declared twice, not the same way")
        self.surface.items[key] = value
        if any(child.get("kind") == "DeprecatedAttr" for child in node.get("inner", [])):
            self.surface.marked.add(key)

    def template_of(self, node):
        """template<...> without the names of nothing: the kinds, the defaults, and the constraint, as written."""
        source, begin, _, end = self.text(node)
        raw = self.clean(source[begin:end])
        if not raw.startswith("template<"):
            return ""
        # A '>' in a default (a > b) would need brackets in C++ too, so the first balanced one closes the list.
        closing = balanced_end(raw, len("template"), "<", ">")
        constraint = re.match(r"requires\b.*?(?=(?:class|struct|union|using|\w+[ &*]+\w+\())", raw[closing:])
        return raw[:closing] + (constraint.group(0) if constraint else "")

    def function(self, node, scope, access, template):
        source, begin, name_at, end = self.text(node)
        name = node["name"] if node["kind"] != "CXXDeductionGuideDecl" else self.clean(source[name_at:end]).split("(")[0]
        name = re.sub(r"^(~?)(\w+)<.*>$", r"\1\2", name)
        before = self.clean(source[begin:name_at])
        raw = source[name_at:end].decode("utf-8")
        masked = re.sub(r"/\*.*?\*/|//[^\n]*", lambda match: " " * len(match.group(0)), raw, flags=re.S)
        opening = masked.index("(", masked.index("(") + 1) if re.match(r"operator\s*\(\s*\)", masked) else masked.index("(")
        closing = balanced_end(masked, opening)
        after, depth = [], 0
        for index in range(closing, len(masked)):
            char = masked[index]
            if depth == 0 and (char == "{" or (char == ":" and masked[index - 1] != ":" and masked[index + 1:index + 2] != ":")):
                break
            depth += (char in "([") - (char in ")]")
            after.append(char)
        parameters = [child for child in node.get("inner", []) if child.get("kind") == "ParmVarDecl"]
        written = []
        for parameter in parameters:
            text = parameter["type"]["qualType"]
            if "init" in parameter:
                p_source, p_begin, _, p_end = self.text(parameter)
                text += " = " + self.clean(p_source[p_begin:p_end]).split("=", 1)[1]
            written.append(text)
        if node.get("variadic") or re.search(r"\.\.\.\)", node.get("type", {}).get("qualType", "")):
            written.append("...")
        types = ", ".join([parameter["type"]["qualType"] for parameter in parameters] + written[len(parameters):])
        after = self.clean("".join(after).encode("utf-8"))
        # const, &, && and the constraint are part of which function it is; noexcept, override and = default are not.
        after = after.replace("=default", "")
        constraint = re.search(r"\brequires\b.*", after)
        qualifiers = re.match(r"(?:const\b)?&{0,2}", after).group(0) + (constraint.group(0) if constraint else "")
        key = ("function", scope + name, f"({types}){qualifiers}" + template)
        value = " ".join([access, before, f"({', '.join(written)})", after])
        if re.search(r"\bauto\b", after.split("->", 1)[1] if "->" in after else before):
            deduced = node["type"]["qualType"]
            if re.search(r"\bauto\b", deduced.split("->", 1)[1] if "->" in deduced else deduced.split("(", 1)[0]):
                self.surface.problems.append(f"{scope}{name}: write what it returns; from 'auto' nothing here can read it")
            value += f" returns {deduced}"
        if node.get("explicitlyDeleted"):
            key, value = ("deleted",) + key[1:], ""
        self.add(key, value.strip(), node)

    def record(self, node, scope, access, template):
        source, begin, _, end = self.text(node)
        head = self.clean(source[begin:end])
        if head.startswith("template<"):
            head = head[len(template) if head.startswith(template) and template else 0:]
        head = head.split("{", 1)[0]
        name = scope + re.sub(r"^(?:class|struct|union)\s*", "", head).split(":", 1)[0].replace(" final", "").strip()
        if not node.get("completeDefinition"):
            if ("class", name, "") not in self.surface.items:
                self.add(("class", name, ""), f"{access} {template}{head.split(' ')[0]} declared only", node)
            return
        if self.surface.items.get(("class", name, ""), "").endswith("declared only"):
            del self.surface.items[("class", name, "")]
        self.add(("class", name, ""), f"{access} {template}{head}", node)
        if access == "public":
            self.classes.append((self.neutral(name), self.example(name, node)))
        fields, pure = [], []
        inside = "private" if node.get("tagUsed") == "class" else "public"
        for child in node.get("inner", []):
            if child.get("kind") == "AccessSpecDecl":
                inside = child["access"]
                continue
            if child.get("isImplicit"):
                continue
            if child.get("kind") == "FriendDecl":  # private or not, a call finds the function through its argument
                self.declaration(child, f"{name}::", "public")
                continue
            if child.get("pure"):
                pure.append(child["name"] + child["type"]["qualType"])
            if inside == "private":
                continue
            if child.get("kind") == "FieldDecl":
                c_source, c_begin, _, c_end = self.text(child)
                initial = self.clean(c_source[c_begin:c_end])
                named = re.search(rf"\b{re.escape(child.get('name', ''))}\b(.*)$", initial, re.S) if child.get("name") else None
                fields.append(child.get("name", ""))
                self.add(("field", f"{name}::{child.get('name', '')}", ""),
                         f"{inside} {child['type']['qualType']}{named.group(1) if named else ''}", child)
            else:
                self.declaration(child, f"{name}::", inside)
        name = self.neutral(name)
        self.surface.items[("order", name, "")] = tuple(fields)
        self.surface.items[("pure", name, "")] = tuple(sorted(pure))

    def enumeration(self, node, scope, access):
        name = scope + node.get("name", "")
        kind = f"enum {node.get('scopedEnumTag', '')}".strip()
        self.add(("enum", name, ""), f"{access} {kind}:{node.get('fixedUnderlyingType', {}).get('qualType', '')}", node)
        following = 0
        for child in node.get("inner", []):
            if child.get("kind") != "EnumConstantDecl":
                continue
            written = [part for part in child.get("inner", []) if part.get("kind", "").endswith("Expr")]
            if written:
                value = next((part["value"] for part in walk(written[0]) if part.get("kind") == "ConstantExpr" and "value" in part), None)
                if value is None:
                    self.surface.problems.append(f"{name}::{child['name']}: its value cannot be read")
                    continue
                following = int(value)
            self.add(("value", f"{name}::{child['name']}", ""), following, child)
            following += 1

    def example(self, name, node):
        """How to name the class with '@' for each argument of its template. One this cannot name makes clang fail."""
        if not self.renamed:
            return name
        if node["kind"] == "ClassTemplatePartialSpecializationDecl":
            return re.sub(r"\$T\d+", "@", self.neutral(name))
        return f"{name}<{', '.join('1' if kind == 'NonTypeTemplateParmDecl' else '@' for _, _, kind in self.renamed)}>"

    def within_template(self, node, read):
        named = [(child["name"], child["kind"]) for child in node.get("inner", []) if child.get("kind") in PARAMETERS and child.get("name")]
        before = len(self.renamed)
        self.renamed += [(name, f"$T{before + index}", kind) for index, (name, kind) in enumerate(named)]
        try:
            read()
        finally:
            del self.renamed[before:]

    def declaration(self, node, scope, access="public", template=""):
        kind = node.get("kind", "")
        if node.get("isImplicit") or kind in QUIET or kind in PARAMETERS or not kind.endswith("Decl"):
            return
        try:
            if kind == "NamespaceDecl":
                if node.get("name", "").lower() == "detail":
                    return
                for child in node.get("inner", []):
                    self.declaration(child, scope + node.get("name", "") + "::", access)
            elif kind in TEMPLATES:
                # The specialisations clang made for the uses it saw follow the template itself: only that one is written.
                pattern = next(child for child in node["inner"] if child["kind"] not in PARAMETERS)
                self.within_template(node, lambda: self.declaration(pattern, scope, access, self.template_of(node)))
            elif kind in RECORDS:
                if kind == "ClassTemplatePartialSpecializationDecl":
                    self.within_template(node, lambda: self.record(node, scope, access, self.template_of(node)))
                else:
                    self.record(node, scope, access, template or self.template_of(node))
            elif kind in FUNCTIONS:
                self.function(node, scope, access, template)
            elif kind == "EnumDecl":
                self.enumeration(node, scope, access)
            elif kind == "FriendDecl":
                # A friend class gives a caller nothing; a friend function is found by a call with the class.
                for child in node.get("inner", []):
                    if child.get("kind") in FUNCTIONS or child.get("kind") == "FunctionTemplateDecl":
                        self.declaration(child, f"{scope}friend ", access)
            elif kind == "UsingDirectiveDecl":
                source, begin, _, end = self.text(node)
                self.add((kind, scope + self.clean(source[begin:end]), ""), access, node)
            elif kind in ("TypeAliasDecl", "TypedefDecl", "VarDecl", "UsingDecl"):
                source, begin, _, end = self.text(node)
                written = self.clean(source[begin:end])
                deduced = f" of {node['type']['qualType']}" if kind == "VarDecl" and re.search(r"\bauto\b", written) else ""
                self.add((kind, scope + node.get("name", ""), ""), f"{access} {template}{written}{deduced}", node)
            else:
                self.surface.problems.append(f"{scope}{node.get('name', '')}: {kind} is a kind of declaration this does not read")
        except (KeyError, ValueError, StopIteration, OSError) as error:
            self.surface.problems.append(f"{scope}{node.get('name', '')}: cannot read this {kind} ({type(error).__name__})")


def conditional_code(text):
    """The first line of a header that is under a condition and is not a line of the preprocessor, or an #include."""
    depth = 0
    for line in contract.strip_comments(text).replace("\\\n", " ").splitlines():
        line = contract.normalise(line)
        if re.match(r"#\s*if", line):
            depth += 1
        elif re.match(r"#\s*endif", line):
            depth -= 1
        elif depth and line and (not line.startswith("#") or re.match(r"#\s*include", line)):
            return line
    return None


def walk(node):
    yield node
    for child in node.get("inner", []):
        yield from walk(child)


def clang_tree(source, include, named, surface):
    """The declarations clang finds whose name has `named` in it, or [] and a problem."""
    with tempfile.TemporaryDirectory() as folder:
        unit = Path(folder) / "unit.cpp"
        unit.write_text(source, encoding="utf-8")
        try:
            run = subprocess.run(CLANG + ["-I", str(include), "-Xclang", "-ast-dump=json", "-Xclang", f"-ast-dump-filter={named}", str(unit)],
                                 capture_output=True, text=True, check=False)
        except OSError as error:
            surface.problems.append(f"cannot run clang ({type(error).__name__})")
            return []
    if run.returncode != 0:
        first = next((line for line in run.stderr.splitlines() if "error:" in line), "no error line")
        surface.problems.append("clang cannot read the headers: " + first.split("error:", 1)[-1].strip())
        return []
    decoder, index, trees = json.JSONDecoder(), 0, []
    while index < len(run.stdout):
        if run.stdout[index].isspace():
            index += 1
            continue
        tree, index = decoder.raw_decode(run.stdout, index)
        trees.append(tree)
    return trees


def outside_namespace(text):
    """The statements of a header that are in no namespace NativeToolkit."""
    text = "\n".join(line for line in contract.strip_comments(text).splitlines() if not line.lstrip().startswith("#"))
    while True:
        match = re.search(rf"namespace {NAMESPACE}\b[\w:]*\s*\{{", text)
        if not match:
            return [contract.normalise(part) for part in split_top(text, ";") if part.strip()]
        text = text[:match.start()] + text[balanced_end(text, match.end() - 1, "{", "}") or len(text):]


def read(folder):
    """The C++ API of the headers in folder (.../include/NativeToolkit)."""
    surface, folder = Surface(), Path(folder)
    surface.headers = {}
    texts = {path.name: path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.h"))} if folder.is_dir() else {}
    if not texts:
        surface.problems.append("no C++ header to read")
        return surface
    surface.headers = {name: set(INCLUDE.findall(text)) for name, text in texts.items()}
    surface.marked = set()
    for name, error in compile_alone(texts, folder.resolve().parent, folder.name, LANGUAGE).items():
        surface.problems.append(f"{name}: {error}")
    for name, text in texts.items():
        line = conditional_code(text)
        if line:
            surface.problems.append(f"{name}: '{line[:80]}' is under a condition, and only one side of it is read")
        for macro, value in conditional_macros(text).items():
            surface.items[("macro", macro, "")] = value
        for statement in outside_namespace(text):
            surface.items[("global", statement, "")] = ""
    reader = Reader(folder, surface)
    includes = "".join(f'#include "NativeToolkit/{name}"\n' for name in texts)
    trees = [tree for tree in clang_tree(includes, folder.resolve().parent, NAMESPACE, surface)]
    for tree in trees:
        reader.locate(tree)
    for tree in trees:
        if tree.get("kind") == "NamespaceDecl" and tree.get("name") == NAMESPACE:
            reader.declaration(tree, "")
    surface.deprecated = marks_of(surface)
    if not trees or surface.problems:
        return surface
    asked = [(name, example, argument, trait) for name, example in reader.classes
             for argument in (EXAMPLES if "@" in example else ("",)) for trait in TRAITS]
    probe = "#include <memory>\n#include <type_traits>\n" + includes + "enum NtkApiProbe : int {\n" + "".join(
        f"  NtkApiProbe{index} = std::{trait.format('::' + example.replace('@', argument))},\n" for index, (_, example, argument, trait) in enumerate(asked)) + "};\n"
    answers = {}
    for tree in clang_tree(probe, folder.resolve().parent, "NtkApiProbe", surface):
        for node in walk(tree):
            if node.get("kind") == "EnumConstantDecl":
                value = next((part["value"] for part in walk(node) if part.get("kind") == "ConstantExpr" and "value" in part), None)
                answers[node["name"]] = value
    for index, (name, _, argument, trait) in enumerate(asked):
        value = answers.get(f"NtkApiProbe{index}")
        if value is None:
            surface.problems.append(f"{name}: clang did not answer {trait.split('<')[0]}")
        else:
            surface.items.setdefault(("traits", name, ""), {})[trait.split("_v<")[0] + (f" of <{argument}>" if argument else "")] = value != "0"
    return surface


def full_name(key):
    """The name of one overload: with its types."""
    return key[1] + key[2] if key[0] == "function" else key[1]


def marks_of(surface):
    """The deprecated names: every overload by itself, and the name alone when all of its overloads are."""
    names = {full_name(key) for key in surface.marked}
    for name in {key[1] for key in surface.marked}:
        if all(key in surface.marked for key in surface.items if key[1] == name and key[0] in ("function", "class", "enum")):
            names.add(name)
    return names


def reached(headers, name):
    seen, waiting = set(), [name]
    while waiting:
        one = waiting.pop()
        if one not in seen and one in headers:
            seen.add(one)
            waiting += headers[one]
    return seen


def overloads(surface, name):
    return sum(key[0] == "function" and key[1] == name for key in surface.items)


# What a class can do: losing one breaks a caller, gaining one does not. The others break either way.
GAINS = {"is_default_constructible", "is_copy_constructible", "is_copy_assignable", "is_move_constructible",
         "is_move_assignable", "is_destructible", "is_aggregate"}


def compare(old, new):
    changes = header_problems(old.headers, new.headers)
    for name in sorted(set(old.headers) & set(new.headers)):
        lost = (reached(old.headers, name) - reached(new.headers, name)) & set(new.headers)
        if lost:
            changes.append(Change(BREAKING, CHANGED, name, f"no longer includes {', '.join(sorted(lost))}"))
    names = {key[1] for key in new.items if key[0] != "deleted"}
    gone_classes = {key[1] for key in old.items if key[0] in ("class", "enum") and key[1] not in names}

    def within_gone(name):
        return any(name.startswith(owner + "::") for owner in gone_classes)

    for key, before in old.items.items():
        kind, name, detail = key
        after = new.items.get(key)
        if within_gone(name) or before == after:
            continue
        if kind in ("order", "pure", "traits"):
            if after is None:
                continue  # the class went away, and is said once
            if kind == "order":
                kept = tuple(field for field in after if field in before)
                still = tuple(field for field in before if field in after)
                # A field added before an old one moves the values of { a, b }, so all the old ones have to come first.
                if kept != still or after[:len(still)] != still:
                    changes.append(Change(BREAKING, CHANGED, name, f"the order of its fields: {', '.join(after)}"))
            elif kind == "pure" and set(after) - set(before):
                changes.append(Change(BREAKING, CHANGED, name, f"must now be implemented: {', '.join(sorted(set(after) - set(before)))}"))
            elif kind == "traits":
                lost = [trait for trait, value in before.items() if value != after.get(trait) and (value or trait.split(" of ")[0] not in GAINS)]
                if lost:
                    changes.append(Change(BREAKING, CHANGED, name, f"no longer the same: {', '.join(lost)}"))
        elif kind == "deleted":
            changes.append(Change(ADDED, NEW, name, f"{detail} is no longer deleted"))
        elif after is not None:
            changes.append(Change(BREAKING, CHANGED, name, f"{before} -> {after}"))
        elif kind == "function" and overloads(new, name) and overloads(new, name) < overloads(old, name):
            changes.append(Change(BREAKING, REMOVED, full_name(key), "an overload"))
        elif name in names:
            changes.append(Change(BREAKING, CHANGED, name, f"{detail} is gone" if detail else "it is another kind of declaration"))
        else:
            changes.append(Change(BREAKING, REMOVED, name, detail))
    old_names = {key[1] for key in old.items}
    new_classes = {key[1] for key in new.items if key[0] in ("class", "enum") and key[1] not in old_names}
    for key in new.items:
        kind, name, detail = key
        if key in old.items or kind in ("order", "pure", "traits") or any(name.startswith(owner + "::") for owner in new_classes):
            continue
        if kind == "deleted":
            if name.rsplit("::", 1)[0] not in new_classes:
                changes.append(Change(BREAKING, CHANGED, name, f"{detail} is now deleted"))
        else:
            changes.append(Change(ADDED, NEW, name, detail))
    return changes
