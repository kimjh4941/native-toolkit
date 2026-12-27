"""Self-test of scripts/common/check_api.py and its readers of C and C++ (api_c.py, api_cpp.py).

Each case changes one thing in a small API and says what the comparison must answer. They need clang from Xcode and
are skipped where there is none. The readers of Kotlin and Swift have test files of their own.
"""

import contextlib
import datetime
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COMMON))
import api_c  # noqa: E402
import api_cpp  # noqa: E402
import check_api  # noqa: E402
from api_common import ADDED, BREAKING, CHANGED, NEW, REMOVED  # noqa: E402

COMMON_H = """#ifndef NATIVETOOLKITC_COMMON_H
#define NATIVETOOLKITC_COMMON_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#if defined(_MSC_VER)
#define NTK_CALL __cdecl
#else
#define NTK_CALL
#endif
/** The major version. */
#define NTK_VERSION_MAJOR 2
#define NTK_VERSION_MINOR 0
#define NTK_VERSION_PATCH 0
#define NTK_VERSION 0x020000
#define NTK_LIMIT 16
/** A result. */
typedef int32_t ntk_error;
/** Told when it ends. */
typedef void (NTK_CALL *ntk_done_fn)(void* context, ntk_error error);
#ifdef __cplusplus
}
#endif
#endif
"""
DIALOG_H = """#ifndef NATIVETOOLKITC_DIALOG_H
#define NATIVETOOLKITC_DIALOG_H
#include "Common.h"
#ifdef __cplusplus
extern "C" {
#endif
#pragma pack(push, 8)
enum {
    /** It worked. */
    NTK_DIALOG_OK = 0,
    NTK_DIALOG_BUSY = 3,
};
/** The options. */
typedef struct ntk_dialog_options {
    uint32_t struct_size;
    int32_t flags;
    /** The title. */
    const char* title;
} ntk_dialog_options;
typedef struct ntk_dialog_place {
    int32_t x;
    int32_t y;
} ntk_dialog_place;
#pragma pack(pop)
/** Shows it. */
ntk_error NTK_CALL ntk_dialog_show(const char* text, const ntk_dialog_options* options, ntk_done_fn done, void* context);
/** Hides it. */
void NTK_CALL ntk_dialog_hide(void);
#ifdef __cplusplus
}
#endif
#endif
"""
OTHER_H = """#ifndef NATIVETOOLKITC_OTHER_H
#define NATIVETOOLKITC_OTHER_H
#include "Common.h"
#ifdef __cplusplus
extern "C" {
#endif
void NTK_CALL ntk_dialog_hide(void);
#ifdef __cplusplus
}
#endif
#endif
"""
C_HEADERS = {"Common.h": COMMON_H, "Dialog.h": DIALOG_H}

STAMP_H = """#pragma once
#define NATIVETOOLKIT_VERSION_MAJOR 2
#define NATIVETOOLKIT_ABI_VERSION "1"
"""
THING_H = """#pragma once
#include <cstdint>
#include <memory>
#include <string>
#include "NativeToolkit/Stamp.h"
struct HWND__;
namespace NativeToolkit {
template <class T> struct Box { T value{}; };
namespace detail { struct Hidden { int a; }; }
/// The kinds.
enum class Kind : uint32_t { First, Second, Third = 7, Fourth };
struct Options {
    bool quiet = false;  ///< Quiet.
    int  times = 1;
};
using Text = std::wstring;
class Shape {
public:
    virtual ~Shape() = default;
    virtual int Area() const = 0;
    virtual int Sides() const { return 0; }
};
class Session {
public:
    Session();
    Session(Session&& other) noexcept;
    Session(const Session&) = delete;
    /// Copies it.
    bool Copy(const std::wstring& text, Options options = {}) const;
    int  Count(int a);
    int  Count(double a);
    static Session Open(int port);
    template <class T> void Put(T value) { (void)value; }
protected:
    void Inside();
private:
    int state_ = 0;
};
class Plain {
public:
    int a = 0;
private:
    int b = 0;
};
inline constexpr int kLimit = 4;
bool Start(int level = 2);
}
"""
CPP_HEADERS = {"Stamp.h": STAMP_H, "Thing.h": THING_H}


def has_clang():
    try:
        return subprocess.run(["xcrun", "--find", "clang++"], capture_output=True, check=False).returncode == 0
    except OSError:
        return False


