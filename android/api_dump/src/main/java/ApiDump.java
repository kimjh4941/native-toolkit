
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.ServiceLoader;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipInputStream;
import kotlin.metadata.Attributes;
import kotlin.metadata.ClassKind;
import kotlin.metadata.KmAnnotation;
import kotlin.metadata.KmAnnotationArgument;
import kotlin.metadata.KmClass;
import kotlin.metadata.KmClassifier;
import kotlin.metadata.KmConstructor;
import kotlin.metadata.KmDeclarationContainer;
import kotlin.metadata.KmFunction;
import kotlin.metadata.KmProperty;
import kotlin.metadata.KmPropertyAccessorAttributes;
import kotlin.metadata.KmType;
import kotlin.metadata.KmTypeAlias;
import kotlin.metadata.KmTypeParameter;
import kotlin.metadata.KmTypeProjection;
import kotlin.metadata.KmValueParameter;
import kotlin.metadata.KmVariance;
import kotlin.metadata.Modality;
import kotlin.metadata.Visibility;
import kotlin.metadata.jvm.JvmExtensionsKt;
import kotlin.metadata.jvm.JvmFieldSignature;
import kotlin.metadata.jvm.JvmMethodSignature;
import kotlin.metadata.jvm.KotlinClassMetadata;
import org.jetbrains.kotlin.abi.tools.AbiFilters;
import org.jetbrains.kotlin.abi.tools.AbiTools;
import org.jetbrains.kotlin.abi.tools.AbiToolsFactory;
import org.objectweb.asm.AnnotationVisitor;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.FieldVisitor;
import org.objectweb.asm.MethodVisitor;
import org.objectweb.asm.Opcodes;

/**
 * The public API of the classes.jar of an AAR, as two texts.
 *
 * The first is what a built app or library links against, written by JetBrains' abi-tools: it knows what Kotlin
 * calls internal. The second is what a source file is compiled against, from the metadata the Kotlin compiler
 * wrote: the names of parameters, which types take null, the defaults. Neither shows what the other does.
 *
 * Every class of the first text has to be in the second. One that cannot be read stops the tool. The second has more:
 * a file whose functions are all inline with a reified type has nothing a built app links against.
 */
public final class ApiDump {
    private static final Set<Visibility> SEEN = Set.of(Visibility.PUBLIC, Visibility.PROTECTED);
    private static final Pattern CLASS_LINE = Pattern.compile("^public [a-z ]*\\b(?:class|interface|enum|annotation) (?!class )([\\w/$]+)(?: .*)?\\{$");

    public static void main(String[] arguments) throws Exception {
        if (arguments.length == 0 || arguments.length % 3 != 0) {
            throw new IllegalArgumentException("<aar> <jvm output> <source output> [...]");
        }
        for (int index = 0; index < arguments.length; index += 3) {
            dump(Path.of(arguments[index]), Path.of(arguments[index + 1]), Path.of(arguments[index + 2]));
        }
    }

    private static void dump(Path aar, Path jvm, Path source) throws Exception {
        byte[] jar;
        try (ZipFile zip = new ZipFile(aar.toFile())) {
            ZipEntry entry = zip.getEntry("classes.jar");
            if (entry == null) throw new IOException("no classes.jar in the AAR");
            jar = zip.getInputStream(entry).readAllBytes();
        }
        Path temporary = Files.createTempFile("api-dump", ".jar");
        try {
            Files.write(temporary, jar);
            AbiTools tools = ServiceLoader.load(AbiToolsFactory.class).iterator().next().get();
            StringBuilder text = new StringBuilder();
            Set<String> none = Set.of();
            tools.printJvmDump(text, List.of(temporary.toFile()), new AbiFilters(none, none, none, none));
            Files.writeString(jvm, text.toString());
            Files.writeString(source, new ApiDump(jar).source(text.toString()));
        } finally {
            Files.delete(temporary);
        }
    }

    /** What the class file says and the metadata does not. */
    private static final class ClassFile {
        kotlin.Metadata metadata;
        String deprecated;
        final Map<String, String> deprecatedMembers = new HashMap<>();
        final Map<String, Object> constants = new HashMap<>();
    }

    private final Map<String, ClassFile> classes = new TreeMap<>();

