# MODEL check (optional). The command that checks ONE TLA+ model. It runs only when a spec invariant names a model:
# `- I3: <rule about order or timing> -> model check `models/sync.tla` (T05)`.
# The gate runs it inside the model's folder (TLC finds a module only there) and adds the model's file name at the end;
# $MODEL_UP leads from that folder back to the repository root. Pin the checker: a tla2tools.jar you downloaded once
# and keep in the repo or in the box image, never "latest". Needs Java. The model's settings go in <name>.cfg beside it.
# The gate passes a model when this exits 0 and no action is reported as never fired (`-coverage`), and its fail-first
# run (`bash scripts/gate.sh --red <ID>`) wants a violation. One line, for example (checked with TLC 1.7.4):
# java -XX:+UseParallelGC -cp "$MODEL_UP/tools/tla2tools.jar" tlc2.TLC -coverage 1 -workers 1 -metadir "$MODEL_UP/.tasks/tlc"
