// Inputs broken at random, from a fixed seed, so that every run has the same ones. Each target has an answer of its own
// to compare with: Android's own decoder for UTF-8, and the rules of the header written a second time for the structs
// and the arrays. What a caller must keep is kept (a string ends with NUL, memory is as large as it was said to be): the
// library may stop a caller who breaks that.
//
// The number of the case is logged before the call, so that one that crashes is the last line of "ntk_broken".
#include <gtest/gtest.h>

#include <android/log.h>

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <random>
#include <set>
#include <string>
#include <vector>

#include <NativeToolkitC/Share.h>

#include "../GuardedBytes.h"
#include "../TestSupport.h"
#include "Common/Errors.h"
#include "Common/StructFirstSize.h"
#include "Common/Utf8.h"

using ntktest::GuardedBytes;

namespace {

constexpr uint32_t kSeed = 20261228;

void LogCase(const char* target, int number) {
    __android_log_print(ANDROID_LOG_INFO, "ntk_broken", "%s seed=%u case=%d", target, kSeed, number);
}

// std::uniform_int_distribution differs between the standard libraries; this does not.
uint32_t Below(std::mt19937& random, uint32_t limit) { return random() % limit; }

std::string Encoded(uint32_t code) {
    std::string out;
    if (code < 0x80) {
        out += static_cast<char>(code);
    } else if (code < 0x800) {
        out += static_cast<char>(0xC0 | (code >> 6));
        out += static_cast<char>(0x80 | (code & 0x3F));
    } else if (code < 0x10000) {
        out += static_cast<char>(0xE0 | (code >> 12));
        out += static_cast<char>(0x80 | ((code >> 6) & 0x3F));
        out += static_cast<char>(0x80 | (code & 0x3F));
    } else {
        out += static_cast<char>(0xF0 | (code >> 18));
        out += static_cast<char>(0x80 | ((code >> 12) & 0x3F));
        out += static_cast<char>(0x80 | ((code >> 6) & 0x3F));
        out += static_cast<char>(0x80 | (code & 0x3F));
    }
    return out;
}

// Characters around the edges of UTF-8 (the surrogates and what is above U+10FFFF too, written as if they were
// allowed), and in one of two cases a byte changed, a byte taken out or the end cut off.
std::string BrokenUtf8(std::mt19937& random) {
    static constexpr uint32_t kEdges[] = {0x01, 0x7F, 0x80, 0x7FF, 0x800, 0xD7FF, 0xD800, 0xDBFF, 0xDC00, 0xDFFF,
                                          0xE000, 0xFFFD, 0xFFFF, 0x10000, 0x10FFFF, 0x110000, 0x1FFFFF};
    std::string text;
    for (uint32_t i = 0, count = 1 + Below(random, 5); i < count; ++i) {
        text += Encoded(Below(random, 6) == 0 ? kEdges[Below(random, std::size(kEdges))] : 1 + Below(random, 0xD7FF));
    }
    if (Below(random, 2) == 0) {
        size_t at = Below(random, static_cast<uint32_t>(text.size()));
        switch (Below(random, 3)) {
            case 0: text[at] = static_cast<char>(1 + Below(random, 255)); break;
            case 1: text.erase(at, 1); break;
            default: text.resize(at); break;
        }
    }
    return text;
}

// Whether java.nio's decoder, which reports what is malformed, takes the bytes.
class JavaDecoder {
public:
    explicit JavaDecoder(JNIEnv* env) : env_(env) {
        jclass charset = env->FindClass("java/nio/charset/Charset");
        jobject utf8 = env->CallStaticObjectMethod(
            charset, env->GetStaticMethodID(charset, "forName", "(Ljava/lang/String;)Ljava/nio/charset/Charset;"),
            env->NewStringUTF("UTF-8"));
        decoder_ = env->CallObjectMethod(
            utf8, env->GetMethodID(charset, "newDecoder", "()Ljava/nio/charset/CharsetDecoder;"));
        decode_ = env->GetMethodID(env->FindClass("java/nio/charset/CharsetDecoder"), "decode",
                                   "(Ljava/nio/ByteBuffer;)Ljava/nio/CharBuffer;");
        buffer_ = env->FindClass("java/nio/ByteBuffer");
        wrap_ = env->GetStaticMethodID(buffer_, "wrap", "([B)Ljava/nio/ByteBuffer;");
    }

