TODO List for MVP (Other than code todos):
- cursor placement via mouse
- Text highlighting and deletion

Next Up / Agent Handoff:
- Web version backend with Convex (`app/web/`, `web/`):
  - Build the backend for the web version using Convex for user authentication, file storage, and executing code for the grader (+ debugger factory).
- 1v1 multiplayer (`feat/convex-web-backend`):
  - Duels start at the Royal Duelling Amphitheatre on the map, with a random rival. `docs/duel_arena.md` says how they work and how to switch to pairing by rating.
  - Still without a way in from the app: private rooms with a join code, lockout matches, replays of old matches, ranks.
- More worlds and problems (`pkg/content/`, `pkg/campaign/`):
  - Flesh out CSES worlds/realms and problem coverage.
- More characters (`resources/sprites/`):
  - Add more characters and animations.
