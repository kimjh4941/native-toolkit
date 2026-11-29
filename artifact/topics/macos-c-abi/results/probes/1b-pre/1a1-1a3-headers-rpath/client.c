/* 1a-1: the include forms a C consumer may write. INCLUDE_FORM selects one; each must compile against
 * the probe C ABI framework (or the dist include/ copy) and call one function. */
#if INCLUDE_FORM == 1
#include <NtkProbeMacCApi/NativeToolkitC/Common.h>
#include <NtkProbeMacCApi/NativeToolkitC/Probe.h>
#elif INCLUDE_FORM == 2
#include <NativeToolkitC/Common.h>      /* with -I <dist>/include, like Windows / Android */
#include <NativeToolkitC/Probe.h>
#elif INCLUDE_FORM == 3
#include <NativeToolkitC/Common.h>      /* with -F only (G-5: expected to fail; record the result) */
#include <NativeToolkitC/Probe.h>
#endif
#include <stdio.h>
int main(void) {
    printf("version=0x%08x\n", (unsigned)ntk_version());
    return 0;
}
