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
- Debugger watch panel & graph interaction (`app/rippope/debug/draw.blood`, `app/rippope/debug/views.blood`, `app/rippope/debug/factory.blood`, `pkg/viz/layout.blood`):
  - Watch view mirrors active `viz:` rendering (`build/feedback/20261225T092846Z_54348_1_debug`): render the variable's `viz` representation (e.g. graph for `adj`, and similarly for other structured types) inside the watch panel instead of raw nested text; keep the current compact text view for simple values (`int`, `string`, flat array, etc.).
  - Distinct watch bar-chart labels (`build/feedback/20261225T093936Z_54348_6_debug`): keep `"out of reach here"`, and label the watch history bar chart `"value over time"` for ints/scalars vs `"size over time"` for containers (e.g. `BinaryHeap`) so the two similar-looking bar charts have clear meanings.
  - Collision-free graph edge labels (`build/feedback/20261225T093206Z_54348_3_debug`): prevent crossing-edge weight labels from colliding (e.g. `14` and `5` overlapping at crossings). Explore (1) a lightweight, robust collision-free placement algorithm for nodes and edge labels, and/or (2) click-and-drag edge labels whose arrows flex around them.
  - Draggable graph nodes (`build/feedback/20261225T093625Z_54348_4_debug`): experiment with letting users click and drag graph nodes to reposition them manually.
- Web version backend with Convex (`app/web/`, `web/`):
  - Build the backend for the web version using Convex for user authentication, file storage, and executing code for the grader (+ debugger factory).
- More worlds and problems (`pkg/content/`, `pkg/campaign/`):
  - Flesh out CSES worlds/realms and problem coverage.
- More characters (`resources/sprites/`):
  - Add more characters and animations.
