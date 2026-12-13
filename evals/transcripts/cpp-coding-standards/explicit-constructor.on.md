This violates the **explicit constructor rule** (C.46 — "By default, declare single-argument constructors explicit").

Since `Buffer(size_t capacity)` is a single-argument constructor and is not marked `explicit`, it defines an implicit conversion from `size_t` to `Buffer`. This means code like:

```cpp
void process(const Buffer& buf);
process(42); // silently constructs a Buffer of capacity 42
```

compiles without complaint, even though the caller almost certainly didn't intend to construct a `Buffer` at all — they likely passed the wrong argument or made a typo. This kind of implicit, unintended conversion is exactly the class of bug the Core Guidelines target: it's easy to write, hard to spot in review, and the compiler gives no warning.

The fix is trivial and has no downside:

```cpp
class Buffer {
public:
    explicit Buffer(size_t capacity);
};
```

This forces call sites to construct a `Buffer` deliberately (`Buffer{42}` or `Buffer(42)`), while still permitting legitimate copy-initialization contexts (like `return Buffer(n);`) since `explicit` only blocks *implicit* conversions, not direct construction.