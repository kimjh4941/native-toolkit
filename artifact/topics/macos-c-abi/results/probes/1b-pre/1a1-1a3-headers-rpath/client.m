// 1a-1: the module import form (@import) from Objective-C.
@import NtkProbeMacCApi;
#include <stdio.h>
int main(void) { printf("version=0x%08x\n", (unsigned)ntk_version()); return 0; }