    private ApiDump(byte[] jar) throws IOException {
        try (ZipInputStream zip = new ZipInputStream(new java.io.ByteArrayInputStream(jar))) {
            for (ZipEntry entry; (entry = zip.getNextEntry()) != null; ) {
                if (entry.getName().endsWith(".class") && !entry.getName().startsWith("META-INF/")) {
                    classes.put(entry.getName().substring(0, entry.getName().length() - 6), read(zip.readAllBytes()));
                }
            }
        }
    }

    private static ClassFile read(byte[] bytes) {
        ClassFile file = new ClassFile();
        MetadataReader metadata = new MetadataReader();
        new ClassReader(bytes).accept(new ClassVisitor(Opcodes.ASM9) {
            @Override public AnnotationVisitor visitAnnotation(String type, boolean visible) {
                if (type.equals("Lkotlin/Metadata;")) return metadata;
                return deprecation(type, level -> file.deprecated = level);
            }
            @Override public FieldVisitor visitField(int access, String name, String type, String signature, Object value) {
                if (value != null && (access & (Opcodes.ACC_STATIC | Opcodes.ACC_FINAL)) == (Opcodes.ACC_STATIC | Opcodes.ACC_FINAL)) {
                    file.constants.put(name, value);
                }
                return new FieldVisitor(Opcodes.ASM9) {
                    @Override public AnnotationVisitor visitAnnotation(String annotation, boolean visible) {
                        return deprecation(annotation, level -> file.deprecatedMembers.put(name + ":" + type, level));
                    }
                };
            }
            @Override public MethodVisitor visitMethod(int access, String name, String type, String signature, String[] exceptions) {
                return new MethodVisitor(Opcodes.ASM9) {
                    @Override public AnnotationVisitor visitAnnotation(String annotation, boolean visible) {
                        return deprecation(annotation, level -> file.deprecatedMembers.put(name + type, level));
                    }
                };
            }
        }, ClassReader.SKIP_CODE | ClassReader.SKIP_FRAMES);
        file.metadata = metadata.value();
        return file;
    }

    /** Tells the level of a @Deprecated: WARNING when it names none. */
    private static AnnotationVisitor deprecation(String type, java.util.function.Consumer<String> found) {
        if (!type.equals("Lkotlin/Deprecated;") && !type.equals("Ljava/lang/Deprecated;")) return null;
        String[] level = {"WARNING"};
        return new AnnotationVisitor(Opcodes.ASM9) {
            @Override public void visitEnum(String name, String descriptor, String value) {
                if (name.equals("level")) level[0] = value;
            }
            @Override public void visitEnd() {
                // Kotlin writes both annotations at times; the one that names a level tells more.
                if (type.equals("Lkotlin/Deprecated;")) found.accept(level[0]);
            }
        };
    }

    private static final class MetadataReader extends AnnotationVisitor {
        private final Map<String, Object> values = new HashMap<>();
        MetadataReader() { super(Opcodes.ASM9); }
        @Override public void visit(String name, Object value) { values.put(name, value); }
        @Override public AnnotationVisitor visitArray(String name) {
            List<String> items = new ArrayList<>();
            return new AnnotationVisitor(Opcodes.ASM9) {
                @Override public void visit(String unused, Object value) { items.add((String) value); }
                @Override public void visitEnd() { values.put(name, items.toArray(new String[0])); }
            };
        }
        kotlin.Metadata value() {
            if (values.isEmpty()) return null;
            return kotlin.metadata.jvm.JvmMetadataUtil.Metadata((Integer) values.get("k"), (int[]) values.get("mv"), (String[]) values.get("d1"),
                    (String[]) values.get("d2"), (String) values.get("xs"), (String) values.get("pn"), (Integer) values.get("xi"));
        }
    }

    // -- what the metadata says -------------------------------------------------------------------------------

