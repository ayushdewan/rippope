TODO List for MVP (Other than code todos):
- cursor placement via mouse
- Text highlighting and deletion

Next Up / Agent Handoff:
- Debugger controls (`app/rippope/debug/debug.blood`, `app/rippope/debug/factory.blood`):
  - Add step into and step over controls (plus step out if helpful).
  - Remove the tape recorder transport buttons; keep pause/play and the playback speed controller.
- Debugger factory testing, limits, and extensions (`pkg/viz/`, `app/rippope/debug/`, `resources/debug/`):
  - Stress-test the debugger factory across C++, Python, Rust, and Blood: tune limits (`MAX_ELEMENTS`, `MAX_STEPS`, `MAX_DEPTH`, graph node/edge caps, segtree depth cap, fenwick size cap) and find where tracing or rendering breaks (e.g. dense crossing edge labels, deep call stacks, large inputs).
  - Linked data structures in the debugger factory: support recursive pointer/`Box`-linked structures (`Node*`, `Box<Node>`, `Option<Box<Node>>`, tries, linked lists) in the tracers (`resources/debug/`) and implement the stubbed `list` lens plus `trie` / pointer-graph views (`pkg/viz/`, `app/rippope/debug/views.blood`).
  - More `// viz:` magic: expand deterministic `// viz:` views, options, and struct-field hints (`pkg/viz/hint.blood`, `pkg/viz/lens.blood`, `pkg/viz/structures.blood`) without introducing name-based heuristics.
- Web version backend with Convex (`app/web/`, `web/`):
  - Build the backend for the web version using Convex for user authentication, file storage, and executing code for the grader (+ debugger factory).
- More worlds and problems (`pkg/content/`, `pkg/campaign/`):
  - Flesh out CSES worlds/realms and problem coverage.
- More characters (`resources/sprites/`):
  - Add more characters and animations.
