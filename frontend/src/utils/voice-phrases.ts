/** Only commit text at a pause. A preview can end mid-word and is replaced. */
export function voicePhrases(
  rate: number,
  threshold: number,
  recognize: (audio: Float32Array<ArrayBuffer>) => Promise<string>,
  display: (text: string) => void,
) {
  let frames: Float32Array[] = [];
  let length = 0;
  let received = 0;
  let quiet = 0;
  let voiced = false;
  let nextPreview = 4 * rate;
  let committed = "";
  let pending = Promise.resolve();
  let queued = 0;
  let failed = false;

  function send(preview: boolean) {
    const samples = new Float32Array(Math.max(length, rate));
    let offset = 0;
    for (const frame of frames) {
      samples.set(frame, offset);
      offset += frame.length;
    }
    if (preview) {
      nextPreview = length + 6 * rate;
    } else {
      frames = [];
      length = quiet = 0;
      voiced = false;
      nextPreview = 4 * rate;
    }
    queued++;
    pending = pending.then(async () => {
      if (failed) return;
      const addition = (await recognize(samples)).trim();
      if (failed) return;
      if (!addition) {
        if (!preview) failed = true;
        return;
      }
      const text = [committed, addition].filter(Boolean).join(" ");
      if (!preview) committed = text;
      display(text);
    }).catch(() => {
      if (!preview) failed = true;
    }).finally(() => { queued--; });
  }

  return {
    push(frame: Float32Array) {
      if (failed) return;
      received += frame.length;
      frames.push(frame);
      length += frame.length;
      let energy = 0;
      for (const sample of frame) energy += sample * sample;
      const rms = Math.sqrt(energy / frame.length);
      // Keep quieter syllables once speech has started.
      if (rms >= threshold * (voiced ? 0.5 : 1)) {
        voiced = true;
        quiet = 0;
      } else {
        quiet += frame.length;
      }
      if (!voiced) {
        if (length > rate * 0.5) length -= frames.shift()!.length;
        return;
      }
      // The API accepts up to 25 seconds. Use the intact recording if
      // there was no safe boundary, even during a very long monologue.
      if (length > 24 * rate) {
        failed = true;
        return;
      }
      const pause = length >= 8 * rate ? 0.28 : length >= 3 * rate ? 0.48 : 0.72;
      if (quiet >= rate * pause) send(false);
      else if (length >= nextPreview && quiet === 0 && !queued) send(true);
    },
    cancel() { failed = true; },
    async finish(seconds: number) {
      // ScriptProcessor can drop frames on a busy main thread. A manual
      // stop mid-speech can also leave the last audio buffer undelivered.
      if (seconds - received / rate > 0.25 || (voiced && quiet < rate * 0.15)) failed = true;
      if (failed) return "";
      if (voiced) send(false);
      await pending;
      return failed ? "" : committed;
    },
  };
}