    private String source(String jvm) {
        Map<String, List<String>> printed = new TreeMap<>();
        TreeSet<String> versions = new TreeSet<>();
        Set<String> linked = new HashSet<>();
        for (String line : jvm.split("\n")) {
            Matcher match = CLASS_LINE.matcher(line);
            if (!match.matches()) {
                if (line.startsWith("public ")) throw new IllegalStateException("cannot read the line of a class: " + line);
                continue;
            }
            String name = match.group(1);
            linked.add(name);
            ClassFile file = classes.get(name);
            if (file == null || file.metadata == null) throw new IllegalStateException(name + " has no Kotlin metadata");
            versions.add(file.metadata.mv()[0] + "." + file.metadata.mv()[1]);
            List<String> lines = new ArrayList<>();
            KotlinClassMetadata metadata = KotlinClassMetadata.readStrict(file.metadata);
            if (metadata instanceof KotlinClassMetadata.Class one) {
                KmClass type = one.getKmClass();
                printed.put(header(type, file, lines), lines);
            } else if (metadata instanceof KotlinClassMetadata.FileFacade facade) {
                container(facade.getKmPackage(), file, false, null, lines);
                printed.put("file " + name.replace('/', '.'), lines);
            } else if (metadata instanceof KotlinClassMetadata.SyntheticClass) {
                // The bodies of an interface's functions, for callers built before the JVM had them: nothing in source.
                if (!name.endsWith("$DefaultImpls")) throw new IllegalStateException(name + " is a synthetic class");
            } else {
                throw new IllegalStateException(name + " is a kind of class this does not read");
            }
        }
        for (Map.Entry<String, ClassFile> entry : classes.entrySet()) {
            ClassFile file = entry.getValue();
            if (linked.contains(entry.getKey()) || file.metadata == null) continue;
            KotlinClassMetadata metadata = KotlinClassMetadata.readStrict(file.metadata);
            List<String> lines = new ArrayList<>();
            if (metadata instanceof KotlinClassMetadata.FileFacade facade) {
                container(facade.getKmPackage(), file, false, null, lines);
                if (!lines.isEmpty()) printed.put("file " + entry.getKey().replace('/', '.'), lines);
            } else if (metadata instanceof KotlinClassMetadata.Class one ? seen(one.getKmClass())
                    : !(metadata instanceof KotlinClassMetadata.SyntheticClass)) {
                throw new IllegalStateException(entry.getKey() + " can be used from source, and a built app does not see it");
            }
        }
        StringBuilder text = new StringBuilder("kotlin " + String.join(" ", versions) + "\n");
        printed.forEach((header, lines) -> {
            text.append(header).append(" {\n");
            Collections.sort(lines);
            for (String line : lines) text.append("  ").append(line).append("\n");
            text.append("}\n");
        });
        return text.toString();
    }

    /** Whether a class and the ones around it can be named by an app. */
    private boolean seen(KmClass type) {
        if (type.getName().startsWith(".") || !SEEN.contains(Attributes.getVisibility(type))) return false;
        int dot = type.getName().lastIndexOf('.');
        if (dot < 0) return true;
        ClassFile outside = classes.get(type.getName().substring(0, dot).replace('.', '$'));
        if (outside == null || outside.metadata == null) throw new IllegalStateException(type.getName() + ": the class around it is not there");
        return KotlinClassMetadata.readStrict(outside.metadata) instanceof KotlinClassMetadata.Class one && seen(one.getKmClass());
    }

    private String header(KmClass type, ClassFile file, List<String> lines) {
        StringBuilder text = new StringBuilder();
        ClassKind kind = Attributes.getKind(type);
        Modality modality = Attributes.getModality(type);
        if (kind == ClassKind.ENUM_ENTRY) throw new IllegalStateException(type.getName() + " is an entry of an enum");
        if (kind != ClassKind.INTERFACE || modality == Modality.SEALED) text.append(modality.name().toLowerCase()).append(' ');
        if (Attributes.isInner(type)) text.append("inner ");
        if (Attributes.isData(type)) text.append("data ");
        if (Attributes.isValue(type)) text.append("value ");
        if (Attributes.isFunInterface(type)) text.append("fun ");
        text.append(switch (kind) {
            case CLASS -> "class";
            case INTERFACE -> "interface";
            case ENUM_CLASS -> "enum";
            case ANNOTATION_CLASS -> "annotation";
            case OBJECT -> "object";
            case COMPANION_OBJECT -> "companion";
            default -> throw new IllegalStateException(type.getName() + ": " + kind);
        });
        String modifiers = text.toString();
        Map<Integer, String> names = names(type.getTypeParameters(), Map.of());
        List<String> parents = new ArrayList<>();
        for (KmType parent : type.getSupertypes()) parents.add(print(parent, names));
        Collections.sort(parents);
        for (KmConstructor constructor : type.getConstructors()) {
            if (!SEEN.contains(Attributes.getVisibility(constructor))) continue;
            JvmMethodSignature signature = JvmExtensionsKt.getSignature(constructor);
            lines.add(protectedOr(Attributes.getVisibility(constructor)) + "constructor" + parameters(constructor.getValueParameters(), names)
                    + mark(signature == null ? null : file.deprecatedMembers.get(signature.toString())));
        }
        for (var entry : type.getKmEnumEntries()) {
            lines.add("entry " + entry.getName() + mark(file.deprecatedMembers.entrySet().stream()
                    .filter(member -> member.getKey().startsWith(entry.getName() + ":")).map(Map.Entry::getValue).findFirst().orElse(null)));
        }
        container(type, file, modality != Modality.FINAL || kind == ClassKind.INTERFACE, names, lines);
        return "type " + type.getName().replace('/', '.') + declared(type.getTypeParameters(), names).trim() + " = "
                + protectedOr(Attributes.getVisibility(type)) + modifiers + (parents.isEmpty() ? "" : " : " + String.join(" & ", parents))
                + mark(file.deprecated);
    }

