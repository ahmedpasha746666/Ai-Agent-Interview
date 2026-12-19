import assert from "node:assert/strict";
import test from "node:test";
import { voicePhrases } from "../src/utils/voice-phrases.ts";

function recording(...responses) {
  const durations = [];
  const previews = [];
  const stream = voicePhrases(16000, 0.012, async (samples) => {
    durations.push(samples.length / 16000);
    return responses.shift() ?? "";
  }, (text) => previews.push(text));
  let elapsed = 0;
  function play(milliseconds, amplitude = 0.1) {
    for (let i = 0; i < milliseconds; i += 20) {
      stream.push(new Float32Array(320).fill(amplitude));
    }
    elapsed += milliseconds;
  }
  return {
    durations, previews, play, cancel: stream.cancel,
    finish: (gap = 0) => stream.finish((elapsed + gap) / 1000),
  };
}

test("a draft cut mid-word is replaced using the whole phrase", async () => {
  const r = recording("I used Post", "I used PostgreSQL.");
  r.play(4000);
  r.play(400, 0.008);
  r.play(600);
  r.play(2000, 0);
  assert.equal(await r.finish(), "I used PostgreSQL.");
  assert.deepEqual(r.durations, [4, 5.48]);
  assert.deepEqual(r.previews, ["I used Post", "I used PostgreSQL."]);
});

test("keeps pre-roll and joins phrases in order", async () => {
  const r = recording("One.", "Two.");
  r.play(2000, 0);
  r.play(1200);
  r.play(1000, 0);
  r.play(1200);
  r.play(2000, 0);
  assert.equal(await r.finish(), "One. Two.");
  assert.deepEqual(r.durations, [2.42, 2.2]);
});

test("an empty phrase invalidates the partial answer, an empty preview does not", async () => {
  const r = recording("One.", "");
  r.play(1500);
  r.play(1000, 0);
  r.play(1500);
  r.play(1000, 0);
  assert.equal(await r.finish(), "");
  const p = recording("", "Complete.");
  p.play(5000);
  p.play(2000, 0);
  assert.equal(await p.finish(), "Complete.");
});

test("incomplete audio requests full-recording fallback", async () => {
  for (const [speech, quiet, gap] of [[1500, 0, 0], [2000, 1000, 500], [25000, 1000, 0]]) {
    const r = recording("Partial.");
    r.play(speech);
    r.play(quiet, 0);
    assert.equal(await r.finish(gap), "");
  }
});

test("cancel suppresses a pending result", async () => {
  const r = recording("Discarded.");
  r.play(1500);
  r.play(1000, 0);
  const result = r.finish();
  await Promise.resolve();
  r.cancel();
  assert.equal(await result, "");
  assert.deepEqual(r.previews, []);
});
