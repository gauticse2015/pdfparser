# Gate test fixtures

Copies of one passing run of the owned suites, used only by `test_check_owned_gates.py` to
exercise each gate's failure path. They are **not** gated on (VLD-10): CI runs the suites
live. Tests set `environment.engine_tree_hash` to the checkout's, so the fixtures don't go
stale when the engine changes. Refresh them from a `validate.py output` run if the result
format changes.