    private void container(KmDeclarationContainer container, ClassFile file, boolean open, Map<Integer, String> outer, List<String> lines) {
        Map<Integer, String> around = outer == null ? Map.of() : outer;
        for (KmFunction function : container.getFunctions()) {
            Visibility visibility = Attributes.getVisibility(function);
            if (!SEEN.contains(visibility)) continue;
            Map<Integer, String> names = names(function.getTypeParameters(), around);
            StringBuilder text = new StringBuilder(protectedOr(visibility)).append(modality(Attributes.getModality(function), open));
            if (Attributes.isSuspend(function)) text.append("suspend ");
            if (Attributes.isInline(function)) text.append("inline ");
            if (Attributes.isInfix(function)) text.append("infix ");
            if (Attributes.isOperator(function)) text.append("operator ");
            text.append("fun ").append(declared(function.getTypeParameters(), names));
            if (function.getReceiverParameterType() != null) text.append(print(function.getReceiverParameterType(), names)).append('.');
            text.append(function.getName()).append(parameters(function.getValueParameters(), names)).append(": ").append(print(function.getReturnType(), names));
            JvmMethodSignature signature = JvmExtensionsKt.getSignature(function);
            lines.add(text + mark(signature == null ? null : file.deprecatedMembers.get(signature.toString())));
        }
        for (KmProperty property : container.getProperties()) {
            Visibility visibility = Attributes.getVisibility(property);
            if (!SEEN.contains(visibility)) continue;
            Map<Integer, String> names = names(property.getTypeParameters(), around);
            KmPropertyAccessorAttributes setter = property.getSetter();
            boolean settable = Attributes.isVar(property) && setter != null && SEEN.contains(Attributes.getVisibility(setter));
            StringBuilder text = new StringBuilder(protectedOr(visibility)).append(modality(Attributes.getModality(property), open));
            if (Attributes.isConst(property)) text.append("const ");
            if (Attributes.isLateinit(property)) text.append("lateinit ");
            text.append(settable ? Attributes.getVisibility(setter) == visibility ? "var " : "var(protected set) " : "val ");
            text.append(declared(property.getTypeParameters(), names));
            if (property.getReceiverParameterType() != null) text.append(print(property.getReceiverParameterType(), names)).append('.');
            text.append(property.getName()).append(": ").append(print(property.getReturnType(), names));
            JvmFieldSignature field = JvmExtensionsKt.getFieldSignature(property);
            if (Attributes.isConst(property)) {
                Object value = field == null ? null : file.constants.get(field.getName());
                // The constants of a companion are fields of the class around it.
                if (value == null && container instanceof KmClass type && field != null && type.getName().contains(".")) {
                    ClassFile outside = classes.get(type.getName().substring(0, type.getName().lastIndexOf('.')).replace('.', '$'));
                    value = outside == null ? null : outside.constants.get(field.getName());
                }
                if (value == null) throw new IllegalStateException("cannot read the value of the constant " + property.getName());
                text.append(" = ").append(value instanceof String string ? '"' + escaped(string) + '"' : value);
            }
            JvmMethodSignature annotated = JvmExtensionsKt.getSyntheticMethodForAnnotations(property);
            lines.add(text + mark(annotated == null ? null : file.deprecatedMembers.get(annotated.toString())));
        }
        for (KmTypeAlias alias : container.getTypeAliases()) {
            if (!SEEN.contains(Attributes.getVisibility(alias))) continue;
            Map<Integer, String> names = names(alias.getTypeParameters(), around);
            lines.add("typealias " + alias.getName() + declared(alias.getTypeParameters(), names) + " = " + print(alias.getUnderlyingType(), names)
                    + mark(level(alias.getAnnotations())));
        }
    }

