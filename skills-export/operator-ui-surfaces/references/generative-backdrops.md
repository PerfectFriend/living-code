# Generative backdrops for an operator surface

Procedural painters cannot make something beautiful. A painter that emits
gradients, swirls and rounded rects produces the thing it can compute. When
this user says `не векторное убожество рисуемое алгоритмами`, they are
rejecting exactly that, and they are right to.

Generate the artwork with a real image model, once per state, and commit the
PNGs. The procedural code stays only as the *fallback* for a machine with no
API key.

## House style: CyberPunk + Van Gogh + Gaudi

What these three share is edge and surface. Prompt for all three, and check
each one is actually present in the result:

- **Van Gogh** — thick impasto strokes, directional and loaded, not smooth
  gradients. The paint should look laid on in ridges.
- **CyberPunk** — neon discharge running *over* a warm luminous core, the
  cyan/green filaments cutting across amber.
- **Gaudi** — broken mosaic / trencadis facets in shifting earth tones, so the
  darkness has material instead of being empty.
- **Negative space** — roughly half to two-thirds of the frame must fall
  near-black, and the void should be continuous, not speckled. This is where
  the text lives. A uniformly busy frame has nowhere to put a caption.

Ask for **no text, no logos, no watermark, no UI elements**. Image models will
happily add garbled fake lettering into a busy composition, and it will ship.

## Provider: OpenRouter, image-capable model

`image_generate` is worth one call, but its default route is a Nous-portal
balance that may be declined. The durable route is an OpenAI-compatible chat
completion against an image-capable model, using the key already in
`~/.hermes/.env`.

```python
POST https://openrouter.ai/api/v1/chat/completions
{
  "model": "google/gemini-3.1-flash-lite-image",
  "messages": [{"role": "user", "content": PROMPT}],
  "max_tokens": 2000
}
```

Read the image out of `choices[0].message.images[0].image_url.url`, which is a
`data:image/png;base64,...` URL — strip the prefix and `base64` it.

### Per-request quirks

- **`max_tokens` is not optional.** Without an explicit cap the request
  reserves the model's full generation budget (tens of thousands of tokens)
  and is refused for insufficient credit even though the account has a
  healthy balance. A 402 here means *reservation too large*, not *no money*.
  Read it that way and cap the parameter; do not go looking for a top-up.
- **Do not send `image_config`.** The model rejects it with a 400, and the
  aspect ratio is already the default you want. Start from the exact body
  that worked and add nothing.
- **Read the error body, not just the status code.** 400 and 402 have
  completely different causes here, and the code alone sends you to the wrong
  provider.
- Generate **one state at a time** with a pause. Bursts hit a concurrency or
  in-flight budget and fail with a 4xx that looks like a credit problem.
- Per-request image cost is a fraction of a cent. Cheap is not the
  bottleneck; reservation size is.

## Key hygiene

Read the key inside the process from `~/.hermes/.env` and put it in the
request env. Never print it, never echo the file, never paste a `.env` line
into a transcript or a log. Probe the env by **name and value shape** only —
which variable names exist and how long each value is — not by value.

## Making the window read the painting

The generated PNG is loaded, scaled to fill, and veiled. Two passes, both
needed:

1. A vertical black gradient, heaviest at the bottom (alpha 120 → 185 → 225).
2. A radial darkening centred on the painting's luminous core, which is the
   one region bright enough to swallow a number.

Then **raise the panel opacity**, not the veil alone. Glass panels that let a
moving swirl sit directly under "8 из 8" are not glass, they are a legibility
defect. The numbers are the product; the painting is behind them.

## Verify by looking

`vision_analyze` on the raw PNG, then again on a rendered screenshot of the
window. The first catches "there is text in the painting"; the second catches
"the text is unreadable on it". Both are needed — neither substitutes for the
other, and neither substitutes for asserting the artwork covers the window at
several sizes.