    bool Takes(const std::string& text) {
        env_->PushLocalFrame(8);
        auto size = static_cast<jsize>(text.size());
        jbyteArray bytes = env_->NewByteArray(size);
        env_->SetByteArrayRegion(bytes, 0, size, reinterpret_cast<const jbyte*>(text.data()));
        env_->CallObjectMethod(decoder_, decode_, env_->CallStaticObjectMethod(buffer_, wrap_, bytes));
        bool failed = env_->ExceptionCheck();
        env_->ExceptionClear();
        env_->PopLocalFrame(nullptr);
        return !failed;
    }

private:
    JNIEnv* env_;
    jobject decoder_;
    jmethodID decode_;
    jclass buffer_;
    jmethodID wrap_;
};

std::string Hex(const std::string& text) {
    std::string out;
    char piece[4];
    for (unsigned char byte : text) {
        snprintf(piece, sizeof(piece), "%02X ", byte);
        out += piece;
    }
    return out;
}

// A struct of two versions of a header, with a first release of 16 bytes and 32 now.
struct Fields {
    uint32_t struct_size;
    uint32_t reserved0;
    int32_t a;
    int32_t b;
    int64_t added;
    int64_t added2;
};

int g_released = 0;
void Release(void*) { ++g_released; }
void NeverDone(void*, ntk_share_error, uint32_t) { ADD_FAILURE() << "a rejected call completed"; }

// The texts of an array: good ones, NULL, and ones that are not UTF-8.
struct Item {
    const char* text;
    bool valid;
};
constexpr Item kItems[] = {{"/a", true},          {"\xE3\x81\x82", true}, {"", true},
                           {nullptr, false},      {"\xED\xA0\x80", false}, {"a\xE3\x81", false}};

}  // namespace

template <> struct nativetoolkit::structs::FirstSize<Fields> { static constexpr uint32_t value = 16; };

TEST(BrokenInput, Utf8IsJudgedAsAndroidsDecoderDoes) {
    std::mt19937 random(kSeed);
    JNIEnv* env = ntktest::Env();
    ASSERT_EQ(0, env->PushLocalFrame(16));
    JavaDecoder decoder(env);
    int taken = 0;
    constexpr int kCases = 4000;
    for (int i = 0; i < kCases; ++i) {
        std::string text = BrokenUtf8(random);
        LogCase("utf8", i);
        bool expected = decoder.Takes(text);
        ASSERT_EQ(expected, nativetoolkit::utf8::IsStrict(text)) << "case " << i << ": " << Hex(text);
        taken += expected ? 1 : 0;
    }
    env->PopLocalFrame(nullptr);
    // Both answers came often: the inputs are neither all broken nor all good.
    EXPECT_GT(taken, kCases / 5);
    EXPECT_LT(taken, kCases * 4 / 5);
}