class Case(unittest.TestCase):
    reader, originals, kept = None, {}, ""
    unchanged = {}  # the surface of the originals, read once for each reader

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)

    def surface(self, name, headers):
        folder = self.folder / name / self.kept
        folder.mkdir(parents=True)
        for header, text in headers.items():
            (folder / header).write_text(text, encoding="utf-8")
        return self.reader.read(folder)

    def between(self, before, after):
        old, new = (self.reader.read(self.write(headers)) for headers in (before, after))
        self.assertEqual([], old.problems + new.problems)
        return [(change.level, change.what, change.name) for change in self.reader.compare(old, new)]

    def read(self, headers):
        return self.reader.read(self.write(headers))

    def write(self, headers):
        folder = Path(tempfile.mkdtemp(dir=self.folder)) / self.kept
        folder.mkdir()
        for header, text in headers.items():
            (folder / header).write_text(text, encoding="utf-8")
        return folder

    def changed(self, *edits, added=None, without=()):
        """The changes after replacing text (header, old, new), adding headers, and leaving headers out."""
        headers = dict(self.originals)
        for header, before, after in edits:
            self.assertEqual(1, headers[header].count(before), before)
            headers[header] = headers[header].replace(before, after)
        headers.update(added or {})
        for name in without:
            del headers[name]
        if self.reader not in Case.unchanged:
            Case.unchanged[self.reader] = self.surface("old", self.originals)
        old, new = Case.unchanged[self.reader], self.read(headers)
        self.assertEqual([], old.problems + new.problems)
        self.new = new
        return self.reader.compare(old, new)

    def expect(self, changes, *expected):
        self.assertEqual(sorted(expected, key=str), sorted(((change.level, change.what, change.name) for change in changes), key=str),
                         [str(change) for change in changes])


