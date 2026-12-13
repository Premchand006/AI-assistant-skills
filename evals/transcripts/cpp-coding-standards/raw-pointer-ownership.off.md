## Problem

`create_widget` returns an owning raw pointer, transferring ownership to the caller implicitly. Nothing in the type signature says "you own this, delete it" — so callers treat it like any other pointer and leak it. This is exactly what RAII and smart pointers exist to fix.

## Rewrite

```cpp
std::unique_ptr<Widget> create_widget(const char* name);
void process_widget(Widget* w);   // non-owning observer, unchanged
```

```cpp
std::unique_ptr<Widget> create_widget(const std::string& name) {
    return std::make_unique<Widget>(name);
}

void process_widget(Widget* w) {
    // unchanged — just observes/uses the widget, doesn't own it
}
```

Caller:

```cpp
auto w = create_widget("foo");
process_widget(w.get());
// destructor runs automatically, no delete needed, no leak possible
```

## Why this is the right shape

- **`unique_ptr<Widget>` return type** makes ownership transfer explicit in the signature itself — the compiler and the reader both know the caller now owns the object, and it will be destroyed automatically when it goes out of scope (including on early returns/exceptions, which manual `delete` doesn't handle well anyway).
- **`process_widget` keeps taking a raw `Widget*`**. It doesn't own the widget, so it shouldn't take a smart pointer — that would wrongly suggest shared/transferred ownership or force callers to construct a smart pointer just to call a function that merely borrows the object. Core Guidelines (R.30, F.7) are explicit about this: use raw pointers/references for non-owning "observer" parameters, and smart pointers only where ownership is actually part of the function's contract.
- If the widget needs shared ownership across multiple places, use `std::shared_ptr<Widget>` instead — but don't reach for it unless that's genuinely the ownership model, since it adds refcounting overhead for no benefit in the single-owner case.
- If `Widget` is polymorphic and used behind a base-class pointer, `unique_ptr` still works fine as long as the base has a virtual destructor.

This change is also ABI/source compatible at the call site in the sense that `w.get()` or implicit raw-pointer access patterns still work wherever a raw `Widget*` is needed, so `process_widget` doesn't need to change at all.