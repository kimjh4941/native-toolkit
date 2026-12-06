/* The gate of the smoke: it runs only in the qualified VM. A C port of VMGate.swift, the gate of the C ABI test
 * apps and tests (mac/MacLibraryCApiUITestApp/VMGate.swift and its four byte-identical copies): the smoke has no
 * Swift code (C ABI design part 2, 12.4), so it cannot take that file as it is. scripts/tests/test_run_mac_capi_smoke.py
 * compares this port's constants and order of checks with the Swift copy.
 *
 * The machine must be a virtual machine by fact (kern.hv_vmm_present is 1), and the runner must say so: NTK_HOST=vm in
 * the environment, or the run's marker file (VM_GATE_MARKER_PATH), a regular file of this user (not a link) of at most
 * VM_GATE_MARKER_LIMIT bytes whose one line is "ntk-vm-gate <run id>" (yyyymmddThhmmssZ-xxxxxx, lowercase hex) with at
 * most one final LF (no CR). A fact that is not 1 or that cannot be read is never here: the marker is not opened. */
#ifndef MAC_LIBRARY_CAPI_SMOKE_VM_GATE_H
#define MAC_LIBRARY_CAPI_SMOKE_VM_GATE_H

#include <stddef.h>

#define VM_GATE_MARKER_PATH "/private/tmp/ntk-vm-gate"
#define VM_GATE_MARKER_LIMIT 128

/* Whether text (length bytes, not NUL-terminated) is the marker's one line. */
int vm_gate_is_marker(const char* text, size_t length);

/* Whether this process may run: the fact first, then NTK_HOST=vm or the marker. */
int vm_gate_allows_this_process(void);

#endif
