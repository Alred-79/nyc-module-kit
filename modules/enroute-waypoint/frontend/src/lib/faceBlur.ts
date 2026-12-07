// Finds faces in a photo on the phone and pixelates them before the photo goes anywhere.
// Uses MediaPipe's full-range face detector (Apache-2.0), served from our own build, not a CDN.
// If the detector can't run, the photo is NOT sent: callers get FaceCheckError.

export type Box = { x: number; y: number; w: number; h: number }; // pixels
type NormBox = { xCenter: number; yCenter: number; width: number; height: number };

export class FaceCheckError extends Error {}

/** Grows a detection (normalised 0–1, centred) into a pixel box with room for hair and chin, clamped to the image. */
export function expandBox(b: NormBox, imgW: number, imgH: number, pad = 0.35): Box {
  const w = b.width * imgW * (1 + 2 * pad);
  const h = b.height * imgH * (1 + 2 * pad);
  const x0 = Math.max(0, Math.floor(b.xCenter * imgW - w / 2));
  const y0 = Math.max(0, Math.floor(b.yCenter * imgH - h / 2));
  const x1 = Math.min(imgW, Math.ceil(b.xCenter * imgW + w / 2));
  const y1 = Math.min(imgH, Math.ceil(b.yCenter * imgH + h / 2));
  return { x: x0, y: y0, w: Math.max(0, x1 - x0), h: Math.max(0, y1 - y0) };
}

/**
 * Overlapping tiles that are checked as well as the whole photo, so small faces far away
 * (a street scene) are seen at a larger size. Each tile is half the photo plus 20% overlap.
 */
export function tiles(imgW: number, imgH: number): Box[] {
  const w = Math.round(imgW * 0.6);
  const h = Math.round(imgH * 0.6);
  return [
    { x: 0, y: 0, w, h },
    { x: imgW - w, y: 0, w, h },
    { x: 0, y: imgH - h, w, h },
    { x: imgW - w, y: imgH - h, w, h },
  ];
}

/** Moves a box found inside a tile back into whole-photo pixels. */
export const fromTile = (b: Box, tile: Box): Box => ({ x: b.x + tile.x, y: b.y + tile.y, w: b.w, h: b.h });

/**
 * The same face is often found twice (in the whole photo and in a tile). Boxes that overlap by
 * more than 30% of the smaller one are joined, so each face is counted once and fully covered.
 */
export function mergeBoxes(boxes: Box[]): Box[] {
  const out: Box[] = [];
  for (const b of boxes) {
    let merged = { ...b };
    for (let i = out.length - 1; i >= 0; i--) {
      const o = out[i];
      const ix = Math.max(0, Math.min(o.x + o.w, merged.x + merged.w) - Math.max(o.x, merged.x));
      const iy = Math.max(0, Math.min(o.y + o.h, merged.y + merged.h) - Math.max(o.y, merged.y));
      const smaller = Math.min(o.w * o.h, merged.w * merged.h);
      if (smaller > 0 && (ix * iy) / smaller > 0.3) {
        const x = Math.min(o.x, merged.x);
        const y = Math.min(o.y, merged.y);
        merged = { x, y, w: Math.max(o.x + o.w, merged.x + merged.w) - x, h: Math.max(o.y + o.h, merged.y + merged.h) - y };
        out.splice(i, 1);
      }
    }
    out.push(merged);
  }
  return out;
}

/** Mosaic block size: about 7 blocks across a face, never finer than 6 px, so features can't be read back. */
export const blockSize = (b: Box) => Math.max(6, Math.round(Math.max(b.w, b.h) / 7));

/** Pixelates each box in place on the canvas. */
export function pixelate(ctx: CanvasRenderingContext2D, boxes: Box[]): void {
  const tmp = document.createElement("canvas");
  const t = tmp.getContext("2d")!;
  for (const b of boxes) {
    if (b.w < 2 || b.h < 2) continue;
    const size = blockSize(b);
    tmp.width = Math.max(1, Math.ceil(b.w / size));
    tmp.height = Math.max(1, Math.ceil(b.h / size));
    t.imageSmoothingEnabled = true;
    t.drawImage(ctx.canvas, b.x, b.y, b.w, b.h, 0, 0, tmp.width, tmp.height);
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(tmp, 0, 0, tmp.width, tmp.height, b.x, b.y, b.w, b.h);
    ctx.restore();
  }
}

