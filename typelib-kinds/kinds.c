/* Fixed standard-library metadata observations. No registration or activation. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
#include <stdio.h>

int main(void)
{
    static const WCHAR *names[] = {L"GUID", L"OLE_TRISTATE", L"IDispatch",
                                    L"OLE_COLOR", L"NoSuchKingComType"};
    static const char *labels[] = {"GUID", "OLE_TRISTATE", "IDispatch",
                                   "OLE_COLOR", "NoSuchKingComType"};
    ITypeLib *lib = NULL;
    ITypeComp *comp = NULL;
    HRESULT hr = LoadTypeLibEx(L"stdole2.tlb", REGKIND_NONE, &lib);
    unsigned int i;
    if (FAILED(hr)) { printf("load failed 0x%08lX\n", (unsigned long)hr); return 1; }
    hr = ITypeLib_GetTypeComp(lib, &comp);
    if (FAILED(hr)) {
        printf("get failed 0x%08lX\n", (unsigned long)hr);
        ITypeLib_Release(lib);
        return 1;
    }
    for (i = 0; i < sizeof(names)/sizeof(names[0]); ++i) {
        ITypeInfo *info = NULL;
        ITypeComp *nested = NULL;
        TYPEATTR *attr = NULL;
        LONG kind = -1;
        HRESULT describe = E_FAIL;
        ULONG hash = LHashValOfNameSys(SYS_WIN32, LOCALE_NEUTRAL, names[i]);
        HRESULT bind = ITypeComp_BindType(comp, (LPOLESTR)names[i], hash, &info, &nested);
        if (SUCCEEDED(bind) && info) {
            describe = ITypeInfo_GetTypeAttr(info, &attr);
            if (SUCCEEDED(describe)) {
                kind = (LONG)attr->typekind;
                ITypeInfo_ReleaseTypeAttr(info, attr);
            }
        }
        printf("{\"schema\":1,\"scenario\":\"stdole2-kinds\",\"name\":\"%s\","
               "\"bind\":\"0x%08lX\",\"describe\":\"0x%08lX\","
               "\"typeInfoPresent\":%s,\"typeCompPresent\":%s,\"kind\":%ld}\n",
               labels[i], (unsigned long)bind, (unsigned long)describe,
               SUCCEEDED(bind) && info ? "true" : "false",
               SUCCEEDED(bind) && nested ? "true" : "false", kind);
        if (SUCCEEDED(bind)) {
            if (info) ITypeInfo_Release(info);
            if (nested) ITypeComp_Release(nested);
        }
    }
    ITypeComp_Release(comp);
    ITypeLib_Release(lib);
    return 0;
}
