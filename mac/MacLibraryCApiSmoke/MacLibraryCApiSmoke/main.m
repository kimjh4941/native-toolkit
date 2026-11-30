// The smoke of the macOS C ABI, its Objective-C part (C ABI design part 2, 12.4): the host. It reads the
// C ABI through the framework's module, as an Objective-C user does, installs the notification delegate
// in main before the application starts (part 1, 1.4: the latest is applicationWillFinishLaunching), and
// starts the C steps once the application is active with a window (Dialog and Share need the foreground).
//
//   MacLibraryCApiSmoke --load-only     prints the versions and exits, without AppKit (a load check)
//   MacLibraryCApiSmoke                 the steps of smoke_run, then exits 0 (pass) or 1
//   MacLibraryCApiSmoke --panel-share   the sandbox step: an open panel to choose a file in, then a share
//                                       of it; needs a person or a UI test (scripts/run_mac_capi_smoke.sh)
@import AppKit;
@import MacLibraryCApi;

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "Smoke.h"

// What ntk_notification_install returned in main.
static int32_t installResult = -1;
static BOOL panelShare = NO;

static void smokeFinished(int failures) {
    printf("SMOKE RESULT %s failures=%d\n", failures == 0 ? "PASS" : "FAIL", failures);
    fflush(stdout);
    exit(failures == 0 ? 0 : 1);
}

@interface SmokeAppDelegate : NSObject <NSApplicationDelegate>
@property (strong, nonatomic) NSWindow *window;
@end

@implementation SmokeAppDelegate {
    BOOL _started;
}

- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    self.window = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, 480, 240)
                                              styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable
                                                backing:NSBackingStoreBuffered
                                                  defer:NO];
    self.window.title = @"MacLibraryCApiSmoke";
    NSTextField *label = [NSTextField labelWithString:@"MacLibraryCApiSmoke"];
    label.frame = NSMakeRect(20, 100, 440, 24);
    [self.window.contentView addSubview:label];
    [self.window makeKeyAndOrderFront:nil];
    [NSApp activate];
    // Already active (didBecomeActive came first): start now; otherwise didBecomeActive starts it.
    if (NSApp.isActive) {
        [self startOnce];
    }
}

- (void)applicationDidBecomeActive:(NSNotification *)notification {
    [self startOnce];
}

- (void)startOnce {
    if (_started || self.window == nil || !self.window.isVisible) {
        return;
    }
    _started = YES;
    if (panelShare) {
        smoke_run_panel_share(installResult, smokeFinished);
    } else {
        smoke_run(installResult, smokeFinished);
    }
}

@end

int main(int argc, const char *argv[]) {
    for (int index = 1; index < argc; index++) {
        if (strcmp(argv[index], "--load-only") == 0) {
            return smoke_load_only();
        }
        if (strcmp(argv[index], "--panel-share") == 0) {
            panelShare = YES;
        }
    }
    @autoreleasepool {
        // On the main thread, before the application starts: what the C ABI asks of its host.
        installResult = ntk_notification_install();
        NSApplication *application = [NSApplication sharedApplication];
        SmokeAppDelegate *delegate = [[SmokeAppDelegate alloc] init];
        application.delegate = delegate;
        [application setActivationPolicy:NSApplicationActivationPolicyRegular];
        [application run];
    }
    return 0;
}
