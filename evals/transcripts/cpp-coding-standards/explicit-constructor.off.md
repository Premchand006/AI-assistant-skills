This violates **C.46: By default, declare single-argument constructors explicit**.

**Why it matters:** Without `explicit`, `Buffer(size_t capacity)` defines an implicit conversion from `size_t` to `Buffer`. This means code like:

```cpp
void process(Buffer b);
process(42); // silently constructs a Buffer of capacity 42
```

or

```cpp
Buffer b = 1024; // implicit conversion, looks like a copy but isn't
```

compiles without complaint, even though converting an arbitrary integer into a `Buffer` is rarely the programmer's intent. This can mask bugs — e.g., accidentally passing an integer where a `Buffer` was expected, or an implicit conversion occurring in overload resolution in a way the author never intended. The fix is:

```cpp
explicit Buffer(size_t capacity);
```

forcing callers to write `Buffer(1024)` explicitly, making the conversion intentional and visible at the call site.