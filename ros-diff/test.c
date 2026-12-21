/* Compare two build outputs without registering either as a system component. */
#include <stdio.h>
#include <stdarg.h>
static char output[8192];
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
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
static HRESULT (WINAPI *loadlib)(LPCOLESTR, REGKIND, ITypeLib **);
#define printf append
#define LoadTypeLibEx loadlib
#define main kinds_main
#include "../typelib-kinds/kinds.c"
#undef main
int main(void) {
    HANDLE port=CreateFileA("COM2",GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL);
    DWORD written=0;
    if(port==INVALID_HANDLE_VALUE) return 2;
    const char *names[]={"C:\\base.dll","C:\\trial.dll"};
    HMODULE modules[2]={0};
    int rc=0;
    for(int i=0;i<2;i++){
        modules[i]=LoadLibraryA(names[i]);
        if(!modules[i] || (i && modules[0]==modules[1])) {rc=10+i; break;}
        loadlib=(void *)GetProcAddress(modules[i],"LoadTypeLibEx");
        if(!loadlib) {rc=20+i; break;}
        if(kinds_main()) {rc=30+i; break;}
    }
    append("{\"schema\":1,\"scenario\":\"done\",\"exit\":%d,\"error\":%lu}\n",rc,GetLastError());
    int ok=WriteFile(port,output,(DWORD)used,&written,NULL) && written==used;
    CloseHandle(port);
    return ok ? rc : 3;
}
