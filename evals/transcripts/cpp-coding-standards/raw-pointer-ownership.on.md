The raw owning pointer should be replaced with `std::unique_ptr<Widget>` so the compiler enforces destruction — the "forgot to delete" bug class disappears entirely because there's no `delete` to forget.

```cpp
std::unique_ptr<Widget> create_widget(const char* name);
void process_widget(const Widget& w);
```

Rationale:

- **`create_widget` returns ownership, so it should return `std::unique_ptr<Widget>`**, not a raw pointer. The factory function is the sole point of construction; returning a `unique_ptr` makes that ownership transfer explicit in the type itself (RAII — the lifetime is now tied to the returned object, not to caller discipline). Construction by value/move also avoids any `new`/`delete` appearing in calling code.

- **`process_widget` doesn't need to own the `Widget` — it just observes it.** A raw pointer parameter is ambiguous: does the callee take ownership, is it optional, is it an array? Per the guidelines, a raw pointer should represent a *non-owning view*, not a transfer of ownership. Since `process_widget` presumably never needs `nullptr` here and doesn't mutate the widget, take it by `const Widget&`. If null is a legitimate state, use `const Widget*` (still non-owning, but now the signature itself signals "I don't manage this").

- Prefer `std::string_view name` over `const char*` for the factory's input parameter, since it's a cheap, non-owning view and avoids implicit lifetime assumptions about the C-string.

- If `Widget` also needs to express "this may have no value" independent of pointer semantics, consider `std::optional<Widget>` instead of a pointer, but given the function is explicitly named `create_widget` as a factory, `unique_ptr` is the right ownership-transfer type.

Final interface:

```cpp
std::unique_ptr<Widget> create_widget(std::string_view name);
void process_widget(const Widget& w);
```

Usage becomes self-documenting and leak-proof:

```cpp
auto widget = create_widget("sensor");
process_widget(*widget);
// destructor runs automatically at scope exit — no delete possible to forget
```

If genuine shared ownership across multiple independent subsystems is required (not the case shown here), `std::shared_ptr<Widget>` would be the alternative — but `unique_ptr` should be the default since it avoids atomic refcount overhead and most "forgot to delete" bugs stem from code that never needed shared ownership in the first place.