TEST(BrokenInput, AStructIsReadByItsRulesAndNeverPastItsSize) {
    using nativetoolkit::structs::Read;
    std::mt19937 random(kSeed);
    std::set<int32_t> answers;
    for (int i = 0; i < 3000; ++i) {
        // Around the sizes that matter, or any number at all.
        uint32_t size = 0;
        switch (Below(random, 4)) {
            case 0: size = Below(random, 24); break;
            case 1: size = 16 + Below(random, 40); break;
            case 2: size = 4080 + Below(random, 32); break;
            default: size = random(); break;
        }
        // The memory is as large as struct_size says. Above the limit it is not made: only the size may be read.
        size_t made = size > 4096 ? 4 : std::max<size_t>(size, 4);
        GuardedBytes memory(made);
        ASSERT_NE(nullptr, memory.data());
        std::vector<unsigned char> bytes(made, 0);
        bool values_after = Below(random, 3) == 0;
        for (size_t at = 8; at < made; ++at) {
            if (at < sizeof(Fields) || values_after) bytes[at] = static_cast<unsigned char>(random());
        }
        if (made >= 8 && Below(random, 5) == 0) bytes[4 + Below(random, 4)] = static_cast<unsigned char>(1 + Below(random, 255));
        std::memcpy(bytes.data(), &size, sizeof(size));
        std::memcpy(memory.data(), bytes.data(), made);

        int32_t expected = nativetoolkit::kErrorNone;
        Fields fields{};
        if (size < 16 || size > 4096) {
            expected = nativetoolkit::kErrorInvalidParameter;
        } else if (std::any_of(bytes.begin() + 4, bytes.begin() + 8, [](unsigned char byte) { return byte != 0; })) {
            expected = nativetoolkit::kErrorInvalidParameter;
        } else if (size > sizeof(Fields) &&
                   std::any_of(bytes.begin() + sizeof(Fields), bytes.end(), [](unsigned char byte) { return byte != 0; })) {
            expected = nativetoolkit::kErrorNotSupported;
        } else {
            std::memcpy(&fields, bytes.data(), std::min<size_t>(size / 8 * 8, sizeof(Fields)));
        }

        LogCase("struct", i);
        Fields out;
        std::memset(&out, 0xAA, sizeof(out));
        ASSERT_EQ(expected, Read(reinterpret_cast<const Fields*>(memory.data()), &out, false)) << "case " << i << ", size " << size;
        if (expected == nativetoolkit::kErrorNone) {
            ASSERT_EQ(0, std::memcmp(&fields, &out, sizeof(out))) << "case " << i << ", size " << size;
        }
        answers.insert(expected);
    }
    EXPECT_EQ(3u, answers.size());
}

TEST(BrokenInput, AListWithABrokenItemIsRejectedAndReleased) {
    std::mt19937 random(kSeed);
    g_released = 0;
    int calls = 0;
    for (int i = 0; i < 600; ++i) {
        size_t count = Below(random, 9);
        // The end of the array is the end of the memory: a read past count crashes.
        GuardedBytes memory(std::max<size_t>(count, 1) * sizeof(const char*));
        ASSERT_NE(nullptr, memory.data());
        auto* texts = reinterpret_cast<const char**>(memory.data());
        bool valid = true;
        for (size_t at = 0; at < count; ++at) {
            const Item& item = kItems[Below(random, std::size(kItems))];
            texts[at] = item.text;
            valid = valid && item.valid;
        }
        if (count > 0 && valid) texts[Below(random, static_cast<uint32_t>(count))] = nullptr;  // never a real share
        bool no_array = count > 0 && Below(random, 10) == 0;
        const char* const* list = no_array ? nullptr : texts;

        LogCase("list", i);
        int32_t files = count == 0 ? NTK_SHARE_ERROR_EMPTY_FILE_LIST : NTK_SHARE_ERROR_INVALID_PARAMETER;
        ASSERT_EQ(files, ntk_share_images(list, count, NeverDone, nullptr, Release)) << "case " << i;
        ASSERT_EQ(files, ntk_share_files(list, count, NeverDone, nullptr, Release)) << "case " << i;
        calls += 2;
        ASSERT_EQ(calls, g_released) << "case " << i;
        ASSERT_EQ(count == 0 ? NTK_SHARE_ERROR_EMPTY_ID_LIST : NTK_SHARE_ERROR_INVALID_PARAMETER,
                  ntk_share_remove_direct_targets(list, count)) << "case " << i;
    }
}

