// The page's side: it hands the game its file and the player's wishes, and draws the numbers that come back. No rules of the game in here.
export const HEAD = 36;

/// Starts the Blood program and gives its calls plain names. A view into its memory is made anew each time: the memory may have moved.
export async function load(wasm) {
  const { instance: { exports: e } } = await WebAssembly.instantiate(wasm, {});
  e.__wasm_call_ctors?.();
  const room = n => { const p = e.blood_alloc(n, 16) >>> 0; if (!p) throw Error('out of memory'); return p };
  return {
    memory: e.memory,
    open(file) { const p = room(file.length); new Uint8Array(e.memory.buffer, p, file.length).set(file); const h = e.fe_new(p, file.length); e.blood_free(p, file.length); if (!h) throw Error('this file is not a character'); return h },
    count: (h, what, i = 0) => e.fe_count(h, what, i) >>> 0,
    copy(h, what, i) { const n = e.fe_count(h, what, i) >>> 0, p = room(n); e.fe_copy(h, what, i, p, n); const out = new Uint8Array(e.memory.buffer, p, n).slice(); e.blood_free(p, n); return out },
    crates(h) { const n = e.fe_count(h, 3, 0) * 4, p = room(n * 4); e.fe_crates(h, p, n); const out = new Float32Array(e.memory.buffer, p, n).slice(); e.blood_free(p, n * 4); return out },
    frame(h) { const n = HEAD + 16 * e.fe_count(h, 1, 0), p = room(n * 4); return (dt, x, y, run, look, tilt, far, wide) => { if (!e.fe_step(h, dt, x, y, run ? 1 : 0, look, tilt, far, wide, p, n)) throw Error('the game stopped'); return new Float32Array(e.memory.buffer, p, n) } },
    crowd: (h, many, t) => e.fe_crowd(h, many, t),
  };
}
