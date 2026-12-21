/* Fixed system-linked Automation cases. */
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
#include <string.h>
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

static int system_copy(void) {
    char path[MAX_PATH], expected[MAX_PATH];
    HMODULE h=GetModuleHandleA("oleaut32.dll");
    if(!h || !GetModuleFileNameA(h,path,MAX_PATH)) return 0;
    if(!GetSystemDirectoryA(expected,MAX_PATH-16)) return 0;
    strcat(expected,"\\oleaut32.dll");
    if(lstrcmpiA(path,expected)) return 0;
#ifdef GUEST
    FILE *a=fopen(path,"rb"), *b=fopen("C:\\expect.bin","rb");
    char x[4096],y[4096];
    size_t n,total=0;
    if(!a || !b) return 0;
    do {
        n=fread(x,1,sizeof(x),a);
        if(n!=fread(y,1,sizeof(y),b) || memcmp(x,y,n)) return 0;
        total+=n;
    } while(n);
    if(!feof(a)||!feof(b)||!total) return 0;
    fclose(a); fclose(b);
#endif
    return 1;
}

static void extra(void) {
    WCHAR text[]={0x00d6,0,0x0e01,0x4e2d};
    BSTR str=SysAllocStringLen(text,4);
    int unicode=str && SysStringLen(str)==4 && !memcmp(str,text,8);
    VARIANT src,dst;
    VariantInit(&src); VariantInit(&dst);
    V_VT(&src)=VT_BSTR; V_BSTR(&src)=str;
    int copy=unicode && VariantCopy(&dst,&src)==S_OK && V_BSTR(&dst)!=str &&
        SysStringLen(V_BSTR(&dst))==4 && !memcmp(V_BSTR(&dst),text,8);
    VariantClear(&src); VariantClear(&dst);
    SAFEARRAY *arr=SafeArrayCreateVector(VT_I4,-2,3);
    LONG index=-2, value=42, got=0, lo=0, hi=0;
    int bounds=arr && !SafeArrayGetLBound(arr,1,&lo) && !SafeArrayGetUBound(arr,1,&hi) && lo==-2 && hi==0;
    int element=arr && !SafeArrayPutElement(arr,&index,&value) && !SafeArrayGetElement(arr,&index,&got) && got==42;
    index=1;
    int outside=arr && SafeArrayGetElement(arr,&index,&got)==DISP_E_BADINDEX;
    if(arr) SafeArrayDestroy(arr);
    SYSTEMTIME st={2024,2,0,29,12,30,0,0}, after={0};
    double date=0;
    int leap=SystemTimeToVariantTime(&st,&date) && VariantTimeToSystemTime(date,&after) &&
        after.wYear==2024 && after.wMonth==2 && after.wDay==29 && after.wHour==12 && after.wMinute==30;
    append("{\"case\":\"automation\",\"unicode\":%d,\"copy\":%d,\"bounds\":%d,\"element\":%d,\"outside\":%d,\"leap\":%d}\n",
        unicode,copy,bounds,element,outside,leap);
}

static void nested(void) {
    ITypeLib *lib=NULL; ITypeComp *tc=NULL,*aux=NULL,*inner=NULL,*sub=NULL;
    ITypeInfo *ti=NULL,*out=NULL;
    WCHAR name[]=L"guid", absent[]=L"NoSuchKingComType";
    HRESULT bind=E_FAIL, get=E_FAIL, miss=E_FAIL;
    if(!LoadTypeLibEx(L"stdole2.tlb",REGKIND_NONE,&lib)){
        if(!ITypeLib_GetTypeComp(lib,&tc)){
            bind=ITypeComp_BindType(tc,name,LHashValOfNameSys(SYS_WIN32,LOCALE_NEUTRAL,name),&ti,&aux);
            if(aux) ITypeComp_Release(aux);
            ITypeComp_Release(tc);
        }
        ITypeLib_Release(lib);
    }
    if(ti){
        get=ITypeInfo_GetTypeComp(ti,&inner);
        ITypeInfo_Release(ti);
    }
    if(inner){
        miss=ITypeComp_BindType(inner,absent,LHashValOfNameSys(SYS_WIN32,LOCALE_NEUTRAL,absent),&out,&sub);
        if(out) ITypeInfo_Release(out);
        if(sub) ITypeComp_Release(sub);
        ITypeComp_Release(inner);
    }
    append("{\"case\":\"nested\",\"lower\":\"%08lX\",\"extra\":%d,\"explicit\":\"%08lX\",\"missing\":\"%08lX\",\"outputs\":%d}\n",
        (ULONG)bind,aux!=NULL,(ULONG)get,(ULONG)miss,out!=NULL || sub!=NULL);
}

int main(void){
    int ok=system_copy();
    append("{\"case\":\"system\",\"verified\":%d}\n",ok);
    int rc=smoke_main(); rc|=negative_main(); rc|=kinds_main();
    extra(); nested();
    append("{\"case\":\"done\",\"rc\":%d}\n",rc);
#ifdef GUEST
    HANDLE port=CreateFileA("COM2",GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL);
    DWORD written=0;
    if(port==INVALID_HANDLE_VALUE) return 2;
    if(!WriteFile(port,output,(DWORD)used,&written,NULL)||written!=used) return 3;
    CloseHandle(port);
#else
    fwrite(output,1,used,stdout);
#endif
    return rc || !ok;
}
