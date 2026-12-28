// Windows SDK ABI adapters. Keep COM vtable layout, BSTRs and callback
// lifetimes on the SDK side; no protocol, authorization, app names or selectors
// live here.
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>

#include <ole2.h>
#include <stdint.h>
#include <uiautomationclient.h>

_Static_assert(sizeof(void *) == sizeof(uint64_t), "requires Win64");

typedef struct {
  HWND *items;
  size_t capacity, used;
  BOOL overflow;
} Enumeration;

static BOOL CALLBACK collect(HWND hwnd, LPARAM context) {
  Enumeration *e = (Enumeration *)context;
  if (e->used == e->capacity) {
    e->overflow = TRUE;
    return FALSE;
  }
  e->items[e->used++] = hwnd;
  return TRUE;
}

int linkwin_enumerate(HWND root, HWND *items, size_t capacity) {
  Enumeration e = {items, capacity, 0, FALSE};
  if (root) {
    // EnumChildWindows has no defined return value.
    EnumChildWindows(root, collect, (LPARAM)&e);
  } else if (!EnumWindows(collect, (LPARAM)&e)) {
    return -1;
  }
  return e.overflow ? -1 : (int)e.used;
}

IUIAutomation2 *linkwin_automation(void) {
  if (FAILED(CoInitializeEx(NULL, COINIT_MULTITHREADED)))
    return NULL;
  IUIAutomation2 *api = NULL;
  if (FAILED(CoCreateInstance(&CLSID_CUIAutomation8, NULL, CLSCTX_INPROC_SERVER,
                              &IID_IUIAutomation2, (void **)&api)) ||
      !api || FAILED(IUIAutomation2_put_ConnectionTimeout(api, 1000)) ||
      FAILED(IUIAutomation2_put_TransactionTimeout(api, 1000))) {
    if (api)
      IUIAutomation2_Release(api);
    CoUninitialize();
    return NULL;
  }
  return api;
}

void linkwin_finish(IUIAutomation2 *api) {
  IUIAutomation2_Release(api);
  CoUninitialize();
}

void linkwin_release(IUIAutomationElement *e) {
  IUIAutomationElement_Release(e);
}

IUIAutomationElement *linkwin_element(IUIAutomation2 *api, HWND hwnd) {
  IUIAutomationElement *e = NULL;
  if (FAILED(IUIAutomation2_ElementFromHandle(api, hwnd, &e)))
    return NULL;
  return e;
}

int linkwin_descendants(IUIAutomation2 *api, IUIAutomationElement *root,
                        const WCHAR *id, IUIAutomationElement **out) {
  IUIAutomationCondition *condition = NULL;
  IUIAutomationElementArray *found = NULL;
  VARIANT v;
  VariantInit(&v);
  V_VT(&v) = VT_BSTR;
  V_BSTR(&v) = SysAllocString(id);
  if (!V_BSTR(&v))
    return -1;
  HRESULT hr = IUIAutomation2_CreatePropertyCondition(
      api, UIA_AutomationIdPropertyId, v, &condition);
  VariantClear(&v);
  if (FAILED(hr) || !condition)
    return -1;
  hr = IUIAutomationElement_FindAll(root, TreeScope_Descendants, condition,
                                    &found);
  IUIAutomationCondition_Release(condition);
  if (FAILED(hr) || !found)
    return -1;
  int count = -1;
  hr = IUIAutomationElementArray_get_Length(found, &count);
  if (SUCCEEDED(hr) && count == 1)
    hr = IUIAutomationElementArray_GetElement(found, 0, out);
  IUIAutomationElementArray_Release(found);
  return SUCCEEDED(hr) ? count : -1;
}

typedef struct {
  int pid, kind;
  BOOL offscreen, password, enabled, focusable;
} Properties;

int linkwin_properties(IUIAutomationElement *e, Properties *p) {
  return SUCCEEDED(IUIAutomationElement_get_CurrentProcessId(e, &p->pid)) &&
         SUCCEEDED(IUIAutomationElement_get_CurrentControlType(e, &p->kind)) &&
         SUCCEEDED(
             IUIAutomationElement_get_CurrentIsOffscreen(e, &p->offscreen)) &&
         SUCCEEDED(
             IUIAutomationElement_get_CurrentIsPassword(e, &p->password)) &&
         SUCCEEDED(IUIAutomationElement_get_CurrentIsEnabled(e, &p->enabled)) &&
         SUCCEEDED(IUIAutomationElement_get_CurrentIsKeyboardFocusable(
             e, &p->focusable));
}

int linkwin_identifier(IUIAutomationElement *e, int class_name, WCHAR *dest,
                       size_t cap) {
  BSTR value = NULL;
  HRESULT hr = class_name
                   ? IUIAutomationElement_get_CurrentClassName(e, &value)
                   : IUIAutomationElement_get_CurrentAutomationId(e, &value);
  if (FAILED(hr) || !value)
    return -1;
  UINT len = SysStringLen(value);
  if (len < cap)
    CopyMemory(dest, value, len * sizeof(WCHAR));
  SysFreeString(value);
  return len < cap ? (int)len : -1;
}

int linkwin_same(IUIAutomation2 *api, IUIAutomationElement *a,
                 IUIAutomationElement *b) {
  BOOL same = FALSE;
  return SUCCEEDED(IUIAutomation2_CompareElements(api, a, b, &same)) && same;
}

int linkwin_focus_control(IUIAutomationElement *e) {
  return SUCCEEDED(IUIAutomationElement_SetFocus(e));
}

IUIAutomationElement *linkwin_focused(IUIAutomation2 *api) {
  IUIAutomationElement *e = NULL;
  if (FAILED(IUIAutomation2_GetFocusedElement(api, &e)))
    return NULL;
  return e;
}

int linkwin_has_focus(IUIAutomationElement *e) {
  BOOL focused = FALSE;
  return SUCCEEDED(
             IUIAutomationElement_get_CurrentHasKeyboardFocus(e, &focused)) &&
         focused;
}
