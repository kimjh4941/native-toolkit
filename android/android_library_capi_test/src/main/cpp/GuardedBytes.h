// Memory whose end is followed by a page that cannot be read: a read past the end crashes.
#pragma once

#include <sys/mman.h>
#include <unistd.h>

#include <cstddef>

namespace ntktest {

class GuardedBytes {
public:
    // size is at most one page. data() is NULL when the memory could not be made.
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

}  // namespace ntktest
