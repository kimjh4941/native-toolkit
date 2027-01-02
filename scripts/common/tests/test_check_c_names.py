"""Self-tests of scripts/common/check_c_names.py: each case adds one declaration to a copy of the real headers, and only
the check it breaks fails."""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/common"))
import check_c_names as names  # noqa: E402

DONE = "ntk_share_sent_fn callback, void* user_data, ntk_release_fn release"


class Names(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for path in names.HEADERS.values():
            shutil.copytree(ROOT / path, self.root / path)

    def header(self, system, feature):
        return self.root / names.HEADERS[system] / f"{feature}.h"

    def edit(self, system, feature, old, new):
        path = self.header(system, feature)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, old)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def add(self, system, feature, declaration):
        with open(self.header(system, feature), "a", encoding="utf-8") as header:
            header.write(f"\n{declaration}\n")

    def run_check(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = names.main(["--root", str(self.root)])
        return code, [line.strip() for line in out.getvalue().splitlines() if line.strip().startswith("FAIL")]

    def only(self, which, *said):
        code, failed = self.run_check()
        self.assertEqual((code, len(failed)), (1, 1), failed)
        self.assertTrue(failed[0].startswith(f"FAIL {which}"), failed[0])
        for text in said:
            self.assertIn(text, failed[0])

    def added(self, which, declaration, *said, system="ios", feature="Share"):
        """One declaration that only `which` does not pass. The next case starts from the header as it was."""
        path = self.header(system, feature)
        before = path.read_bytes()
        self.add(system, feature, declaration)
        self.only(which, *said)
        path.write_bytes(before)

    def test_todays_headers_pass(self):
        self.assertEqual(self.run_check(), (0, []))

    def test_what_follows_the_rules_passes(self):
        self.add("ios", "Share", f"""typedef struct ntk_share_box ntk_share_box;
typedef void (NTK_CALL* ntk_share_sent_fn)(void* user_data, ntk_share_error error);
typedef void (NTK_CALL* ntk_share_box_fn)(void* user_data, ntk_share_box* box);
ntk_share_error NTK_CALL ntk_share_box_create(const char* name, ntk_share_box** out_box);
ntk_share_error NTK_CALL ntk_share_box_set_name(ntk_share_box* box, const char* name);
ntk_share_error NTK_CALL ntk_share_send_box_async(const ntk_share_box* box, const char* to, {DONE}, uint64_t* out_request_id);
ntk_share_error NTK_CALL ntk_share_add_box_listener(ntk_share_box_fn callback, void* user_data, ntk_release_fn release);
ntk_share_error NTK_CALL ntk_share_add_lid_listener_async(ntk_share_box_fn callback, ntk_share_sent_fn done, void* user_data, ntk_release_fn release);
enum {{ NTK_SHARE_BOX_SMALL = 0, NTK_SHARE_BOX_LARGE = 1 }};""")
        self.assertEqual(self.run_check(), (0, []))

    def test_a_name_without_its_feature(self):
        self.added("feature", "int32_t NTK_CALL ntk_send(void);", "ios ntk_send is in Share.h")
        self.added("feature", "enum { NTK_SEND_NOW = 0 };", "NTK_SEND_NOW")
        self.added("feature", "typedef struct ntk_box ntk_box;", "ntk_box")
        self.added("feature", "typedef struct ntk_box { int32_t a; } ntk_box;", "ntk_box")

        self.added("feature", "#define NTK_SEND_LIMIT 32", "NTK_SEND_LIMIT")
        self.added("feature", "#define BUFFER_LIMIT 32", "BUFFER_LIMIT is in Common.h", feature="Common")

    def test_an_os_in_the_name_of_a_feature(self):
        self.added("feature", "int32_t NTK_CALL ntk_share_ios_send(void);", "has an OS in its name")
        self.added("feature", "int32_t NTK_CALL ntk_clipboard_windows_send(void);", "has an OS in its name", system="windows", feature="Clipboard")

    def test_async(self):
        self.add("ios", "Share", "typedef void (NTK_CALL* ntk_share_sent_fn)(void* user_data);")
        self.added("async", f"ntk_share_error NTK_CALL ntk_share_send({DONE});", "ios ntk_share_send: takes a completion")
        self.added("async", "ntk_share_error NTK_CALL ntk_share_send_async(const char* text);", "ends in _async and takes no completion")
        self.added("async", f"ntk_share_error NTK_CALL ntk_share_add_box_listener_async({DONE});", "ends in _async and takes no completion")
        self.added("async", "ntk_share_error NTK_CALL ntk_share_add_box_listener(ntk_share_sent_fn callback, ntk_share_sent_fn done, void* user_data, "
                   "ntk_release_fn release);", "does not end in _async")

    def test_order(self):
        self.add("ios", "Share", "typedef void (NTK_CALL* ntk_share_sent_fn)(void* user_data);\ntypedef struct ntk_share_box ntk_share_box;")
        for name, parameters, said in (
                ("box_set_name", "const char* name, ntk_share_box* box", "box, which it is named after, is not first"),
                ("send", "const char* text, ntk_share_box* box", "box, a handle that is not const, is not first"),
                ("get_text", "char* out_text, int32_t size", "an output is not last"),
                ("send_async", "ntk_share_sent_fn callback, void* user_data", "not callback, user_data, release"),
                ("send_async", "ntk_share_sent_fn callback, ntk_release_fn release, void* user_data", "not callback, user_data, release"),
                ("send_async", "ntk_share_sent_fn callback, void* context, ntk_release_fn release", "not callback, user_data, release"),
                ("send_async", "ntk_share_sent_fn callback, int32_t a, ntk_share_sent_fn done, void* user_data, ntk_release_fn release", "not callback"),
                ("send_async", "ntk_share_sent_fn done, void* user_data, ntk_release_fn release", "no callback is named callback"),
                ("send_async", f"{DONE}, const char* text", "something other than an output"),
                ("keep", "void* user_data, ntk_release_fn release", "a release without a callback")):
            with self.subTest(parameters):
                self.added("order", f"ntk_share_error NTK_CALL ntk_share_{name}({parameters});", said)

    def test_types(self):
        self.added("types", "typedef void (NTK_CALL* ntk_share_sent)(void* user_data);", "does not end in _fn")
        self.added("types", "typedef int32_t ntk_share_sent_fn;", "is not a callback")
        self.added("types", "typedef int32_t ntk_share_send_error;", "is not ntk_share_error")
        self.added("types", "typedef ntk_share_sent_fn ntk_share_heard;", "another name for the callback ntk_share_sent_fn", system="android")
        self.added("types", "typedef ntk_share_sent_fn const ntk_share_heard;", "another name for the callback", system="android")
        self.added("types", "ntk_dialog_error NTK_CALL ntk_share_send(void);", "returns ntk_dialog_error")

    def test_shared_names(self):
        self.add("mac", "Share", "int32_t NTK_CALL ntk_share_send(const char* text, int32_t count);\nenum { NTK_SHARE_TO_ALL = 1 };\n"
                 "#define NTK_SHARE_LIMIT 32\n"
                 "typedef int32_t ntk_share_whom;")
        self.added("shared: the same kind", "enum { NTK_SHARE_TO_ALL = 2 };", "NTK_SHARE_TO_ALL: ios 2, mac 1")
        self.added("shared: the same kind", "#define NTK_SHARE_LIMIT 64", "ios 64, mac 32")
        self.added("shared: the same kind", "typedef uint32_t ntk_share_whom;", "ios uint32_t, mac int32_t")
        self.added("shared: the same kind", "typedef struct ntk_share_whom { int32_t a; } ntk_share_whom;", "ios struct, mac typedef")
        self.added("shared: the same return", "void NTK_CALL ntk_share_send(const char* text, int32_t count);", "ios void, mac int32_t")
        self.added("shared: the same parameters", "int32_t NTK_CALL ntk_share_send(const char* text);", "ios (const char*), mac (const char*, int32_t)")
        self.add("ios", "Share", "int32_t NTK_CALL ntk_share_send(const char* what, int32_t how_many);")  # the names of the parameters do not matter
        self.assertEqual(self.run_check(), (0, []))

    def test_windows_has_the_numbers_of_the_others(self):
        self.add("windows", "Dialog", "enum { NTK_DIALOG_KIND_X = 1, NTK_DIALOG_ERROR_X = 90 };")
        for name, value in (("NTK_DIALOG_KIND_X", 2), ("NTK_DIALOG_ERROR_X", 91)):
            with self.subTest(name):
                self.added("shared: the same kind", f"enum {{ {name} = {value} }};", name, system="ios", feature="Dialog")

    def test_an_entry_nothing_needs(self):
        for table, which, key in (("NOT_ASYNC", "async", ("ios", "ntk_share_cancel")), ("OTHER_ORDER", "order", ("ios", "ntk_share_gone")),
                                  ("OTHER_RETURN", "shared: the same return", "ntk_string_free"),
                                  ("OTHER_PARAMETERS", "shared: the same parameters", "ntk_string_free")):
            with self.subTest(table), unittest.mock.patch.dict(getattr(names, table), {key: "why"}):
                self.only(which, f"is in {table} and does not need it")

    def test_every_entry_is_needed(self):
        for table, which in (("NOT_ASYNC", "async"), ("OTHER_ORDER", "order"), ("OTHER_RETURN", "shared: the same return"),
                             ("OTHER_PARAMETERS", "shared: the same parameters")):
            for key in list(getattr(names, table)):
                with self.subTest(key), unittest.mock.patch.dict(getattr(names, table)):
                    del getattr(names, table)[key]
                    self.only(which, key if isinstance(key, str) else key[1])

    def test_what_cannot_be_read(self):
        self.added("read", "int32_t ntk_share_without_the_call(void);", "ios Share.h: int32_t ntk_share_without_the_call(void)")
        self.added("read", '#include "../Extra.h"', 'ios Share.h includes "../Extra.h"')
        self.added("read", "# include <NativeToolkitC/Dialog.h> /* x */", "includes <NativeToolkitC/Dialog.h>", system="android")
        nested = self.header("ios", "Share").parent / "Share/Extra.h"
        nested.parent.mkdir()
        nested.write_text("int32_t NTK_CALL ntk_extra_more(void);\n")
        self.only("read", "ios Share/Extra.h: not a header of the folder itself")
        shutil.rmtree(nested.parent)
        shutil.rmtree(self.root / names.HEADERS["windows"])
        code, failed = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(failed[0].startswith("FAIL read") and "no header in windows/" in failed[0], failed)

    def test_a_wrong_call(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for wrong in (["ios"], ["--root"], ["--strict", "x"]):
                self.assertEqual(names.main(wrong), 2)

    def test_the_rules_are_where_the_script_says(self):
        rules = (ROOT / "agent-rules/coding-rules/common.md").read_text(encoding="utf-8")
        self.assertRegex(rules, re.compile(r"^### 名前の付け方$", re.M))
        self.assertIn("check_c_names.py", rules)


if __name__ == "__main__":
    unittest.main()