@unittest.skipUnless(has_clang(), "needs clang from Xcode")
class CTests(Case):
    reader, originals, kept = api_c, C_HEADERS, "NativeToolkitC"

    def test_nothing_changed(self):
        self.expect(self.changed())

    def test_names_of_parameters_are_a_note(self):
        """They ask for no version; but two of one type that change places show in nothing else."""
        self.expect(self.changed(("Dialog.h", "const char* text,", "const char *message,")), (None, CHANGED, "ntk_dialog_show"))
        found, = self.changed(("Common.h", "void* context, ntk_error error", "void* user, ntk_error error"))
        self.assertEqual("changed ntk_done_fn: its parameters have other names: (context, error) -> (user, error)", str(found))

    def test_comments_and_the_version_are_no_change(self):
        self.expect(self.changed(("Dialog.h", "/** Shows it. */", "/** Shows the dialog. */"),
                                 ("Common.h", "NTK_VERSION_MAJOR 2", "NTK_VERSION_MAJOR 3"),
                                 ("Common.h", "0x020000", "0x030000")))

    def test_a_function_is_gone(self):
        self.expect(self.changed(("Dialog.h", "void NTK_CALL ntk_dialog_hide(void);", "")), (BREAKING, REMOVED, "ntk_dialog_hide"))

    def test_a_parameter_has_another_type(self):
        self.expect(self.changed(("Dialog.h", "const char* text", "char* text")), (BREAKING, CHANGED, "ntk_dialog_show"))

    def test_a_function_returns_something_else(self):
        self.expect(self.changed(("Dialog.h", "void NTK_CALL ntk_dialog_hide", "ntk_error NTK_CALL ntk_dialog_hide")),
                    (BREAKING, CHANGED, "ntk_dialog_hide"))

    def test_a_callback_and_a_type_change(self):
        self.expect(self.changed(("Common.h", "void* context, ntk_error error", "void* context"),
                                 ("Common.h", "typedef int32_t ntk_error", "typedef uint32_t ntk_error")),
                    (BREAKING, CHANGED, "ntk_done_fn"), (BREAKING, CHANGED, "ntk_error"))

    def test_a_constant_has_another_value(self):
        self.expect(self.changed(("Dialog.h", "NTK_DIALOG_BUSY = 3", "NTK_DIALOG_BUSY = 4")), (BREAKING, CHANGED, "NTK_DIALOG_BUSY"))

    def test_a_define_has_another_value(self):
        self.expect(self.changed(("Common.h", "NTK_LIMIT 16", "NTK_LIMIT 32")), (BREAKING, CHANGED, "NTK_LIMIT"))

    def test_a_field_at_the_end_of_a_sized_struct(self):
        self.expect(self.changed(("Dialog.h", "    const char* title;\n", "    const char* title;\n    int32_t depth;\n")),
                    (ADDED, NEW, "ntk_dialog_options.depth"))

    def test_a_field_before_the_end_of_a_sized_struct(self):
        self.expect(self.changed(("Dialog.h", "    int32_t flags;\n", "    int32_t depth;\n    int32_t flags;\n")),
                    (BREAKING, CHANGED, "ntk_dialog_options"))

    def test_a_field_is_gone(self):
        self.expect(self.changed(("Dialog.h", "    int32_t y;\n", "")),
                    (BREAKING, CHANGED, "ntk_dialog_place"), (BREAKING, REMOVED, "ntk_dialog_place.y"))

    def test_a_define_is_written_another_way(self):
        self.expect(self.changed(("Common.h", "NTK_LIMIT 16", "NTK_LIMIT (0x10)")))

    def test_a_field_at_the_end_of_a_fixed_struct(self):
        self.expect(self.changed(("Dialog.h", "    int32_t y;\n", "    int32_t y;\n    int32_t z;\n")), (BREAKING, CHANGED, "ntk_dialog_place"))

    def test_additions(self):
        self.expect(self.changed(("Dialog.h", "NTK_DIALOG_BUSY = 3,", "NTK_DIALOG_BUSY = 3,\n    NTK_DIALOG_LATE = 4,"),
                                 ("Common.h", "#define NTK_LIMIT 16", "#define NTK_LIMIT 16\n#define NTK_OTHER 1"),
                                 ("Dialog.h", "/** Hides it. */", "int32_t NTK_CALL ntk_dialog_count(void);\n/** Hides it. */"),
                                 added={"Share.h": OTHER_H.replace("OTHER", "SHARE").replace("void NTK_CALL ntk_dialog_hide(void)", "typedef struct ntk_share ntk_share")}),
                    (ADDED, NEW, "NTK_DIALOG_LATE"), (ADDED, NEW, "NTK_OTHER"), (ADDED, NEW, "ntk_dialog_count"),
                    (ADDED, NEW, "Share.h"), (ADDED, NEW, "ntk_share"))

    def test_a_header_is_gone(self):
        found = self.changed(without=["Dialog.h"])
        self.assertIn((BREAKING, REMOVED, "Dialog.h"), [(c.level, c.what, c.name) for c in found])
        self.assertIn((BREAKING, REMOVED, "ntk_dialog_show"), [(c.level, c.what, c.name) for c in found])

    def test_a_declaration_moves_to_a_header_that_is_included(self):
        move = "void NTK_CALL ntk_dialog_hide(void);\n"
        self.expect(self.changed(("Dialog.h", move, ""), ("Common.h", "/** Told when it ends. */", move + "/** Told when it ends. */")))

    def test_a_declaration_moves_out_of_reach(self):
        self.expect(self.changed(("Dialog.h", "void NTK_CALL ntk_dialog_hide(void);", ""),
                                 added={"Other.h": OTHER_H}),
                    (BREAKING, CHANGED, "ntk_dialog_hide"), (ADDED, NEW, "Other.h"))

    def test_deprecations(self):
        self.changed(("Dialog.h", "/** Hides it. */", "/** @deprecated Use ntk_dialog_close. */"),
                     ("Dialog.h", "/** It worked. */", "/** @deprecated Never given. */"),
                     ("Dialog.h", "/** The title. */", "/** @deprecated Not shown. */"),
                     ("Dialog.h", "/** The options. */", "/** @deprecated Pass NULL. */"),
                     ("Common.h", "#define NTK_LIMIT 16", "/// @deprecated No limit.\n#define NTK_LIMIT 16"),
                     ("Common.h", "/** Told when it ends. */", "/**\n * Told.\n * @deprecated Poll.\n */"))
        self.assertEqual({"ntk_dialog_hide", "NTK_DIALOG_OK", "ntk_dialog_options.title", "ntk_dialog_options", "NTK_LIMIT",
                          "ntk_done_fn"}, self.new.deprecated)

    def test_a_deprecation_that_cannot_be_read_is_a_problem(self):
        for old, new in (("NTK_DIALOG_BUSY = 3,", "NTK_DIALOG_BUSY = 3, /**< @deprecated */"),
                         ("void NTK_CALL ntk_dialog_hide(void);\n", "void NTK_CALL ntk_dialog_hide(void);\n/** @deprecated */\n")):
            surface = self.surface(f"mark{len(new)}", {**C_HEADERS, "Dialog.h": DIALOG_H.replace(old, new)})
            self.assertEqual(1, sum("@deprecated" in problem for problem in surface.problems), surface.problems)

    def test_what_cannot_be_read_is_a_problem(self):
        for number, (header, before, after) in enumerate((
                ("Dialog.h", "NTK_CALL ntk_dialog_hide", "ntk_dialog_hide"),              # no calling convention
                ("Dialog.h", "void NTK_CALL ntk_dialog_hide(void);", "#if 0\nvoid NTK_CALL ntk_dialog_hide(void);\n#endif"),
                ("Dialog.h", 'extern "C" {', "namespace x {"),                              # C++ callers no longer link
                ("Dialog.h", "pack(push, 8)", "pack(push, 4)"),
                ("Dialog.h", "typedef struct ntk_dialog_place", "#pragma pack(pop)\ntypedef struct ntk_dialog_place"),
                ("Dialog.h", '#include "Common.h"\n', ""),                                  # it no longer compiles alone
                ("Dialog.h", "/** Hides it. */", "uint32_t NTK_CALL ntk_dialog_hide(void);"),  # declared twice
                ("Common.h", "NTK_CALL __cdecl", "NTK_CALL __stdcall"),
                ("Common.h", "#if defined(_MSC_VER)", "#if defined(_WIN64)"))):
            texts = dict(C_HEADERS)
            self.assertIn(before, texts[header])
            texts[header] = texts[header].replace(before, after)
            self.assertNotEqual([], self.surface(f"odd{number}", texts).problems, after)

    def test_a_folder_without_headers(self):
        self.assertEqual(["no C header to read"], api_c.read(self.folder / "nowhere").problems)