    /** The level of the @Deprecated of what has no place in the class file but the metadata. */
    private static String level(List<KmAnnotation> annotations) {
        for (KmAnnotation annotation : annotations) {
            if (!annotation.getClassName().equals("kotlin/Deprecated")) continue;
            return annotation.getArguments().get("level") instanceof KmAnnotationArgument.EnumValue value ? value.getEnumEntryName() : "WARNING";
        }
        return null;
    }

    private static String escaped(String text) {
        return text.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\"", "\\\"");
    }

    private static String protectedOr(Visibility visibility) { return visibility == Visibility.PROTECTED ? "protected " : ""; }

    /** In a class nobody can extend, final or not is the same. */
    private static String modality(Modality modality, boolean open) { return open ? modality.name().toLowerCase() + " " : ""; }

    private static String mark(String level) { return level == null ? "" : " @Deprecated(" + level + ")"; }

    private static Map<Integer, String> names(List<KmTypeParameter> parameters, Map<Integer, String> around) {
        Map<Integer, String> names = new HashMap<>(around);
        // By their place, not their name: nobody outside writes it.
        for (KmTypeParameter parameter : parameters) names.put(parameter.getId(), "T" + names.size());
        return names;
    }

    private static String declared(List<KmTypeParameter> parameters, Map<Integer, String> names) {
        if (parameters.isEmpty()) return "";
        List<String> all = new ArrayList<>();
        for (KmTypeParameter parameter : parameters) {
            List<String> bounds = new ArrayList<>();
            for (KmType bound : parameter.getUpperBounds()) bounds.add(print(bound, names));
            all.add((Attributes.isReified(parameter) ? "reified " : "") + variance(parameter.getVariance()) + names.get(parameter.getId())
                    + (bounds.isEmpty() ? "" : ": " + String.join(" & ", bounds)));
        }
        return "<" + String.join(", ", all) + "> ";
    }

    private static String variance(KmVariance variance) { return variance == null || variance == KmVariance.INVARIANT ? "" : variance.name().toLowerCase() + " "; }

    private static String parameters(List<KmValueParameter> parameters, Map<Integer, String> names) {
        List<String> all = new ArrayList<>();
        for (KmValueParameter parameter : parameters) {
            all.add((Attributes.isCrossinline(parameter) ? "crossinline " : "") + (Attributes.isNoinline(parameter) ? "noinline " : "")
                    + (parameter.getVarargElementType() != null ? "vararg " : "") + parameter.getName() + ": " + print(parameter.getType(), names)
                    + (Attributes.getDeclaresDefaultValue(parameter) ? " = ..." : ""));
        }
        return "(" + String.join(", ", all) + ")";
    }

    private static String print(KmType type, Map<Integer, String> names) {
        StringBuilder text = new StringBuilder(Attributes.isSuspend(type) ? "suspend " : "");
        KmClassifier classifier = type.getClassifier();
        if (classifier instanceof KmClassifier.Class one) text.append(one.getName().replace('/', '.'));
        else if (classifier instanceof KmClassifier.TypeAlias one) text.append(one.getName().replace('/', '.'));
        else if (classifier instanceof KmClassifier.TypeParameter one) text.append(names.getOrDefault(one.getId(), "#" + one.getId()));
        else throw new IllegalStateException("a type this does not read");
        if (!type.getArguments().isEmpty()) {
            List<String> all = new ArrayList<>();
            for (KmTypeProjection argument : type.getArguments()) {
                all.add(argument.getType() == null ? "*" : variance(argument.getVariance()) + print(argument.getType(), names));
            }
            text.append('<').append(String.join(", ", all)).append('>');
        }
        if (Attributes.isDefinitelyNonNull(type)) text.append(" & Any");
        if (Attributes.isNullable(type)) text.append('?');
        if (type.getFlexibleTypeUpperBound() != null) text.append('!');
        return text.toString();
    }
}
