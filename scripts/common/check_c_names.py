#!/usr/bin/env python3
"""The names in the public C headers of the four OSes against the naming rules (agent-rules/coding-rules/common.md,
「名前の付け方」).

  feature     a declaration of <Feature>.h begins with ntk_<feature>_ (a constant or a macro with NTK_<FEATURE>_), of
              Common.h with ntk_; no function of a feature has an OS in its name
  async       a function that takes a completion ends in _async, and no other function does. Adding a listener
              (ntk_<feature>_add_<event>_listener) ends in _async when a second callback tells whether it was added
  order       the handle the function works on comes first (the one it is named after, or one that is not const); then the
              input; then the callback (one of them named `callback`), `user_data` and `release`; then the outputs, whose
              names begin with out_
  types       a callback ends in _fn and has one name, and what a feature's functions return for an error is ntk_<feature>_error
  shared      a name that more than one OS has is the same kind of thing, returns the same and takes the same types; a
              constant has the same value (Windows numbers its errors its own way, so not ..._ERROR_... there)

Names that are older than the rules stay as they are: a new name would break every caller and give them nothing. They
are in the tables below, each with what it is. A new name goes there in two cases only: another OS needs other parameters
for the same operation (the design says why), or its callback is not a completion (it is called for each of something,
or later and more than once). An entry that is no longer needed fails, so that the tables
cannot keep more than there is.

What a machine cannot see, a person looks at: whether the same name means the same; get_, has_ and is_; and a const handle
that is what the function works on and not an input. An #if is for check_c_abi_contract_<os>.py.

Usage:
    python3 scripts/common/check_c_names.py [--root <tree>]

Exit status is 1 when a name breaks a rule or a header cannot be read.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_abi_contract_common import Report, declarations, macros  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HEADERS = {"android": "android/android_library_capi/src/main/cpp/include/NativeToolkitC", "ios": "ios/IosLibraryCApi/include/NativeToolkitC",
           "mac": "mac/MacLibraryCApi/include/NativeToolkitC", "windows": "windows/WindowsLibraryCApi/include/NativeToolkitC"}
RELEASE = "ntk_release_fn"
OS_IN_NAME = re.compile(r"_(android|ios|mac|macos|win|windows)(_|$)")
INCLUDE = re.compile(r"^[ \t]*#[ \t]*include[ \t]+(.*?)[ \t]*(?://.*|/\*.*)?$", re.M)
KNOWN_INCLUDE = re.compile(r'"Common\.h"|<\w+\.h>|<(\w+/)?NativeToolkitC/Common\.h>|"NativeToolkitC/Common\.h"')
LISTENER = re.compile(r"ntk_\w+_add_\w+_listener(_async)?")

SHARE = "takes a completion; made before the rule"
HISTORY = "takes a completion and no release; made before the rule"
# (OS, function): what it is. It breaks `async`.
NOT_ASYNC = {
    ("android", "ntk_notification_request_permission"): SHARE,
    **{("android", f"ntk_share_{what}"): SHARE for what in ("file", "files", "image", "images", "text", "text_for_selection")},
    **{("windows", f"ntk_clipboard_{what}"): HISTORY for what in
       ("clear_unpinned_history", "delete_history_item", "get_history", "get_history_availability", "restore_history_item")},
    ("windows", "ntk_clipboard_reserve_deferred"): "its callback gives the data later, once for each format: not a completion",
    ("windows", "ntk_notification_manager_set_invoked_handler"): "its callback is a handler: not a completion",
}
# (OS, function): what it is. It breaks `order`.
OTHER_ORDER = {
    **{key: said for key, said in NOT_ASYNC.items() if said == HISTORY},
    ("windows", "ntk_clipboard_reserve_deferred"): "the callback is named provider",
    ("windows", "ntk_notification_manager_set_invoked_handler"): "the callback is named on_invoked",
}
WINDOWS_HANDLE = "Windows takes the session or the manager"
# The functions and callbacks that take other types on another OS.
OTHER_PARAMETERS = {
    **{name: WINDOWS_HANDLE for name in ("ntk_clipboard_clear", "ntk_clipboard_copy_html", "ntk_clipboard_copy_text", "ntk_notification_cancel_scheduled",
                                         "ntk_notification_remove_all", "ntk_notification_schedule", "ntk_notification_show",
                                         "ntk_notification_update_progress")},
    "ntk_clipboard_append_async": "macOS appends to an ownership, and tells the change count",
    "ntk_clipboard_change_fn": "Android tells no details of a change",
    "ntk_clipboard_check_foreground_change_async": "the callback has another name on macOS",
    "ntk_clipboard_clear_async": "macOS tells the change count",
    "ntk_clipboard_copy_async": "the options have another name on macOS, which tells the change count",
    "ntk_clipboard_create_pasteboard_async": "macOS takes a request, and tells the scope",
    "ntk_clipboard_detect_patterns_async": "macOS can cancel it: it has a request id",
    "ntk_clipboard_detect_values_async": "macOS can cancel it: it has a request id",
    "ntk_clipboard_patterns_fn": "macOS can cancel it: it has a request id",
    "ntk_clipboard_read_data_async": "the callback has another name on macOS",
    "ntk_clipboard_values_fn": "macOS can cancel it: it has a request id",
    "ntk_dialog_show_alert_async": "macOS has a help button",
    "ntk_notification_content_create": "what every notification has differs by OS",
    "ntk_notification_content_set_progress": "Windows shows a title and texts",
    "ntk_notification_content_set_sound": "iOS has kinds of sounds",
    "ntk_notification_has_permission_async": "the callback has another name on macOS",
    "ntk_notification_interaction_notification_id": "a number on Android, a text on iOS and macOS",
    "ntk_notification_open_settings_async": "Android has more than one screen of settings",
    "ntk_notification_permission_fn": "Android tells more than granted or not",
    "ntk_notification_request_permission_async": "the types have other names on macOS",
    "ntk_notification_schedule_async": "iOS takes the identifier apart from the content",
}
# The same, of what they return.
OTHER_RETURN = {"ntk_notification_interaction_notification_id": "a number on Android, a text on iOS and macOS"}


def read(root):
    """({OS: {feature: declarations}}, what cannot be read)."""
    found, problems = {}, []
    for system, folder in HEADERS.items():
        paths = sorted(path for path in (root / folder).rglob("*") if path.is_file() and path.name != ".DS_Store")
        if not paths:
            problems.append(f"no header in {folder}")
        found[system] = {path.stem: declarations(path.read_text(encoding="utf-8")) for path in paths}
        for path in paths:
            found[system][path.stem]["macro"] = {name: " or ".join(values) for name, values in macros(path.read_text(encoding="utf-8")).items()
                                                 if not name.startswith("NTK_VERSION")}  # each library has its own
            problems += [f"{system} {path.name} includes {other}, whose names are not read" for other in
                         INCLUDE.findall(path.read_text(encoding="utf-8")) if not KNOWN_INCLUDE.fullmatch(other)]
            if path.parent != root / folder or path.suffix != ".h":
                problems.append(f"{system} {path.relative_to(root / folder)}: not a header of the folder itself")
        problems += [f"{system} {feature}.h: {item}" for feature, declared in found[system].items() for item in declared["unread"]]
    return found, problems


def split(signature):
    """What a function returns, and its parameters as [(type, name)]."""
    returned, _, inside = signature.partition(" (")
    parameters = [] if inside in ("void)", ")") else [re.fullmatch(r"(.*?)(\w+)((?:\[\w*\])*)", item).groups() for item in inside[:-1].split(", ")]
    return returned, [((kind + array).strip(), name) for kind, name, array in parameters]


def callbacks(parameters):
    return [index for index, (kind, _) in enumerate(parameters) if kind.endswith("_fn") and kind != RELEASE]


def breaks_async(name, parameters):
    count = len(callbacks(parameters))
    completes = count > 1 if LISTENER.fullmatch(name) else count > 0
    if completes and not name.endswith("_async"):
        return "takes a completion and does not end in _async"
    return "ends in _async and takes no completion" if name.endswith("_async") and not completes else ""


def breaks_order(name, parameters, handles):
    names = [parameter for _, parameter in parameters]
    named_after = max((handle for handle in handles if name.startswith(handle + "_")), key=len, default=None)
    where = [index for index, (kind, _) in enumerate(parameters) if re.fullmatch(rf"(const )?{named_after}\*", kind)] if named_after else []
    if where and where[0] != 0:
        return f"{names[where[0]]}, which it is named after, is not first"
    changed = [index for index, (kind, _) in enumerate(parameters) if kind.endswith("*") and kind[:-1] in handles]
    if changed and changed[0] != 0:
        return f"{names[changed[0]]}, a handle that is not const, is not first"
    outputs = [parameter.startswith("out_") for parameter in names]
    if outputs != sorted(outputs):
        return "an output is not last"
    given = callbacks(parameters)
    if given:
        after = parameters[given[-1] + 1:]
        if given != list(range(given[0], given[-1] + 1)) or after[:2] != [("void*", "user_data"), (RELEASE, "release")]:
            return "not callback, user_data, release"
        if "callback" not in names[given[0]:given[-1] + 1]:
            return "no callback is named callback"
        if not all(outputs[given[-1] + 3:]):
            return "something other than an output comes after release"
    elif any(kind == RELEASE for kind, _ in parameters):
        return "a release without a callback"
    return ""


def feature_problems(system, feature, declared):
    common = feature == "Common"
    lower, upper = ("ntk_", "NTK_") if common else (f"ntk_{feature.lower()}_", f"NTK_{feature.upper()}_")
    for kind in ("function", "callback", "struct", "typedef", "value", "macro"):
        begin = upper if kind in ("value", "macro") else lower
        for name in declared[kind]:
            if not name.startswith(begin):
                yield f"{system} {name} is in {feature}.h and does not begin with {begin}"
            elif kind == "function" and not common and OS_IN_NAME.search(name[len(lower) - 1:]):
                yield f"{system} {name} has an OS in its name"


def type_problems(system, feature, declared):
    for name in declared["callback"]:
        if not name.endswith("_fn"):
            yield f"{system} {name} is a callback and does not end in _fn"
    for name, text in declared["typedef"].items():
        if re.search(r"\w_fn\b", text):
            yield f"{system} {name} is another name for the callback {text}, which hides it from these checks"
    for name in (*declared["typedef"], *declared["struct"]):
        if name.endswith("_fn"):
            yield f"{system} {name} ends in _fn and is not a callback"
        if name.endswith("_error") and name != f"ntk_{feature.lower()}_error":
            yield f"{system} {name} is not ntk_{feature.lower()}_error"
    for name, signature in declared["function"].items():
        returned = split(signature)[0]
        if returned.endswith("_error") and returned != f"ntk_{feature.lower()}_error":
            yield f"{system} {name} returns {returned}, not ntk_{feature.lower()}_error"


def with_exceptions(broken, table, what):
    """The breaks that are not in a table, and the entries of the table that nothing needs."""
    said = {key: problem for key, problem in broken if problem}
    yield from (f"{' '.join(key) if isinstance(key, tuple) else key}: {problem}" for key, problem in said.items() if key not in table)
    yield from (f"{' '.join(key) if isinstance(key, tuple) else key} is in {what} and does not need it" for key in table if key not in said)


def shared(found):
    """(the breaks of what they are and of values, of what they return, of what they take, how many names were compared)."""
    names = {}
    for system, features in found.items():
        for declared in features.values():
            for kind in ("function", "callback", "struct", "typedef", "value", "macro"):
                for name, text in declared[kind].items():
                    names.setdefault(name, {})[system] = (kind, text)
    other, returned, taken, compared = [], [], [], 0
    for name, given in sorted(names.items()):
        if "_ERROR_" in name:
            given = {system: item for system, item in given.items() if system != "windows"}
        if len(given) < 2:
            continue
        compared += 1
        kinds = {kind for kind, _ in given.values()}
        kind = min(kinds)

        def differ(answers):
            """What each OS says, when they do not all say the same."""
            return ", ".join(f"{system} {answer}" for system, answer in answers.items()) if len(set(answers.values())) > 1 else ""
        if len(kinds) > 1:
            other.append(f"{name}: {differ({system: item[0] for system, item in given.items()})}")
        elif kind in ("function", "callback"):
            parts = {system: split(item[1]) for system, item in given.items()}
            returned.append((name, differ({system: part[0] for system, part in parts.items()})))
            taken.append((name, differ({system: "(" + ", ".join(kind for kind, _ in part[1]) + ")" for system, part in parts.items()})))
        elif kind != "struct":  # the fields are each OS's own
            text = differ({system: str(item[1]) for system, item in given.items()})
            other += [f"{name}: {text}"] if text else []
    return other, returned, taken, compared


def check(root, rep):
    found, unread = read(root)
    rep.check(not unread, "read: every declaration of the headers of the four OSes", "; ".join(unread))
    each = [(system, feature, declared) for system, features in found.items() for feature, declared in features.items()]
    functions = [(system, declared, name, split(text)[1]) for system, _, declared in each for name, text in declared["function"].items()]

    def say(name, problems):
        problems = list(problems)
        rep.check(not problems and functions, name, "; ".join(problems) or "nothing was read")
    say(f"feature: every name begins with its feature ({len(functions)} functions)", (p for item in each for p in feature_problems(*item)))
    say("async: _async exactly when it takes a completion",
        with_exceptions((((system, name), breaks_async(name, taken)) for system, _, name, taken in functions), NOT_ASYNC, "NOT_ASYNC"))
    say("order: handle, input, callback, user_data, release, outputs", with_exceptions(
        (((system, name), breaks_order(name, taken, [t for t, text in declared["typedef"].items() if text.startswith("struct ")]))
         for system, declared, name, taken in functions), OTHER_ORDER, "OTHER_ORDER"))
    say("types: _fn and ntk_<feature>_error", (p for item in each for p in type_problems(*item)))
    other, returned, taken, compared = shared(found)
    say(f"shared: the same kind and value on every OS ({compared} names)", other)
    say("shared: the same return type on every OS", with_exceptions(returned, OTHER_RETURN, "OTHER_RETURN"))
    say("shared: the same parameters on every OS", with_exceptions(taken, OTHER_PARAMETERS, "OTHER_PARAMETERS"))


def main(argv):
    if argv and (len(argv) != 2 or argv[0] != "--root"):
        print("usage: check_c_names.py [--root <tree>]", file=sys.stderr)
        return 2
    rep = Report("the names of the C ABI")
    check(Path(argv[1]) if argv else ROOT, rep)
    return 0 if rep.dump() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
