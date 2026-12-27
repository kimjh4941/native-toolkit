"""Self-test of scripts/common/api_kotlin.py: the comparison of what android/api_dump writes.

fixtures/api_kotlin/ holds what the tool wrote for Sample.kt. Each case edits those texts the way the tool would
write a change of the source, and says what the comparison must answer. Nothing here needs Gradle.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COMMON))
import api_kotlin  # noqa: E402
from api_common import ADDED, BREAKING, CHANGED, NEW, REMOVED  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "api_kotlin"
P = "com.jonghyunkim.nativetoolkit.extra."


class KotlinTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.texts = {name: (FIXTURES / name).read_text(encoding="utf-8") for name in ("library.jvm.api", "library.source.api")}
        self.texts |= {"capi.jvm.api": "", "capi.source.api": "kotlin 2.2\n"}

    def surface(self, name, texts):
        folder = self.folder / name
        folder.mkdir()
        for file, text in texts.items():
            (folder / file).write_text(text, encoding="utf-8")
        return api_kotlin.read(folder)

    def edited(self, *edits):
        texts = dict(self.texts)
        for kind, before, after in edits:
            file = f"library.{kind}.api"
            self.assertEqual(1, texts[file].count(before), before)
            texts[file] = texts[file].replace(before, after)
        return texts

    def expect(self, edits, *expected):
        old, new = self.surface("old", self.texts), self.surface("new", self.edited(*edits))
        self.assertEqual([], old.problems + new.problems)
        self.new = new
        changes = api_kotlin.compare(old, new)
        self.assertEqual(sorted(expected), sorted((c.level, c.what, c.name.removeprefix(P)) for c in changes), [str(c) for c in changes])

    def test_nothing_changed(self):
        self.expect([])

    def test_the_marks_are_read(self):
        self.expect([])
        self.assertEqual({"ExtraKt.Stopped", "ExtraKt.Stopped()", "ExtraKt.Warned", "ExtraKt.Warned()", "Old", "Mixed.gone", "Mixed.stopped", "Mixed.warned", "Level.HIGH", "Mixed.<init>(kotlin.String, kotlin.Int)",
                          "Mixed.gone()", "Mixed.stopped()", "Mixed.warned(kotlin.String?, kotlin.collections.List<kotlin.String?>)", "Level.HIGH()"},
                         {name.removeprefix(P) for name in self.new.deprecated})

    def test_a_parameter_has_another_name(self):
        self.expect([("source", "act(value: kotlin.Int)", "act(number: kotlin.Int)")], (BREAKING, CHANGED, "Act.act"))

    def test_a_parameter_no_longer_takes_null(self):
        self.expect([("source", "first: kotlin.String?", "first: kotlin.String")], (BREAKING, CHANGED, "Mixed.warned"))

    def test_a_default_is_gone(self):
        self.expect([("source", "count: kotlin.Int = ...", "count: kotlin.Int")], (BREAKING, CHANGED, "Mixed.<init>"))

    def test_a_new_default(self):
        self.expect([("source", "act(value: kotlin.Int)", "act(value: kotlin.Int = ...)")], (ADDED, NEW, "Act.act"))

    def test_a_new_default_with_a_new_name(self):
        self.expect([("source", "act(value: kotlin.Int)", "act(number: kotlin.Int = ...)")], (BREAKING, CHANGED, "Act.act"))

    def test_a_default_moves_to_another_parameter(self):
        self.expect([("source", "(name: kotlin.String, count: kotlin.Int = ...)", "(name: kotlin.String = ..., count: kotlin.Int)")], (BREAKING, CHANGED, "Mixed.<init>"))

    def test_a_function_only_source_can_use_is_gone(self):
        source = self.texts["library.source.api"]
        begin = source.index(f"file {P}ReifiedKt ")
        self.expect([("source", source[begin:source.index("}\n", begin) + 2], "")], (BREAKING, REMOVED, "ReifiedKt"))

    def test_an_alias_that_can_no_longer_be_used(self):
        self.expect([("source", "typealias Warned = kotlin.Int @Deprecated(WARNING)", "typealias Warned = kotlin.Int @Deprecated(ERROR)")], (BREAKING, CHANGED, "ExtraKt.Warned"))

    def test_a_class_moves_to_the_other_aar(self):
        old, texts = self.surface("old", self.texts), dict(self.texts)
        for kind, start in (("source", f"type {P}Single "), ("jvm", f"public final class {P.replace('.', '/')}Single ")):
            text = texts[f"library.{kind}.api"]
            begin = text.index(start)
            block = text[begin:text.index("}\n", begin) + 2]
            texts[f"library.{kind}.api"] = text.replace(block, "")
            texts[f"capi.{kind}.api"] += block
        new = self.surface("new", texts)
        self.assertEqual([], new.problems)
        self.assertEqual([(BREAKING, REMOVED, P + "Single")], [(c.level, c.what, c.name) for c in api_kotlin.compare(old, new)])

    def test_a_class_in_both_aars_is_a_problem(self):
        self.assertNotEqual([], self.surface("twice", self.texts | {"capi.source.api": self.texts["library.source.api"]}).problems)

    def test_a_new_function_to_write_of_a_class_with_a_parent_nobody_here_knows(self):
        self.expect([("source", "  abstract fun title(): kotlin.String\n", "  abstract fun title(): kotlin.String\n  abstract fun more(): kotlin.Int\n")],
                    (ADDED, NEW, "Screen.more"), (BREAKING, CHANGED, "Screen"))

    def test_a_constant_has_another_value(self):
        self.expect([("source", "LIMIT: kotlin.Int = 5", "LIMIT: kotlin.Int = 6")], (BREAKING, CHANGED, "Mixed.Companion.LIMIT"))

    def test_a_function_is_gone_and_is_said_once(self):
        self.expect([("source", "  fun go(): kotlin.Unit\n", ""), ("jvm", "\tpublic final fun go ()V\n", "")], (BREAKING, REMOVED, "Single.go"))

    def test_a_property_is_gone_and_is_said_once(self):
        self.expect([("source", "  var open: kotlin.String?\n", ""), ("jvm", "\tpublic final fun getOpen ()Ljava/lang/String;\n", ""),
                     ("jvm", "\tpublic final fun setOpen (Ljava/lang/String;)V\n", "")], (BREAKING, REMOVED, "Mixed.open"))

    def test_an_overload_is_gone(self):
        self.expect([("source", "  constructor(name: kotlin.String)\n", ""), ("jvm", "\tpublic fun <init> (Ljava/lang/String;)V\n", "")],
                    (BREAKING, REMOVED, "Mixed.<init>(kotlin.String)"))

    def test_a_setter_is_gone(self):
        self.expect([("source", "var open: kotlin.String?", "val open: kotlin.String?"),
                     ("jvm", "\tpublic final fun setOpen (Ljava/lang/String;)V\n", "")], (BREAKING, CHANGED, "Mixed.open"))

    def test_only_a_built_app_misses_it(self):
        self.expect([("jvm", "\tpublic static final fun make ()Lcom/jonghyunkim/nativetoolkit/extra/Mixed;\n", "")], (BREAKING, CHANGED, "Mixed.make"))

    def test_a_class_is_gone_with_what_is_in_it(self):
        source, jvm = self.texts["library.source.api"], self.texts["library.jvm.api"]

        def block(text, start):
            begin = text.index(start)
            return text[begin:text.index("}\n", begin) + 2]
        edits = [("source", block(source, f"type {P}Kind{end} "), "") for end in ("", ".A", ".B")]
        path = P.replace(".", "/")
        edits += [("jvm", block(jvm, one), "") for one in (f"public abstract interface class {path}Kind ", f"public final class {path}Kind$A ", f"public final class {path}Kind$B ")]
        self.expect(edits, (BREAKING, REMOVED, "Kind"))

    def test_a_deprecation_that_stops_the_compiler(self):
        self.expect([("source", "fun stopped(): kotlin.Unit @Deprecated(ERROR)", "fun stopped(): kotlin.Unit @Deprecated(HIDDEN)")], (BREAKING, CHANGED, "Mixed.stopped"))

    def test_a_deprecation_that_warns_is_no_change(self):
        self.expect([("source", "  fun go(): kotlin.Unit", "  fun go(): kotlin.Unit @Deprecated(WARNING)")])
        self.assertIn(P + "Single.go", self.new.deprecated)

    def test_the_deprecation_of_one_overload_is_not_of_the_others(self):
        self.expect([])
        self.assertNotIn(P + "Mixed.<init>", self.new.deprecated)
        self.assertNotIn(P + "Mixed.<init>(kotlin.String)", self.new.deprecated)

    def test_a_new_function(self):
        self.expect([("source", "  fun go(): kotlin.Unit\n", "  fun go(): kotlin.Unit\n  fun more(): kotlin.Unit\n"),
                     ("jvm", "\tpublic final fun go ()V\n", "\tpublic final fun go ()V\n\tpublic final fun more ()V\n")], (ADDED, NEW, "Single.more"))

    def test_a_new_entry_of_an_enum(self):
        self.expect([("source", "  entry LOW\n", "  entry LOW\n  entry MIDDLE\n")], (ADDED, NEW, "Level.MIDDLE"))

    def test_a_new_function_an_app_has_to_write(self):
        self.expect([("source", "  open fun extra(): kotlin.Int\n", "  open fun extra(): kotlin.Int\n  abstract fun more(): kotlin.Int\n")],
                    (ADDED, NEW, "Plan.more"), (BREAKING, CHANGED, "Plan"))

    def test_a_function_with_a_body_an_app_has_to_write_now(self):
        self.expect([("source", "  open fun extra(): kotlin.Int\n", "  abstract fun extra(): kotlin.Int\n")], (BREAKING, CHANGED, "Plan.extra"), (BREAKING, CHANGED, "Plan"))

    def test_a_new_parent_of_the_library_with_something_to_write(self):
        self.expect([("source", "Base = abstract class : kotlin.Any", f"Base = abstract class : kotlin.Any & {P}Act")],
                    (ADDED, NEW, "Base"), (BREAKING, CHANGED, "Base"))

    def test_a_new_parent_with_nothing_to_write(self):
        self.expect([("source", "Base = abstract class : kotlin.Any", f"Base = abstract class : kotlin.Any & {P}Single")], (ADDED, NEW, "Base"))

    def test_a_new_parent_nobody_here_knows(self):
        self.expect([("source", "Base = abstract class : kotlin.Any", "Base = abstract class : kotlin.Any & java.lang.Runnable")],
                    (ADDED, NEW, "Base"), (BREAKING, CHANGED, "Base"))

    def test_a_new_parent_of_a_final_class(self):
        self.expect([("source", "Single = final object : kotlin.Any", "Single = final object : kotlin.Any & java.lang.Runnable")], (ADDED, NEW, "Single"))

    def test_a_parent_is_gone(self):
        self.expect([("source", f"Kind.A = final data object : {P}Kind", "Kind.A = final data object : kotlin.Any")],
                    (ADDED, NEW, "Kind.A"), (BREAKING, CHANGED, "Kind.A"))

    def test_a_class_can_no_longer_be_extended(self):
        self.expect([("source", "Base = abstract class", "Base = final class")], (BREAKING, CHANGED, "Base"))

    def test_a_class_can_be_extended_now(self):
        self.expect([("source", "Mixed = final class", "Mixed = open class")], (ADDED, NEW, "Mixed"))

    def test_a_newer_kotlin(self):
        self.expect([("source", "kotlin 2.2\n", "kotlin 2.3\n")], (ADDED, NEW, "Kotlin of library"))

    def test_what_cannot_be_read_is_a_problem(self):
        for number, (kind, before, after) in enumerate((
                ("source", "kotlin 2.2\n", ""), ("source", "  fun go(): kotlin.Unit\n", "  what go\n"),
                ("source", "  fun go(): kotlin.Unit\n}\n", "  fun go(): kotlin.Unit\n"), ("jvm", "\tpublic final fun go ()V\n", "\tpublic odd go\n"),
                ("jvm", "public final class com/jonghyunkim/nativetoolkit/extra/Single {", "public thing Single {"))):
            self.assertNotEqual([], self.surface(f"odd{number}", self.edited((kind, before, after))).problems, after)
        self.assertNotEqual([], api_kotlin.read(self.folder / "nowhere").problems)


MANIFEST = """<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.example.library">
<uses-sdk android:minSdkVersion="31" />
<uses-permission android:name="android.permission.A" />
</manifest>
"""


PROPERTIES = "minCompileSdk=36\nminCompileSdkExtension=0\nminAndroidGradlePluginVersion=1.0.0\ncoreLibraryDesugaringEnabled=false\n"


class ResourceTests(unittest.TestCase):
    TEXTS = {"R.txt": "int string hello 0x0\nint style Host 0x0\n", "AndroidManifest.xml": MANIFEST,
             "aar-metadata.properties": PROPERTIES}

    def surface(self, **texts):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        for aar in api_kotlin.AARS:
            (folder / aar).mkdir()
            for name, text in (self.TEXTS | ({} if aar == "capi" else texts)).items():
                (folder / aar / name).write_text(text, encoding="utf-8")
        return api_kotlin.Resources.read(folder)

    def expect(self, texts, *expected):
        old, new = self.surface(), self.surface(**texts)
        self.assertEqual([], old.problems + new.problems)
        self.assertEqual(sorted(expected, key=str), sorted(((c.level, c.what, c.name) for c in api_kotlin.Resources.compare(old, new)), key=str))

    def test_resources(self):
        self.expect({})
        self.expect({"R.txt": "int string hello 0x0\n"}, (BREAKING, REMOVED, "style/Host"))
        self.expect({"R.txt": "int string hello 0x0\nint style Host 0x0\nint xml paths 0x0\n"}, (ADDED, NEW, "xml/paths"))

    def test_the_least_versions(self):
        self.expect({"AndroidManifest.xml": MANIFEST.replace("31", "33")}, (ADDED, NEW, "library minSdk"))
        self.expect({"AndroidManifest.xml": MANIFEST.replace("31", "30")})
        self.expect({"aar-metadata.properties": PROPERTIES.replace("=36", "=37").replace("1.0.0", "8.10.0")},
                    (ADDED, NEW, "library minCompileSdk"), (ADDED, NEW, "library minAndroidGradlePluginVersion"))

    def test_what_else_an_app_has_to_build_with(self):
        self.expect({"aar-metadata.properties": PROPERTIES.replace("Extension=0", "Extension=2")}, (ADDED, NEW, "library minCompileSdkExtension"))
        self.expect({"aar-metadata.properties": PROPERTIES.replace("Enabled=false", "Enabled=true")}, (ADDED, NEW, "library coreLibraryDesugaringEnabled"))

    def test_the_package_of_the_resources(self):
        self.expect({"AndroidManifest.xml": MANIFEST.replace("com.example.library", "com.example.other")}, (BREAKING, CHANGED, "the package of R"))

    def test_a_permission_is_only_told(self):
        self.expect({"AndroidManifest.xml": MANIFEST.replace("permission.A", "permission.B")},
                    (None, CHANGED, "android.permission.A"), (None, CHANGED, "android.permission.B"))

    def test_what_cannot_be_read_is_a_problem(self):
        self.assertEqual(1, len(self.surface(**{"AndroidManifest.xml": "<manifest>"}).problems))
        self.assertEqual(1, len(self.surface(**{"aar-metadata.properties": ""}).problems))
        self.assertEqual(2, len(api_kotlin.Resources.read("/nowhere").problems))


if __name__ == "__main__":
    unittest.main()
