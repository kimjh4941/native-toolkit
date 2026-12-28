// The struct_size rules (C ABI design part 1, 1.1; the Windows C ABI design 7.8).
#include <gtest/gtest.h>

#include <sys/mman.h>
#include <unistd.h>

#include <cstdint>
#include <cstring>
#include <vector>

#include "Common/Errors.h"
#include "Common/StructFirstSize.h"

namespace {

struct Options {
    uint32_t struct_size;
    uint32_t reserved0;
    int32_t a;
    int32_t b;
};

// Options as a later version: two more fields after the ones of the first release.
struct Grown {
    uint32_t struct_size;
    uint32_t reserved0;
    int32_t a;
    int32_t b;
    int64_t added;
    int64_t added2;
};

// A caller's struct from a newer header: Options followed by more fields.
std::vector<unsigned char> Newer(uint32_t size, unsigned char tail) {
    std::vector<unsigned char> bytes(size, tail);
    Options base{size, 0, 7, 8};
    std::memcpy(bytes.data(), &base, sizeof(base));
    return bytes;
}

using nativetoolkit::structs::Read;

// Memory whose end is followed by a page that cannot be read: a read past the end crashes.
class GuardedBytes {
public:
    explicit GuardedBytes(size_t size) : page_(static_cast<size_t>(sysconf(_SC_PAGESIZE))) {
        void* memory = mmap(nullptr, page_ * 2, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (memory == MAP_FAILED) return;
        base_ = static_cast<unsigned char*>(memory);
        if (mprotect(base_ + page_, page_, PROT_NONE) == 0) data_ = base_ + page_ - size;
    }
    ~GuardedBytes() {
        if (base_ != nullptr) munmap(base_, page_ * 2);
    }
    GuardedBytes(const GuardedBytes&) = delete;
    GuardedBytes& operator=(const GuardedBytes&) = delete;
    unsigned char* data() const { return data_; }

private:
    size_t page_;
    unsigned char* base_ = nullptr;
    unsigned char* data_ = nullptr;
};

}  // namespace

template <> struct nativetoolkit::structs::FirstSize<Options> { static constexpr uint32_t value = 16; };
template <> struct nativetoolkit::structs::FirstSize<Grown> { static constexpr uint32_t value = 16; };

TEST(StructSize, NullIsTheDefaultsWhenOptional) {
    Options out{99, 99, 99, 99};
    EXPECT_EQ(nativetoolkit::kErrorNone, Read<Options>(nullptr, &out, true));
    EXPECT_EQ(0, out.a);
    EXPECT_EQ(0u, out.struct_size);
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read<Options>(nullptr, &out, false));
}

TEST(StructSize, TheSizeOfThisVersionIsRead) {
    Options in{sizeof(Options), 0, 3, 4};
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(&in, &out, false));
    EXPECT_EQ(3, out.a);
    EXPECT_EQ(4, out.b);
}

TEST(StructSize, ASizeBelowTheFirstReleaseIsRejected) {
    Options in{sizeof(Options) - 8, 0, 3, 4};
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read(&in, &out, false));
    in.struct_size = 0;
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read(&in, &out, false));
}

TEST(StructSize, ASizeAboveTheLimitIsRejected) {
    std::vector<unsigned char> bytes = Newer(4096 + 8, 0);
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read(reinterpret_cast<const Options*>(bytes.data()), &out, false));
    bytes = Newer(4096, 0);
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(reinterpret_cast<const Options*>(bytes.data()), &out, false));
}

TEST(StructSize, AReservedValueIsRejected) {
    Options in{sizeof(Options), 1, 3, 4};
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read(&in, &out, false));
}

TEST(StructSize, ANewerStructIsAcceptedWhenItsNewPartIsZero) {
    std::vector<unsigned char> bytes = Newer(sizeof(Options) + 16, 0);
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(reinterpret_cast<const Options*>(bytes.data()), &out, false));
    EXPECT_EQ(7, out.a);
    EXPECT_EQ(8, out.b);
}

