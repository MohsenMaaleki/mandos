# FEATURE-END checks (minutes; run in the background): GATE_BASE=<sha> bash scripts/gate.sh --full <feature>
# Overlapping test runners in gate.cmd (e.g. pytest -x vs pytest full) are deduplicated automatically; add `# standalone` to run only this file's line.
# On-device checks are NOT here: the device-tester agent runs them, so a missing emulator/phone never fails the gate.
semgrep scan --config p/default --config p/react --error --metrics=off --baseline-commit "$GATE_BASE" . && npx expo export --platform android --output-dir .tasks/expo-export