@unittest.skipUnless(has_clang(), "needs clang++ from Xcode")
class CppTests(Case):
    reader, originals, kept = api_cpp, CPP_HEADERS, "NativeToolkit"

    def one(self, before, after, *expected):
        self.expect(self.changed(("Thing.h", before, after)), *expected)

    def test_nothing_changed(self):
        self.one("/// Copies it.", "/// Copies the text.")

    def test_a_parameter_name_private_state_and_a_body_are_no_change(self):
        self.expect(self.changed(("Thing.h", "const std::wstring& text,", "const std::wstring& value,"),
                                 ("Thing.h", "int state_ = 0;", "long state_ = 1;"),
                                 ("Thing.h", "{ return 0; }", "{ return 1; }"),
                                 ("Thing.h", "struct Hidden { int a; }", "struct Hidden { long a; }")))

    def test_a_member_is_gone(self):
        self.one("    static Session Open(int port);\n", "", (BREAKING, REMOVED, "NativeToolkit::Session::Open"))

    def test_an_overload_is_gone(self):
        self.one("    int  Count(double a);\n", "", (BREAKING, REMOVED, "NativeToolkit::Session::Count(double)"))

    def test_an_overload_is_added(self):
        self.one("    int  Count(double a);\n", "    int  Count(double a);\n    int  Count(char a);\n", (ADDED, NEW, "NativeToolkit::Session::Count"))

    def test_a_default_argument_changes(self):
        self.one("int level = 2", "int level = 3", (BREAKING, CHANGED, "NativeToolkit::Start"))

    def test_a_function_returns_something_else(self):
        self.one("bool Start(", "int Start(", (BREAKING, CHANGED, "NativeToolkit::Start"))

    def test_a_function_is_no_longer_static(self):
        self.one("static Session Open", "Session Open", (BREAKING, CHANGED, "NativeToolkit::Session::Open"))

    def test_a_function_is_explicit_now(self):
        self.expect(self.changed(("Thing.h", "    Session();\n", "    explicit Session();\n")), (BREAKING, CHANGED, "NativeToolkit::Session::Session"))

    def test_a_member_is_private_now(self):
        self.one("    int  Count(double a);\n    static", "private:\n    int  Count(double a);\npublic:\n    static",
                 (BREAKING, REMOVED, "NativeToolkit::Session::Count(double)"))

    def test_a_member_is_protected_now(self):
        self.one("    static Session Open(int port);\n", "protected:\n    static Session Open(int port);\npublic:\n",
                 (BREAKING, CHANGED, "NativeToolkit::Session::Open"))

    def before_start(self, line):
        """The headers with a line before the declaration of Start."""
        return {**self.originals, "Thing.h": self.originals["Thing.h"].replace("bool Start(", line + "bool Start(", 1)}

    def test_a_friend_function_is_gone(self):
        line = "    static Session Open(int port);\n"

        def headers(friend):
            return {**self.originals, "Thing.h": self.originals["Thing.h"].replace(line, line + friend)}
        old = headers("    friend int operator+(const Session& a, int b) { return b; }\n")
        name = "NativeToolkit::Session::friend operator+"
        self.assertEqual([(BREAKING, REMOVED, name)], self.between(old, self.originals))
        self.assertEqual([], self.between(old, headers("    friend int operator+(const Session& a, int b) { return b + 1; }\n")))
        self.assertIn((BREAKING, CHANGED, name), self.between(old, headers("    friend int operator+(const Session& a, long b) { return 1; }\n")))

    def test_a_friend_class_is_nobody_s(self):
        self.one("    static Session Open(int port);\n", "    static Session Open(int port);\n    friend class Tester;\n")

    def test_what_auto_becomes(self):
        for written, name in (("inline auto Made() {{ return {}; }}\n", "Made"), ("inline auto Made() -> auto {{ return {}; }}\n", "Made"), ("inline constexpr int from = 5; inline const auto Made = {};\n", "Made")):
            old, new = (self.before_start(written.format(value)) for value in ("5", "5.0"))
            self.assertEqual([(BREAKING, CHANGED, f"NativeToolkit::{name}")], self.between(old, new), written)

    def test_an_auto_nobody_can_read_is_a_problem(self):
        self.assertNotEqual([], self.read(self.before_start("template <typename T> auto Made(T a) { return a; }\n")).problems)
        self.assertEqual([], self.read(self.before_start("template <typename T> auto Made(T a) -> T { return a; }\n")).problems)

    def test_an_enumerator_is_put_in_between(self):
        self.one("First, Second,", "First, Between, Second,", (BREAKING, CHANGED, "NativeToolkit::Kind::Second"), (ADDED, NEW, "NativeToolkit::Kind::Between"))

    def test_the_value_after_an_explicit_one(self):
        self.one("Third = 7", "Third = 8", (BREAKING, CHANGED, "NativeToolkit::Kind::Third"), (BREAKING, CHANGED, "NativeToolkit::Kind::Fourth"))

    def test_an_enumerator_at_the_end(self):
        self.one("Fourth }", "Fourth, Fifth }", (ADDED, NEW, "NativeToolkit::Kind::Fifth"))

    def test_the_type_of_an_enumeration(self):
        self.one("Kind : uint32_t", "Kind : int", (BREAKING, CHANGED, "NativeToolkit::Kind"))

    def test_a_field_at_the_end(self):
        self.one("    int  times = 1;\n", "    int  times = 1;\n    bool late = false;\n", (ADDED, NEW, "NativeToolkit::Options::late"))

    def test_a_field_in_between(self):
        self.one("    int  times = 1;\n", "    bool late = false;\n    int  times = 1;\n",
                 (ADDED, NEW, "NativeToolkit::Options::late"), (BREAKING, CHANGED, "NativeToolkit::Options"))

    def test_fields_change_places(self):
        self.expect(self.changed(("Thing.h", "    bool quiet = false;  ///< Quiet.\n    int  times = 1;\n", "    int  times = 1;\n    bool quiet = false;\n")),
                    (BREAKING, CHANGED, "NativeToolkit::Options"))

    def test_the_initial_value_of_a_field(self):
        self.one("quiet = false", "quiet = true", (BREAKING, CHANGED, "NativeToolkit::Options::quiet"))

    def test_a_new_pure_virtual_function(self):
        self.one("    virtual int Sides()", "    virtual int Corners() const = 0;\n    virtual int Sides()",
                 (ADDED, NEW, "NativeToolkit::Shape::Corners"), (BREAKING, CHANGED, "NativeToolkit::Shape"))

    def test_a_new_virtual_function_with_a_body(self):
        self.one("    virtual int Sides()", "    virtual int Corners() const { return 0; }\n    virtual int Sides()", (ADDED, NEW, "NativeToolkit::Shape::Corners"))

    def test_a_private_member_that_cannot_be_copied(self):
        self.one("    int b = 0;", "    std::unique_ptr<int> b;", (BREAKING, CHANGED, "NativeToolkit::Plain"))

    def test_an_aggregate_gets_a_constructor(self):
        found = self.changed(("Thing.h", "    int  times = 1;\n", "    int  times = 1;\n    Options() {}\n"))
        self.assertIn((BREAKING, CHANGED, "NativeToolkit::Options"), [(c.level, c.what, c.name) for c in found])

    def test_an_overload_is_deleted(self):
        found = self.changed(("Thing.h", "int  Count(double a);", "int  Count(double a) = delete;"))
        self.assertIn((BREAKING, CHANGED, "NativeToolkit::Session::Count"), [(c.level, c.what, c.name) for c in found])

    def test_a_new_overload_that_is_deleted(self):
        self.one("    int  Count(double a);\n", "    int  Count(double a);\n    int  Count(char a) = delete;\n", (BREAKING, CHANGED, "NativeToolkit::Session::Count"))

    def test_a_class_is_final_now(self):
        found = self.changed(("Thing.h", "class Plain {", "class Plain final {"))
        self.assertEqual({(BREAKING, CHANGED, "NativeToolkit::Plain")}, {(c.level, c.what, c.name) for c in found})

    def test_a_class_is_gone_and_is_said_once(self):
        self.one(THING_H[THING_H.index("class Plain {"):THING_H.index("inline constexpr")], "", (BREAKING, REMOVED, "NativeToolkit::Plain"))

    def test_a_new_class_is_said_once(self):
        self.one("inline constexpr int", "struct More { int a = 0; void Go(); More(const More&) = delete; };\ninline constexpr int", (ADDED, NEW, "NativeToolkit::More"))

    def test_an_alias_a_constant_a_template_and_a_macro(self):
        self.expect(self.changed(("Thing.h", "Text = std::wstring", "Text = std::string"), ("Thing.h", "kLimit = 4", "kLimit = 5"),
                                 ("Thing.h", "template <class T> struct Box", "template <class T, int N> struct Box"),
                                 ("Thing.h", "template <class T> void Put(T value)", "template <class T> void Put(T* value)"),
                                 ("Stamp.h", 'ABI_VERSION "1"', 'ABI_VERSION "2"'), ("Stamp.h", "MAJOR 2", "MAJOR 3")),
                    (BREAKING, CHANGED, "NativeToolkit::Text"), (BREAKING, CHANGED, "NativeToolkit::kLimit"),
                    (BREAKING, CHANGED, "NativeToolkit::Box"), (BREAKING, CHANGED, "NativeToolkit::Session::Put"),
                    (ADDED, NEW, "NativeToolkit::Session::Put"), (BREAKING, CHANGED, "NATIVETOOLKIT_ABI_VERSION"))

    def test_a_global_declaration_is_gone(self):
        self.one("struct HWND__;\n", "", (BREAKING, REMOVED, "struct HWND__"))

    def test_deprecations(self):
        self.changed(("Thing.h", "    static Session Open", '    [[deprecated("Use Create.")]] static Session Open'),
                     ("Thing.h", "class Plain {", 'class [[deprecated("Use Shape.")]] Plain {'))
        self.assertEqual({"NativeToolkit::Session::Open", "NativeToolkit::Session::Open(int)", "NativeToolkit::Plain"}, self.new.deprecated)

    def test_the_deprecation_of_one_overload_is_not_of_the_others(self):
        self.changed(("Thing.h", "    int  Count(double a);", "    [[deprecated]] int  Count(double a);"))
        self.assertEqual({"NativeToolkit::Session::Count(double)"}, self.new.deprecated)

    def test_a_function_takes_any_arguments_now(self):
        self.one("bool Start(int level = 2)", "bool Start(int level = 2, ...)", (BREAKING, CHANGED, "NativeToolkit::Start"), (ADDED, NEW, "NativeToolkit::Start"))

    def test_a_template_that_is_no_aggregate_any_more(self):
        self.one("struct Box { T value{}; }", "struct Box { T value{}; private: int more = 0; }", (BREAKING, CHANGED, "NativeToolkit::Box"))

    def test_the_names_of_template_parameters_are_no_change(self):
        self.expect(self.changed(("Thing.h", "template <class T> struct Box { T value{}; }", "template <class Value> struct Box { Value value{}; }"),
                                 ("Thing.h", "template <class T> void Put(T value) { (void)value; }", "template <class V> void Put(V item) { (void)item; }")))

    def test_a_header_no_longer_includes_another(self):
        self.expect(self.changed(("Thing.h", '#include "NativeToolkit/Stamp.h"\n', "")), (BREAKING, CHANGED, "Thing.h"))

    def test_a_declaration_under_a_condition(self):
        surface = self.surface("odd", {**CPP_HEADERS, "Thing.h": THING_H.replace("using Text", "#ifdef _WIN32\nusing Text = int;\n#endif\nusing Texts")})
        self.assertTrue(any("under a condition" in problem for problem in surface.problems), surface.problems)

    def test_a_header_that_does_not_compile_alone(self):
        surface = self.surface("odd", {**CPP_HEADERS, "Zoo.h": "#pragma once\nnamespace NativeToolkit { struct Zoo { Options options; }; }\n"})
        self.assertTrue(any("by itself" in problem for problem in surface.problems), surface.problems)

    def test_a_header_clang_cannot_read(self):
        surface = self.surface("odd", {**CPP_HEADERS, "Thing.h": THING_H.replace("int state_", "Missing state_")})
        self.assertIn("clang cannot read", surface.problems[0])

    def test_a_declaration_of_an_unknown_kind(self):
        surface = self.surface("odd", {**CPP_HEADERS, "Thing.h": THING_H.replace("inline constexpr", "template <class T> concept Any = true;\ninline constexpr")})
        self.assertTrue(any("ConceptDecl" in problem for problem in surface.problems), surface.problems)

    def test_a_folder_without_headers(self):
        self.assertEqual(["no C++ header to read"], api_cpp.read(self.folder / "nowhere").problems)


