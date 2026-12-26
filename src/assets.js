// Relative URLs work on GitHub Pages subpaths as well as at the origin root.
// The standalone build supplies data URLs instead.
export const asset = (path) => globalThis.__PASSAGE_ASSETS__?.[path] ?? '.' + path
