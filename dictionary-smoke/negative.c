/* Fixed synthetic Automation error-path example. No external documents. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
#include <stdio.h>

static int first = 1;
static void record(const char *op, HRESULT hr, LONG scode, WORD wcode, DISPID id) {
    printf("%s{\"op\":\"%s\",\"hr\":\"0x%08lX\",\"scode\":\"0x%08lX\",\"wcode\":%u,\"id\":%ld}",
        first ? "" : ",", op, (unsigned long)hr, (unsigned long)scode, (unsigned)wcode, (long)id);
    first = 0;
}
static HRESULT resolve(IDispatch *obj, const WCHAR *name, const char *op, DISPID *id) {
    LPOLESTR member = (LPOLESTR)name;
    *id = DISPID_UNKNOWN;
    HRESULT hr = IDispatch_GetIDsOfNames(obj, &IID_NULL, &member, 1, LOCALE_USER_DEFAULT, id);
    record(op, hr, 0, 0, *id);
    return hr;
}
static HRESULT call(IDispatch *obj, DISPID id, WORD flags, VARIANT *args, UINT n,
                    VARIANT *result, const char *op) {
    DISPPARAMS params = { args, NULL, n, 0 };
    EXCEPINFO ex;
    ZeroMemory(&ex, sizeof(ex));
    HRESULT hr = IDispatch_Invoke(obj, id, &IID_NULL, LOCALE_USER_DEFAULT, flags,
                                 &params, result, &ex, NULL);
    if (hr == DISP_E_EXCEPTION && ex.pfnDeferredFillIn) ex.pfnDeferredFillIn(&ex);
    record(op, hr, ex.scode, ex.wCode, DISPID_UNKNOWN);
    SysFreeString(ex.bstrSource);
    SysFreeString(ex.bstrDescription);
    SysFreeString(ex.bstrHelpFile);
    return hr;
}
int main(void) {
    const CLSID clsid = {0xee09b103,0x97e0,0x11cf,{0x97,0x8f,0x00,0xa0,0x24,0x63,0xe0,0x6f}};
    IDispatch *obj = NULL;
    VARIANT args[2], result;
    DISPID add, count_id, missing;
    HRESULT hr;
    int initialized = 0, observed = 0, count = -1;
    VariantInit(&args[0]); VariantInit(&args[1]); VariantInit(&result);
    printf("{\"schema\":1,\"scenario\":\"dictionary-negative\",\"events\":[");
    hr = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    record("initialize", hr, 0, 0, DISPID_UNKNOWN);
    if (FAILED(hr)) goto done;
    initialized = 1;
    hr = CoCreateInstance(&clsid, NULL, CLSCTX_INPROC_SERVER, &IID_IDispatch, (void **)&obj);
    record("activate", hr, 0, 0, DISPID_UNKNOWN);
    if (FAILED(hr)) goto done;
    if (FAILED(resolve(obj, L"Add", "resolve-add", &add))) goto done;
    V_VT(&args[0]) = VT_I4; V_I4(&args[0]) = 1;
    V_VT(&args[1]) = VT_BSTR; V_BSTR(&args[1]) = SysAllocString(L"probe");
    if (!V_BSTR(&args[1])) goto done;
    hr = call(obj, add, DISPATCH_METHOD, args, 2, &result, "add");
    VariantClear(&result);
    if (FAILED(hr)) goto done;
    /* The duplicate and missing name are observations, whatever the outcome. */
    call(obj, add, DISPATCH_METHOD, args, 2, &result, "duplicate-add");
    VariantClear(&result);
    resolve(obj, L"AbsentDictionaryMember", "resolve-missing", &missing);
    if (FAILED(resolve(obj, L"Count", "resolve-count", &count_id))) goto done;
    hr = call(obj, count_id, DISPATCH_PROPERTYGET, NULL, 0, &result, "count");
    if (FAILED(hr) || V_VT(&result) != VT_I4) goto done;
    count = (int)V_I4(&result);
    observed = 1;
done:
    VariantClear(&result); VariantClear(&args[0]); VariantClear(&args[1]);
    if (obj) { IDispatch_Release(obj); record("release", S_OK, 0, 0, DISPID_UNKNOWN); }
    if (initialized) CoUninitialize();
    printf("],\"status\":\"%s\",\"count\":%d}\n", observed ? "observed" : "incomplete", count);
    return observed ? 0 : 1;
}
