<!-- Delete anything that does not apply. A one-line PR with a one-line body is fine. -->

## What changed, and why it was worth changing

<br>

## Checks

- [ ] `uv run --with "mcp>=1.2.0,<2" python server/test_server.py` passes
- [ ] `uv run --with python-docx python engine/build_all.py --content content-template --out ../../out` passes
- [ ] If this adds a check: I broke the thing it guards, watched it fire, and put the thing back
- [ ] If this changes anything a client receives: `uv run python tools/make_packs.py dist` still builds
- [ ] No client content, and no number written down in a second place
