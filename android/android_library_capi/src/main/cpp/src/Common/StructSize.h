// Reading an input struct that starts with struct_size (C ABI design part 1, 1.1; the Windows C
// ABI design 7.8). One reader for every struct.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

#include "Common/Errors.h"
#include "Common/Log.h"

namespace nativetoolkit::structs {

// The largest struct_size accepted: a bigger one is an uninitialized value, and reading it could
// run past the caller's memory.
constexpr uint32_t kMaxStructSize = 4096;

// A struct grows by whole 8-byte units, and its first unit is struct_size and reserved0.
constexpr uint32_t kGrowthUnit = 8;

// The sizeof(T) of the first release that had T, as a number: the smallest struct_size accepted.
// Defined for each struct (Common/StructFirstSize.h) and nowhere else, so that a struct without its
// number does not compile. The number stays when the struct gains fields.
template <class T>
struct FirstSize;

// Copies *in into *out, a struct of this version whose first two fields are struct_size and
// reserved0. Returns:
//  - kErrorInvalidParameter when struct_size is below FirstSize<T> or above kMaxStructSize, or
//    reserved0 is not 0;
//  - kErrorNotSupported when the part beyond sizeof(T) - a newer header's fields - has a byte
//    that is not 0, so that a newer field is never dropped silently;
//  - kErrorNone otherwise. The fields that a struct of an older header does not reach are 0, the
//    default; one that it reaches only in part is 0 too.
// Nothing is read past struct_size. When in is NULL, optional decides: *out is all zeros (the
// defaults) or the call is rejected. Other reserved fields are the caller's to check.
template <class T>
int32_t Read(const T* in, T* out, bool optional) {
    static_assert(FirstSize<T>::value >= kGrowthUnit && FirstSize<T>::value % kGrowthUnit == 0 &&
                  FirstSize<T>::value <= sizeof(T) && sizeof(T) % kGrowthUnit == 0);
    NTK_LOGD("[structs::Read] in: %p, out: %p, optional: %d, size: %zu", in, out, optional ? 1 : 0, sizeof(T));
    std::memset(out, 0, sizeof(T));
    if (in == nullptr) return optional ? kErrorNone : kErrorInvalidParameter;
    const auto* bytes = reinterpret_cast<const unsigned char*>(in);
    uint32_t size = 0;
    std::memcpy(&size, bytes, sizeof(size));
    if (size < FirstSize<T>::value || size > kMaxStructSize) return kErrorInvalidParameter;
    uint32_t reserved0 = 0;
    std::memcpy(&reserved0, bytes + sizeof(size), sizeof(reserved0));
    if (reserved0 != 0) return kErrorInvalidParameter;
    for (uint32_t i = sizeof(T); i < size; ++i) {
        if (bytes[i] != 0) return kErrorNotSupported;
    }
    std::memcpy(out, bytes, size < sizeof(T) ? size - size % kGrowthUnit : sizeof(T));
    return kErrorNone;
}

}  // namespace nativetoolkit::structs