// --- the detector ------------------------------------------------------------------------------

type Detection = { boundingBox: NormBox };
type Detector = {
  setOptions(o: { model: string; minDetectionConfidence: number }): void;
  onResults(cb: (r: { detections: Detection[] }) => void): void;
  initialize(): Promise<void>;
  send(i: { image: HTMLCanvasElement }): Promise<void>;
};
type DetectorCtor = new (cfg: { locateFile: (f: string) => string }) => Detector;

const BASE = `${import.meta.env.BASE_URL}face-detection/`;
const LOAD_TIMEOUT_MS = 20_000;
let ready: Promise<{ run: (c: HTMLCanvasElement) => Promise<NormBox[]> }> | null = null;

function loadScript(src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src;
    s.crossOrigin = "anonymous";
    s.onload = () => resolve();
    s.onerror = () => reject(new FaceCheckError("face detector didn't load"));
    document.head.appendChild(s);
  });
}

function withTimeout<T>(p: Promise<T>, ms: number): Promise<T> {
  return Promise.race([p, new Promise<T>((_, reject) => setTimeout(() => reject(new FaceCheckError("face detector timed out")), ms))]);
}

function detector() {
  ready ??= withTimeout(
    (async () => {
      const g = globalThis as unknown as { FaceDetection?: DetectorCtor };
      if (!g.FaceDetection) await loadScript(BASE + "face_detection.js");
      if (!g.FaceDetection) throw new FaceCheckError("face detector missing");
      const d = new g.FaceDetection({ locateFile: (f) => BASE + f });
      // Full range finds faces up to about 5 m away; a low threshold blurs more rather than less.
      d.setOptions({ model: "full", minDetectionConfidence: 0.35 });
      let last: NormBox[] = [];
      d.onResults((r) => {
        last = (r.detections ?? []).map((x) => x.boundingBox);
      });
      await d.initialize();
      // MediaPipe runs one image at a time.
      let queue: Promise<unknown> = Promise.resolve();
      const run = (c: HTMLCanvasElement) => {
        const job = queue.then(async () => {
          last = [];
          await d.send({ image: c });
          return last;
        });
        queue = job.catch(() => undefined);
        return job;
      };
      return { run };
    })(),
    LOAD_TIMEOUT_MS,
  ).catch((e) => {
    ready = null; // let the next photo try again
    throw e instanceof FaceCheckError ? e : new FaceCheckError(String(e));
  });
  return ready;
}

/** Finds faces in the whole picture and in four overlapping tiles. Returns pixel boxes. */
export async function findFaces(canvas: HTMLCanvasElement): Promise<Box[]> {
  const { run } = await detector();
  const W = canvas.width;
  const H = canvas.height;
  const boxes = (await run(canvas)).map((b) => expandBox(b, W, H));
  const crop = document.createElement("canvas");
  const c = crop.getContext("2d")!;
  for (const t of tiles(W, H)) {
    crop.width = t.w;
    crop.height = t.h;
    c.drawImage(canvas, t.x, t.y, t.w, t.h, 0, 0, t.w, t.h);
    for (const b of await run(crop)) boxes.push(fromTile(expandBox(b, t.w, t.h), t));
  }
  return mergeBoxes(boxes);
}

/** Pixelates every face found. Throws FaceCheckError when the check couldn't run. */
export async function blurFaces(canvas: HTMLCanvasElement): Promise<number> {
  const boxes = await findFaces(canvas);
  pixelate(canvas.getContext("2d")!, boxes);
  return boxes.length;
}

/** Starts loading the detector early (when a photo screen opens), so taking a photo feels quick. */
export function warmUpFaceCheck(): void {
  detector().catch(() => undefined); // a failure here is retried, and reported, when a photo is taken
}