// What Java cannot count is refused by the number alone: nothing is behind these pointers to be read.
TEST(BrokenInput, SizesJavaCannotCountAreRefusedUnread) {
    g_released = 0;
    GuardedBytes memory(sizeof(void*));
    ASSERT_NE(nullptr, memory.data());
    const uint8_t* end = memory.data() + sizeof(void*);  // the first byte that cannot be read
    auto* list = reinterpret_cast<const char* const*>(end);
    ntk_share_text_content content{};
    content.struct_size = sizeof(content);
    content.text = "x";
    ntk_share_chooser_action action{};
    action.id = "a";
    action.icon = end;
    int calls = 0;
    for (size_t size : {static_cast<size_t>(INT32_MAX) + 1, static_cast<size_t>(UINT32_MAX), static_cast<size_t>(UINT32_MAX) + 1,
                        SIZE_MAX / sizeof(void*), SIZE_MAX}) {
        ASSERT_EQ(NTK_SHARE_ERROR_INVALID_PARAMETER, ntk_share_images(list, size, NeverDone, nullptr, Release)) << size;
        ASSERT_EQ(NTK_SHARE_ERROR_INVALID_PARAMETER, ntk_share_files(list, size, NeverDone, nullptr, Release)) << size;
        ASSERT_EQ(NTK_SHARE_ERROR_INVALID_PARAMETER, ntk_share_remove_direct_targets(list, size)) << size;
        action.icon_size = size;
        ASSERT_EQ(NTK_SHARE_ERROR_INVALID_PARAMETER, ntk_share_text(&content, &action, 1, NeverDone, nullptr, Release)) << size;
        ASSERT_EQ(calls += 3, g_released) << size;
    }
}

TEST(BrokenInput, ChooserActionsGiveTheErrorOfTheFirstBrokenOne) {
    std::mt19937 random(kSeed);
    g_released = 0;
    const uint8_t icon[] = {1, 2, 3};
    const char* ids[] = {"a", "b", "c", "d", "", nullptr, "\xC0\x80"};
    std::set<int32_t> answers;
    ntk_share_text_content content{};
    content.struct_size = sizeof(content);
    content.text = "x";
    int rejected = 0;
    for (int i = 0; i < 600; ++i) {
        size_t count = 1 + Below(random, 5);
        GuardedBytes memory(count * sizeof(ntk_share_chooser_action));
        ASSERT_NE(nullptr, memory.data());
        auto* actions = reinterpret_cast<ntk_share_chooser_action*>(memory.data());
        int32_t expected = NTK_SHARE_ERROR_NONE;
        std::set<std::string> seen;
        for (size_t at = 0; at < count; ++at) {
            uint32_t id = Below(random, 24);
            ntk_share_chooser_action action{};
            action.id = ids[id < std::size(ids) ? id : id % 4];
            action.label = Below(random, 12) == 0 ? "\xFF" : Below(random, 4) == 0 ? nullptr : "label";
            action.icon = Below(random, 12) == 0 ? nullptr : icon;
            action.icon_size = Below(random, 12) == 0 ? 0 : sizeof(icon);
            actions[at] = action;
            if (expected != NTK_SHARE_ERROR_NONE) continue;
            bool texts = (action.id == nullptr || std::strcmp(action.id, "\xC0\x80") != 0) &&
                         (action.label == nullptr || std::strcmp(action.label, "\xFF") != 0);
            if (!texts) expected = NTK_SHARE_ERROR_INVALID_PARAMETER;
            else if (action.id == nullptr || action.id[0] == '\0' || !seen.insert(action.id).second ||
                     action.icon == nullptr || action.icon_size == 0) expected = NTK_SHARE_ERROR_INVALID_CHOOSER_ACTION;
        }
        if (expected == NTK_SHARE_ERROR_NONE) continue;  // never a real share
        LogCase("actions", i);
        ASSERT_EQ(expected, ntk_share_text(&content, actions, count, NeverDone, nullptr, Release)) << "case " << i;
        ASSERT_EQ(++rejected, g_released) << "case " << i;
        answers.insert(expected);
    }
    EXPECT_GT(rejected, 200);
    EXPECT_EQ(2u, answers.size());
}