TEST(StructSize, ANewerStructWithAValueInItsNewPartIsNotSupported) {
    std::vector<unsigned char> bytes = Newer(sizeof(Options) + 16, 0);
    bytes[sizeof(Options) + 15] = 1;
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorNotSupported, Read(reinterpret_cast<const Options*>(bytes.data()), &out, false));
}

TEST(StructSize, AStructOfAnOlderHeaderIsReadWithItsMissingFieldsZero) {
    GuardedBytes memory(sizeof(Options));
    ASSERT_NE(nullptr, memory.data());
    Options in{sizeof(Options), 0, 3, 4};
    std::memcpy(memory.data(), &in, sizeof(in));
    Grown out{99, 99, 99, 99, 99, 99};
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(reinterpret_cast<const Grown*>(memory.data()), &out, false));
    EXPECT_EQ(3, out.a);
    EXPECT_EQ(4, out.b);
    EXPECT_EQ(0, out.added);
    EXPECT_EQ(0, out.added2);
}

TEST(StructSize, ASizeBetweenTwoVersionsCoversWholeFieldsOnly) {
    Grown in{sizeof(Options) + 8, 0, 3, 4, 5, 6};
    Grown out{};
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(&in, &out, false));
    EXPECT_EQ(5, out.added);
    EXPECT_EQ(0, out.added2);
    in.struct_size = sizeof(Options) + 4;
    in.added = -1;
    EXPECT_EQ(nativetoolkit::kErrorNone, Read(&in, &out, false));
    EXPECT_EQ(4, out.b);
    EXPECT_EQ(0, out.added);
}

TEST(StructSize, NothingIsReadPastASizeThatIsTooSmall) {
    // Only the four bytes of struct_size can be read.
    GuardedBytes memory(sizeof(uint32_t));
    ASSERT_NE(nullptr, memory.data());
    uint32_t size = sizeof(uint32_t);
    std::memcpy(memory.data(), &size, sizeof(size));
    Options out{};
    EXPECT_EQ(nativetoolkit::kErrorInvalidParameter, Read(reinterpret_cast<const Options*>(memory.data()), &out, false));
}

TEST(StructSize, ThePublicStructsKeepTheSizeOfTheirFirstRelease) {
    // No struct has gained a field yet. One that does leaves this list; its FirstSize stays.
    EXPECT_EQ(sizeof(ntk_clipboard_copy_options), size_t{nativetoolkit::structs::FirstSize<ntk_clipboard_copy_options>::value});
    EXPECT_EQ(sizeof(ntk_dialog_alert_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_alert_request>::value});
    EXPECT_EQ(sizeof(ntk_dialog_confirm_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_confirm_request>::value});
    EXPECT_EQ(sizeof(ntk_dialog_single_choice_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_single_choice_request>::value});
    EXPECT_EQ(sizeof(ntk_dialog_multi_choice_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_multi_choice_request>::value});
    EXPECT_EQ(sizeof(ntk_dialog_text_input_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_text_input_request>::value});
    EXPECT_EQ(sizeof(ntk_dialog_login_request), size_t{nativetoolkit::structs::FirstSize<ntk_dialog_login_request>::value});
    EXPECT_EQ(sizeof(ntk_notification_schedule_options), size_t{nativetoolkit::structs::FirstSize<ntk_notification_schedule_options>::value});
    EXPECT_EQ(sizeof(ntk_notification_action), size_t{nativetoolkit::structs::FirstSize<ntk_notification_action>::value});
    EXPECT_EQ(sizeof(ntk_share_text_content), size_t{nativetoolkit::structs::FirstSize<ntk_share_text_content>::value});
    EXPECT_EQ(sizeof(ntk_share_direct_target), size_t{nativetoolkit::structs::FirstSize<ntk_share_direct_target>::value});
}
