/* Reuse both public fixed fixtures and emit only their two receipts on COM2. */
#include <stdio.h>
#include <stdarg.h>
static char output[4096];
static size_t used;
static int append(const char *fmt, ...) {
    va_list ap;
    va_start(ap,fmt);
    int n = vsnprintf(output+used,sizeof(output)-used,fmt,ap);
    va_end(ap);
    if(n < 0 || (size_t)n >= sizeof(output)-used) return -1;
    used += n;
    return n;
}
#define printf append
#define main smoke_main
#include "../dictionary-smoke/dictionary.c"
#undef main
#define first negative_first
#define main negative_main
#include "../dictionary-smoke/negative.c"
#undef main
#undef first
#define main kinds_main
#include "../typelib-kinds/kinds.c"
#undef main
int main(void) {
    HANDLE port=CreateFileA("COM2",GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL);
    DWORD written=0;
    if(port==INVALID_HANDLE_VALUE) return 2;
    smoke_main();
    negative_main();
    int rc=kinds_main();
    append("{\"schema\":1,\"scenario\":\"done\",\"exit\":%d}\n",rc);
    int ok=WriteFile(port,output,(DWORD)used,&written,NULL) && written==used;
    CloseHandle(port);
    return ok ? 0 : 3;
}
