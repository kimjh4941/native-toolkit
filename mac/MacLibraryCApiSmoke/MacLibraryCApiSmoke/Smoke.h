/* The smoke of the macOS C ABI, its C part (C ABI design part 2, 12.4). */
#ifndef MAC_LIBRARY_CAPI_SMOKE_H
#define MAC_LIBRARY_CAPI_SMOKE_H

#include <stdint.h>

/* Called once on the main thread when every step ended; failures is 0 when all passed. */
typedef void (*smoke_finished_fn)(int failures);

/* Prints "SMOKE LOAD ..." (the version of the library and of the header, and the architecture) without
   starting the application: what a run that only loads the two frameworks checks. Returns 0 when the
   versions agree. */
int smoke_load_only(void);

/* Runs the steps on the main thread, one after another: the version, the notification delegate the
   host installed (install_result is what ntk_notification_install returned at launch), the
   clipboard (create a named pasteboard, write and read it, remove it) and a dialog (shown, then
   cancelled, to its completion). Every step prints a "SMOKE PASS" or "SMOKE FAIL" line to stdout. */
void smoke_run(int32_t install_result, smoke_finished_fn finished);

/* The sandbox step (decisions 8.6, part 1 5.16): an open panel for a person or a UI test to choose a
   file in; the path it gives is read again two seconds after the completion, then the file is shared
   through the picker, which the person closes. Prints the same lines as smoke_run. */
void smoke_run_panel_share(int32_t install_result, smoke_finished_fn finished);

#endif
