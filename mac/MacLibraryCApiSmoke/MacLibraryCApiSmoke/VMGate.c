/* The gate of the smoke (see VMGate.h): a C port of VMGate.swift. */
#include "VMGate.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <unistd.h>

static const char k_prefix[] = "ntk-vm-gate ";

static int is_digit(char c) { return c >= '0' && c <= '9'; }
static int is_lower_hex(char c) { return is_digit(c) || (c >= 'a' && c <= 'f'); }

int vm_gate_is_marker(const char* text, size_t length) {
    if (text == NULL) {
        return 0;
    }
    /* At most one final LF is taken off; a CRLF or a CR end is refused (it stays and fails the form). */
    if (length > 0 && text[length - 1] == '\n' && !(length > 1 && text[length - 2] == '\r')) {
        length--;
    }
    /* "ntk-vm-gate " + 8 digits + "T" + 6 digits + "Z-" + 6 lowercase hex: the whole text, nothing else. */
    size_t prefix = sizeof k_prefix - 1;
    if (length != prefix + 8 + 1 + 6 + 2 + 6 || memcmp(text, k_prefix, prefix) != 0) {
        return 0;
    }
    const char* id = text + prefix;
    for (size_t index = 0; index < 8; index++) {
        if (!is_digit(id[index])) return 0;
    }
    if (id[8] != 'T') return 0;
    for (size_t index = 9; index < 15; index++) {
        if (!is_digit(id[index])) return 0;
    }
    if (id[15] != 'Z' || id[16] != '-') return 0;
    for (size_t index = 17; index < 23; index++) {
        if (!is_lower_hex(id[index])) return 0;
    }
    return 1;
}

/* kern.hv_vmm_present; 0 when it cannot be read. */
static int hypervisor_present(void) {
    int32_t value = 0;
    size_t size = sizeof value;
    if (sysctlbyname("kern.hv_vmm_present", &value, &size, NULL, 0) != 0) {
        return 0;
    }
    return value == 1;
}

/* The marker is the one line of a regular file of this user, read through one descriptor opened without following a
   link and without waiting, checked with fstat (the same file that is read), at most VM_GATE_MARKER_LIMIT + 1 bytes
   read, the descriptor closed on every path. */
static int marker_holds(void) {
    int descriptor = open(VM_GATE_MARKER_PATH, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (descriptor < 0) {
        return 0;
    }
    struct stat status;
    char buffer[VM_GATE_MARKER_LIMIT + 1];
    size_t total = 0;
    int ok = fstat(descriptor, &status) == 0 && S_ISREG(status.st_mode) && status.st_uid == getuid() &&
             status.st_size <= VM_GATE_MARKER_LIMIT;
    while (ok && total < sizeof buffer) {
        ssize_t count = read(descriptor, buffer + total, sizeof buffer - total);
        if (count < 0 && errno == EINTR) {
            continue;
        }
        if (count < 0) {
            ok = 0;
            break;
        }
        if (count == 0) {
            break;
        }
        total += (size_t)count;
    }
    close(descriptor);
    return ok && total <= VM_GATE_MARKER_LIMIT && vm_gate_is_marker(buffer, total);
}

int vm_gate_allows_this_process(void) {
    /* The fact is refused before anything is read: a machine that is not a VM never opens the marker. */
    if (!hypervisor_present()) {
        return 0;
    }
    const char* host = getenv("NTK_HOST");
    if (host != NULL && strcmp(host, "vm") == 0) {
        return 1;
    }
    return marker_holds();
}
