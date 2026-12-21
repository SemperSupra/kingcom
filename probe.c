/* Scoped, read-only COM registration check. No activation or server paths. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <ctype.h>

static const char *names[] = {
    "Excel.Application", "Word.Application", "PowerPoint.Application",
    "MSProject.Application", "Visio.Application", "Outlook.Application",
    "AcroExch.App", "AcroExch.AVDoc", "AcroExch.PDDoc",
    "Scripting.FileSystemObject", "WScript.Shell", "Shell.Application"
};
static int guid_ok(const char *s) {
    size_t i;
    if (strlen(s)!=38 || s[0]!='{' || s[37]!='}') return 0;
    for (i=1;i<37;i++) {
        if (i==9 || i==14 || i==19 || i==24) { if (s[i]!='-') return 0; }
        else if (!isxdigit((unsigned char)s[i])) return 0;
    }
    return 1;
}
static const char *proc_arch(void) {
#if defined(_M_ARM64) || defined(__aarch64__)
    return "arm64";
#elif defined(_M_X64) || defined(__x86_64__)
    return "x64";
#elif defined(_M_IX86) || defined(__i386__)
    return "x86";
#else
    return "unknown";
#endif
}
static const char *native_arch(WORD a) {
    switch (a) {
      case 0: return "x86";
      case 9: return "x64";
      case 12: return "arm64";
      case 5: return "arm";
      default: return "unknown";
    }
}
/* GetNativeSystemInfo can report an emulated architecture on Arm.
   Resolve the newer API optionally so older compatibility systems still run. */
typedef BOOL (WINAPI *wow64_info_fn)(HANDLE, USHORT *, USHORT *);
static const char *machine_arch(USHORT m) {
    switch (m) {
      case 0x014c: return "x86";
      case 0x8664: return "x64";
      case 0xaa64: return "arm64";
      case 0x01c4: return "arm";
      default: return "unknown";
    }
}
static const char *actual_native_arch(SYSTEM_INFO *si) {
    HMODULE kernel=GetModuleHandleA("kernel32.dll");
    wow64_info_fn fn=kernel ? (wow64_info_fn)(void *)GetProcAddress(kernel,"IsWow64Process2") : NULL;
    USHORT process=0, native=0;
    if (fn && fn(GetCurrentProcess(), &process, &native) && native)
        return machine_arch(native);
    return native_arch(si->wProcessorArchitecture);
}
static const char *read_class(const char *name, REGSAM view, char *id, DWORD cap,
                              int *inproc, int *local) {
    char path[160]; HKEY key=0, server=0; DWORD len=cap, type=0; LONG rc;
    *id=0; *inproc=0; *local=0;
    snprintf(path,sizeof(path),"%s\\CLSID",name);
    rc=RegOpenKeyExA(HKEY_CLASSES_ROOT,path,0,KEY_QUERY_VALUE|view,&key);
    if (rc==ERROR_FILE_NOT_FOUND || rc==ERROR_PATH_NOT_FOUND) return "not-found";
    if (rc!=ERROR_SUCCESS) return "unknown";
    rc=RegQueryValueExA(key,NULL,NULL,&type,(LPBYTE)id,&len);
    RegCloseKey(key);
    if (rc==ERROR_FILE_NOT_FOUND) { *id=0; return "not-found"; }
    if (rc!=ERROR_SUCCESS || type!=REG_SZ || len>=cap) { *id=0; return "unknown"; }
    id[len]=0;
    if (!guid_ok(id)) { *id=0; return "invalid-clsid"; }
    snprintf(path,sizeof(path),"CLSID\\%s\\InprocServer32",id);
    rc=RegOpenKeyExA(HKEY_CLASSES_ROOT,path,0,KEY_QUERY_VALUE|view,&server);
    if (rc==ERROR_SUCCESS) { *inproc=1; RegCloseKey(server); }
    else if (rc!=ERROR_FILE_NOT_FOUND && rc!=ERROR_PATH_NOT_FOUND) { *id=0; return "unknown"; }
    snprintf(path,sizeof(path),"CLSID\\%s\\LocalServer32",id);
    rc=RegOpenKeyExA(HKEY_CLASSES_ROOT,path,0,KEY_QUERY_VALUE|view,&server);
    if (rc==ERROR_SUCCESS) { *local=1; RegCloseKey(server); }
    else if (rc!=ERROR_FILE_NOT_FOUND && rc!=ERROR_PATH_NOT_FOUND) { *id=0; return "unknown"; }
    return (*inproc || *local) ? "server-key-present" : "server-key-missing";
}
int main(int argc, char **argv) {
    SYSTEM_INFO si; char buf[16384], id[128]; size_t pos=0, i; int v, first=1;
#ifdef REACTOS_LIVE_COM2
    int serial=1;
    const char *port="COM2";
#else
    const char *port="COM1";
    int serial=(argc==2 && strcmp(argv[1],"--serial")==0);
#endif
    GetNativeSystemInfo(&si);
    const char *native=actual_native_arch(&si);
    int wide=strcmp(native,"x64")==0 || strcmp(native,"arm64")==0;
    pos+=(size_t)snprintf(buf+pos,sizeof(buf)-pos,
      "{\"schema\":1,\"processArch\":\"%s\",\"nativeArch\":\"%s\",\"records\":[",
      proc_arch(),native);
    for (v=0;v<(wide?2:1);v++) for (i=0;i<sizeof(names)/sizeof(names[0]);i++) {
      int ip=0, ls=0; const char *status=read_class(names[i],v?KEY_WOW64_64KEY:KEY_WOW64_32KEY,id,sizeof(id),&ip,&ls);
      pos+=(size_t)snprintf(buf+pos,sizeof(buf)-pos,
        "%s{\"progId\":\"%s\",\"view\":%d,\"status\":\"%s\",\"clsid\":",
        first?"":",",names[i],v?64:32,status); first=0;
      if (*id) pos+=(size_t)snprintf(buf+pos,sizeof(buf)-pos,"\"%s\",\"inproc\":%s,\"local\":%s}",
        id,ip?"true":"false",ls?"true":"false");
      else pos+=(size_t)snprintf(buf+pos,sizeof(buf)-pos,"null,\"inproc\":null,\"local\":null}");
      if (pos>=sizeof(buf)-256) return 2;
    }
    pos+=(size_t)snprintf(buf+pos,sizeof(buf)-pos,"]}\n");
    if (serial) {
      HANDLE h=CreateFileA(port,GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL); DWORD written=0;
      if (h==INVALID_HANDLE_VALUE) return 3;
      if (!WriteFile(h,buf,(DWORD)pos,&written,NULL) || written!=pos) { CloseHandle(h); return 4; }
      CloseHandle(h);
    } else { fputs(buf,stdout); }
    return 0;
}