@unittest.skipUnless(has_clang(), "needs clang from Xcode")
class CommandTests(unittest.TestCase):
    """The command on a small repository whose only OS is Android: the versions, the removals and the baseline."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        parts, oses = check_api.PARTS, check_api.OSES
        self.addCleanup(setattr, check_api, "PARTS", parts)
        self.addCleanup(setattr, check_api, "OSES", oses)
        check_api.PARTS, check_api.OSES = {"android": parts["android"][:1]}, ("android",)
        self.headers_in = {"tree": "android/android_library_capi/src/main/cpp/include/NativeToolkitC", "dist": "android/include/NativeToolkitC",
                           "kept": "android/NativeToolkitC"}
        self.git("init", "-q")
        self.release("1.0.0", "2025-12-01")
        self.dist("1.1.0")
        self.write("1.1.0")
        self.release("1.1.0", "2026-01-10")

    def git(self, *arguments, date="2026-01-10"):
        environment = {"PATH": "/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin", "HOME": str(self.root), "GIT_CONFIG_NOSYSTEM": "1",
                       "GIT_COMMITTER_DATE": f"{date}T12:00:00", "GIT_AUTHOR_DATE": f"{date}T12:00:00"}
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments],
                       check=True, capture_output=True, env=environment)

    def release(self, version, date):
        self.git("add", "-A", date=date)
        self.git("commit", "-q", "-m", version, "--allow-empty", date=date)
        self.git("tag", version, date=date)

    def headers(self, library="2.0.0", dialog=DIALOG_H):
        major, minor, patch = library.split(".")
        return {"Common.h": COMMON_H.replace("MAJOR 2", f"MAJOR {major}").replace("MINOR 0", f"MINOR {minor}").replace("PATCH 0", f"PATCH {patch}"),
                "Dialog.h": dialog}

    def put(self, folder, headers):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for name, text in headers.items():
            (folder / name).write_text(text, encoding="utf-8")

    def tree(self, *arguments, **options):
        self.put(self.root / self.headers_in["tree"], self.headers(*arguments, **options))

    def dist(self, version, *arguments, **options):
        self.put(self.root / "dist" / version / self.headers_in["dist"], self.headers(*arguments, **options))

    def run_command(self, *arguments, today=datetime.date(2026, 12, 27)):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = check_api.main(list(arguments), self.root, today)
        self.output = output.getvalue()
        return status

    def write(self, version):
        self.assertEqual(0, self.run_command("--write", version), self.output)

    def reasons(self, version, names):
        folder = self.root / "api" / version
        folder.mkdir(exist_ok=True)
        (folder / "removals.json").write_text(json.dumps({"android": names}), encoding="utf-8")

    HIDE = "/** Hides it. */\nvoid NTK_CALL ntk_dialog_hide(void);\n"
    MARKED = HIDE.replace("Hides it.", "@deprecated Use nothing.")
    MORE = HIDE + "int32_t NTK_CALL ntk_dialog_count(void);\n"

    def test_no_change_needs_no_version(self):
        self.tree()
        self.assertEqual(0, self.run_command(), self.output)

    def test_an_addition_needs_a_minor_version(self):
        dialog = DIALOG_H.replace(self.HIDE, self.MORE)
        for library, status in (("2.0.0", 1), ("2.0.9", 1), ("2.1.0", 0), ("3.0.0", 0)):
            self.tree(library, dialog=dialog)
            self.assertEqual(status, self.run_command(), library + self.output)

    def test_a_change_needs_a_major_version(self):
        dialog = DIALOG_H.replace("void NTK_CALL ntk_dialog_hide(void)", "int32_t NTK_CALL ntk_dialog_hide(void)")
        for library, status in (("2.9.0", 1), ("3.0.0", 0)):
            self.tree(library, dialog=dialog)
            self.assertEqual(status, self.run_command(), library + self.output)

    def test_a_deprecation_needs_a_minor_version(self):
        dialog = DIALOG_H.replace(self.HIDE, self.MARKED)
        for library, status in (("2.0.1", 1), ("2.1.0", 0)):
            self.tree(library, dialog=dialog)
            self.assertEqual(status, self.run_command(), library + self.output)

    def test_a_removal_without_a_deprecation_or_a_reason(self):
        self.tree("3.0.0", dialog=DIALOG_H.replace(self.HIDE, ""))
        self.assertEqual(1, self.run_command())
        self.assertIn("removed without a deprecation", self.output)
        self.reasons("1.2.0", {"ntk_dialog_hide": " "})
        self.assertEqual(1, self.run_command())
        self.reasons("1.2.0", {"ntk_dialog_hide": "It was never meant to be public."})
        self.assertEqual(0, self.run_command(), self.output)

    def test_a_reason_for_what_is_still_there(self):
        self.tree()
        self.reasons("1.2.0", {"ntk_dialog_hide": "Old."})
        self.assertEqual(1, self.run_command())

    def test_a_deprecated_function_goes_after_a_release_and_six_months(self):
        gone = DIALOG_H.replace(self.HIDE, "")
        self.dist("1.2.0", "2.1.0", dialog=DIALOG_H.replace(self.HIDE, self.MARKED))
        self.write("1.2.0")
        self.release("1.2.0", "2026-03-01")
        self.tree("3.0.0", dialog=gone)
        self.assertEqual(1, self.run_command())
        self.assertIn("no release since", self.output)
        self.dist("1.3.0", "2.1.0", dialog=DIALOG_H.replace(self.HIDE, self.MARKED))
        self.write("1.3.0")
        self.assertEqual({"ntk_dialog_hide": "1.2.0"}, json.loads((self.root / "api/1.3.0/deprecated.json").read_text())["android"])
        self.release("1.3.0", "2026-05-01")
        self.assertEqual(1, self.run_command(today=datetime.date(2026, 8, 31)))
        self.assertIn("less than 6 months", self.output)
        self.assertEqual(0, self.run_command(today=datetime.date(2026, 9, 1)), self.output)

    def test_a_folder_that_was_never_released_is_not_compared_with(self):
        self.dist("1.2.0", "3.0.0", dialog=DIALOG_H.replace(self.HIDE, ""))
        self.write("1.2.0")
        self.tree("3.0.0", dialog=DIALOG_H.replace(self.HIDE, ""))
        self.assertEqual(1, self.run_command())
        self.assertIn("(1.1.0) ->", self.output)
        self.assertIn("removed without a deprecation", self.output)

    def test_the_headers_alone_say_what_a_release_will_need(self):
        parts = check_api.PARTS["android"]
        built = check_api.Part("Kotlin", check_api.api_kotlin, "kotlin", lambda *_: self.fail("it built something"))
        check_api.PARTS = {"android": [*parts, built]}
        self.tree(dialog=DIALOG_H.replace("void NTK_CALL ntk_dialog_hide(void)", "int32_t NTK_CALL ntk_dialog_hide(void)"))
        self.assertEqual(0, self.run_command("--headers"), self.output)
        self.assertIn("breaking: changed ntk_dialog_hide", self.output)
        self.assertIn("At the release the version has to be 3.0.0 or more; it is 2.0.0", self.output)
        self.tree(dialog=DIALOG_H.replace("const char* text,", "const char* message,"))
        self.assertEqual(0, self.run_command("--headers"), self.output)
        self.assertIn("note: changed ntk_dialog_show", self.output)

    def test_the_headers_alone_still_fail_for_a_removal_and_what_cannot_be_read(self):
        self.tree(dialog=DIALOG_H.replace(self.HIDE, ""))
        self.assertEqual(1, self.run_command("--headers"))
        self.assertIn("removed without a deprecation", self.output)
        self.reasons("1.2.0", {"ntk_dialog_hide": "It was never meant to be public.", "Kotlin.name": "Not read here."})
        self.assertEqual(0, self.run_command("--headers"), self.output)
        self.tree(dialog=DIALOG_H.replace("void NTK_CALL ntk_dialog_hide", "void ntk_dialog_hide"))
        self.assertEqual(1, self.run_command("--headers"))
        self.assertIn("cannot read", self.output)

    def test_the_headers_alone_only_say_that_a_deprecation_is_young(self):
        self.dist("1.2.0", "2.1.0", dialog=DIALOG_H.replace(self.HIDE, self.MARKED))
        self.write("1.2.0")
        self.release("1.2.0", "2026-12-01")
        self.tree("2.1.0", dialog=DIALOG_H.replace(self.HIDE, ""))
        self.assertEqual(0, self.run_command("--headers"), self.output)
        self.assertIn("not yet: ntk_dialog_hide: deprecated in 1.2.0", self.output)
        self.assertEqual(1, self.run_command())

    def test_the_last_release_has_to_be_there(self):
        self.tree()
        self.release("1.2.0", "2026-03-01")
        self.assertEqual(1, self.run_command())
        self.assertIn("api/1.2.0/ is not there", self.output)

    def test_a_clone_without_tags(self):
        self.tree()
        self.git("tag", "-d", "1.0.0", "1.1.0")
        self.assertEqual(1, self.run_command())
        self.assertIn("no release tag", self.output)

    def test_a_baseline_that_is_not_what_the_tag_has(self):
        self.tree()
        path = self.root / "api/1.1.0" / self.headers_in["kept"] / "Dialog.h"
        path.write_text(DIALOG_H + "/* more */\n", encoding="utf-8")
        self.assertEqual(1, self.run_command())
        self.assertIn("not what the tag has", self.output)

    def test_a_baseline_read_only_in_part(self):
        self.tree()
        path = self.root / "api/1.1.0/versions.json"
        path.write_text(path.read_text().replace('"C": ', '"C": 9'), encoding="utf-8")
        self.assertEqual(1, self.run_command())
        self.assertIn("declarations read, and versions.json says", self.output)

    def test_what_cannot_be_read_today(self):
        self.tree(dialog=DIALOG_H.replace("void NTK_CALL ntk_dialog_hide", "void ntk_dialog_hide"))
        self.assertEqual(1, self.run_command())
        self.assertIn("cannot read", self.output)

    def test_dist_has_to_match_the_folder_of_its_version(self):
        self.dist("1.2.0", "2.0.1")
        self.assertEqual(1, self.run_command("--dist", "1.2.0"))
        self.assertIn("it is not there; write it", self.output)
        self.write("1.2.0")
        self.assertEqual(0, self.run_command("--dist", "1.2.0"), self.output)
        self.dist("1.2.0", "2.1.0", dialog=DIALOG_H.replace(self.HIDE, self.MORE))
        self.assertEqual(1, self.run_command("--dist", "1.2.0"))
        self.assertIn("is not what dist/1.2.0/ gives", self.output)

    def test_writing_keeps_the_reasons_and_stops_at_a_release(self):
        self.dist("1.2.0", "2.0.1")
        self.reasons("1.2.0", {"x": "y"})
        self.write("1.2.0")
        self.assertTrue((self.root / "api/1.2.0/removals.json").exists())
        self.assertEqual(1, self.run_command("--write", "1.1.0"))
        self.assertIn("not written again", self.output)
        self.assertEqual(1, self.run_command("--write", "1.4.0"))


@unittest.skipUnless(has_clang(), "needs clang from Xcode")
class RealTreeTests(unittest.TestCase):
    def test_the_headers_of_every_os_can_be_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            for os_name, parts in check_api.PARTS.items():
                for part in parts:
                    if part.reader not in (api_c, api_cpp):
                        continue  # those are built first
                    folder = Path(temporary) / os_name / part.kept
                    part.collect(check_api.ROOT, None, folder)
                    surface = part.reader.read(folder)
                    self.assertEqual([], surface.problems, f"{os_name} {part.title}")
                    self.assertGreater(surface.count, 100)


if __name__ == "__main__":
    unittest.main()
